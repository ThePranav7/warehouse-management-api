from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Location, OccupancySnapshot, Pallet, Shuttle

User = get_user_model()


class WarehouseApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username="admin-test", role="admin")
        cls.auditor = User.objects.create_user(username="auditor-test", role="auditor")
        cls.technician = User.objects.create_user(username="tech-test", role="technician")
        for row in range(1, 6):
            for column, letter in enumerate("ABCDE", start=1):
                code = f"{letter}{row}"
                Location.objects.create(
                    code=code,
                    row=row,
                    column=column,
                    is_transfer=code == "A1",
                )
        Shuttle.objects.create(identifier="SH-TEST", status="Ready", battery_percent=80)

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def test_map_includes_transfer_and_storage_locations(self):
        response = self.client_for(self.auditor).get("/api/warehouse/map/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 25)
        transfer = next(item for item in response.data if item["code"] == "A1")
        self.assertTrue(transfer["is_transfer"])
        self.assertEqual(transfer["status"], "transfer")

    def test_auditor_cannot_load_pallet(self):
        response = self.client_for(self.auditor).post(
            "/api/warehouse/load/",
            {
                "pallet_number": "PAL-100",
                "barcode": "BC-100",
                "product_name": "Sample cartons",
                "quantity": 4,
                "destination": "B1",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Pallet.objects.count(), 0)

    def test_technician_can_load_and_unload(self):
        client = self.client_for(self.technician)
        loaded = client.post(
            "/api/warehouse/load/",
            {
                "pallet_number": "PAL-200",
                "barcode": "BC-200",
                "product_name": "Sample cartons",
                "quantity": 7,
                "destination": "B1",
            },
            format="json",
        )
        self.assertEqual(loaded.status_code, 201)
        self.assertEqual(loaded.data["pallet"]["location"], "B1")
        self.assertEqual(Pallet.objects.count(), 1)
        self.assertEqual(OccupancySnapshot.objects.count(), 1)

        unloaded = client.post(
            "/api/warehouse/unload/",
            {"location_code": "B1"},
            format="json",
        )
        self.assertEqual(unloaded.status_code, 200)
        self.assertEqual(Pallet.objects.count(), 0)
        self.assertEqual(unloaded.data["pallet"]["number"], "PAL-200")

    def test_auditor_can_view_dashboard_but_technician_cannot(self):
        auditor_response = self.client_for(self.auditor).get("/api/dashboard/")
        self.assertEqual(auditor_response.status_code, 200)
        self.assertEqual(len(auditor_response.data["history"]), 7)
        technician_response = self.client_for(self.technician).get("/api/dashboard/")
        self.assertEqual(technician_response.status_code, 403)

    def test_duplicate_location_and_transfer_point_are_rejected(self):
        client = self.client_for(self.technician)
        body = {
            "pallet_number": "PAL-300",
            "barcode": "BC-300",
            "product_name": "Sample cartons",
            "quantity": 1,
            "destination": "A1",
        }
        transfer_response = client.post("/api/warehouse/load/", body, format="json")
        self.assertEqual(transfer_response.status_code, 400)

        body["destination"] = "B1"
        body["pallet_number"] = "PAL-301"
        body["barcode"] = "BC-301"
        first = client.post("/api/warehouse/load/", body, format="json")
        self.assertEqual(first.status_code, 201)
        body["pallet_number"] = "PAL-302"
        body["barcode"] = "BC-302"
        duplicate = client.post("/api/warehouse/load/", body, format="json")
        self.assertIn(duplicate.status_code, {400, 409})

