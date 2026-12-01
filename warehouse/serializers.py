from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Location, OccupancySnapshot, Pallet, Shuttle

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "role", "is_active", "date_joined")
        read_only_fields = ("id", "date_joined")


class LocationSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    pallet = serializers.SerializerMethodField()

    class Meta:
        model = Location
        fields = ("code", "row", "column", "is_transfer", "status", "pallet")

    def get_status(self, obj):
        if obj.is_transfer:
            return "transfer"
        return "occupied" if hasattr(obj, "pallet") else "free"

    def get_pallet(self, obj):
        if not hasattr(obj, "pallet"):
            return None
        pallet = obj.pallet
        return {
            "number": pallet.number,
            "barcode": pallet.barcode,
            "product_name": pallet.product_name,
            "quantity": pallet.quantity,
            "updated_at": pallet.updated_at,
        }


class LoadPalletSerializer(serializers.Serializer):
    pallet_number = serializers.CharField(max_length=48, trim_whitespace=True)
    barcode = serializers.CharField(max_length=96, trim_whitespace=True)
    product_name = serializers.CharField(max_length=120, trim_whitespace=True)
    quantity = serializers.IntegerField(min_value=1, max_value=1000000)
    destination = serializers.RegexField(regex=r"^[A-Ea-e][1-5]$", max_length=2)

    def validate_pallet_number(self, value):
        if Pallet.objects.filter(number__iexact=value).exists():
            raise serializers.ValidationError("That pallet number is already in the warehouse.")
        return value

    def validate_barcode(self, value):
        if Pallet.objects.filter(barcode__iexact=value).exists():
            raise serializers.ValidationError("That barcode is already in the warehouse.")
        return value

    def validate_product_name(self, value):
        if not value:
            raise serializers.ValidationError("Enter a product name.")
        return value

    def validate_destination(self, value):
        value = value.upper()
        if value == "A1":
            raise serializers.ValidationError("A1 is the transfer point, not a storage location.")
        try:
            location = Location.objects.get(pk=value)
        except Location.DoesNotExist as exc:
            raise serializers.ValidationError("Choose a valid warehouse location.") from exc
        if hasattr(location, "pallet"):
            raise serializers.ValidationError("That location is already occupied.")
        return value


class UnloadPalletSerializer(serializers.Serializer):
    location_code = serializers.RegexField(regex=r"^[A-Ea-e][1-5]$", max_length=2)

    def validate_location_code(self, value):
        value = value.upper()
        if value == "A1":
            raise serializers.ValidationError("A1 is a transfer point and cannot be unloaded.")
        try:
            location = Location.objects.select_related("pallet").get(pk=value)
        except Location.DoesNotExist as exc:
            raise serializers.ValidationError("Choose a valid warehouse location.") from exc
        if not hasattr(location, "pallet"):
            raise serializers.ValidationError("That location is already free.")
        return value


class ShuttleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shuttle
        fields = ("identifier", "status", "battery_percent", "updated_at")


class OccupancySnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = OccupancySnapshot
        fields = ("date", "occupied", "free", "is_sample")


class CreateUserSerializer(serializers.Serializer):
    username = serializers.RegexField(
        regex=r"^[A-Za-z0-9_.-]{3,30}$",
        max_length=30,
        min_length=3,
    )
    password = serializers.CharField(write_only=True, min_length=12, max_length=128)
    role = serializers.ChoiceField(choices=(("auditor", "Auditor"), ("technician", "Technician")))

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("That username is already in use.")
        return value

    def validate_password(self, value):
        if any(character.isspace() for character in value):
            raise serializers.ValidationError("Password cannot contain whitespace.")
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value


class ResetPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, min_length=12, max_length=128)

    def validate_password(self, value):
        if any(character.isspace() for character in value):
            raise serializers.ValidationError("Password cannot contain whitespace.")
        try:
            validate_password(value, user=self.context.get("user"))
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

