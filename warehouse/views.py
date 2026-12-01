from datetime import timedelta

from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Location, OccupancySnapshot, Pallet, Shuttle
from .permissions import IsAdmin, IsAdminOrReadOnly, IsAdminOrTechnician
from .serializers import (
    CreateUserSerializer,
    LoadPalletSerializer,
    LocationSerializer,
    OccupancySnapshotSerializer,
    ResetPasswordSerializer,
    ShuttleSerializer,
    UnloadPalletSerializer,
    UserSerializer,
)
from .services import ensure_recent_snapshots, record_today_occupancy

User = get_user_model()


def health(request):
    return JsonResponse({"status": "ok"})


class LoginView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()

    def post(self, request):
        username = request.data.get("username", "")
        password = request.data.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            return Response(
                {"detail": "Username or password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key, "user": UserSerializer(user).data})


class LogoutView(APIView):
    def post(self, request):
        if request.auth:
            request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentUserView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class WarehouseMapView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        locations = Location.objects.select_related("pallet").all()
        return Response(LocationSerializer(locations, many=True).data)


class LoadPalletView(APIView):
    permission_classes = (IsAdminOrTechnician,)

    def post(self, request):
        serializer = LoadPalletSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        try:
            with transaction.atomic():
                location = Location.objects.select_for_update().get(pk=values["destination"])
                if hasattr(location, "pallet"):
                    return Response(
                        {"destination": ["That location is already occupied."]},
                        status=status.HTTP_409_CONFLICT,
                    )
                pallet = Pallet.objects.create(
                    number=values["pallet_number"],
                    barcode=values["barcode"],
                    product_name=values["product_name"],
                    quantity=values["quantity"],
                    location=location,
                )
                record_today_occupancy()
        except IntegrityError:
            return Response(
                {"detail": "The pallet number, barcode, or destination is already in use."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(
            {
                "detail": "Pallet loaded successfully.",
                "pallet": {
                    "number": pallet.number,
                    "barcode": pallet.barcode,
                    "product_name": pallet.product_name,
                    "quantity": pallet.quantity,
                    "location": pallet.location_id,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class UnloadPalletView(APIView):
    permission_classes = (IsAdminOrTechnician,)

    def post(self, request):
        serializer = UnloadPalletSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data["location_code"]
        with transaction.atomic():
            location = Location.objects.select_for_update().select_related("pallet").get(pk=code)
            pallet = location.pallet
            unloaded = {
                "number": pallet.number,
                "barcode": pallet.barcode,
                "product_name": pallet.product_name,
                "quantity": pallet.quantity,
                "location": code,
            }
            pallet.delete()
            record_today_occupancy()
        return Response({"detail": "Pallet returned to A1 and removed from stock.", "pallet": unloaded})


class ShuttleView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        shuttle = Shuttle.objects.order_by("identifier").first()
        if shuttle is None:
            return Response({"detail": "Shuttle data has not been seeded."}, status=503)
        return Response(ShuttleSerializer(shuttle).data)


class DashboardView(APIView):
    permission_classes = (IsAdminOrReadOnly,)

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated(), _CanViewDashboard()]
        return super().get_permissions()

    def get(self, request):
        occupied = Pallet.objects.count()
        snapshots = ensure_recent_snapshots()
        return Response(
            {
                "occupied": occupied,
                "free": 24 - occupied,
                "capacity": 24,
                "history": OccupancySnapshotSerializer(snapshots, many=True).data,
                "sample_history_note": (
                    "Rows marked is_sample are synthetic end-of-day examples. "
                    "Today's row is calculated from current pallets."
                ),
            }
        )


class _CanViewDashboard(IsAuthenticated):
    message = "Auditor or admin access is required."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role in {"admin", "auditor"}


class UserListCreateView(APIView):
    permission_classes = (IsAdmin,)

    def get(self, request):
        users = User.objects.order_by("username")
        return Response(UserSerializer(users, many=True).data)

    def post(self, request):
        serializer = CreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.create_user(
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
            role=serializer.validated_data["role"],
        )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class UserDetailView(APIView):
    permission_classes = (IsAdmin,)

    def patch(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        role = request.data.get("role")
        if role not in {"auditor", "technician"}:
            return Response(
                {"role": ["Choose auditor or technician."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.role = role
        user.save(update_fields=("role",))
        return Response(UserSerializer(user).data)

    def delete(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        if user.pk == request.user.pk:
            return Response(
                {"detail": "You cannot remove your own admin access while signed in."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.role == "admin":
            return Response(
                {"detail": "Admin accounts cannot be removed through this screen."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserPasswordResetView(APIView):
    permission_classes = (IsAdmin,)

    def post(self, request, user_id):
        try:
            user = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = ResetPasswordSerializer(data=request.data, context={"user": user})
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data["password"])
        user.save(update_fields=("password",))
        Token.objects.filter(user=user).delete()
        return Response({"detail": "Password reset. The user must sign in again."})

