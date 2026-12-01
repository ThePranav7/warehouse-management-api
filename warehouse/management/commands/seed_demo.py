import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from warehouse.models import OccupancySnapshot
from warehouse.services import ensure_warehouse_basics, record_today_occupancy


class Command(BaseCommand):
    help = "Create or update demo accounts and reproducible warehouse sample data."

    def handle(self, *args, **options):
        roles = (
            ("ADMIN", "demo_admin", "admin"),
            ("AUDITOR", "demo_auditor", "auditor"),
            ("TECHNICIAN", "demo_technician", "technician"),
        )
        account_values = []
        for suffix, default_username, role in roles:
            username = os.getenv(f"EVAL_{suffix}_USERNAME", default_username).strip()
            password = os.getenv(f"EVAL_{suffix}_PASSWORD", "")
            if not username or not password:
                raise CommandError(
                    f"Set EVAL_{suffix}_USERNAME and EVAL_{suffix}_PASSWORD before seeding."
                )
            if any(character.isspace() for character in password) or not 12 <= len(password) <= 128:
                raise CommandError(
                    f"EVAL_{suffix}_PASSWORD must contain 12 to 128 non-space characters."
                )
            account_values.append((username, password, role))

        User = get_user_model()
        for username, password, role in account_values:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"role": role, "is_active": True},
            )
            user.role = role
            user.is_active = True
            user.set_password(password)
            user.save()
            self.stdout.write(f"{'Created' if created else 'Updated'} {role} account {username}.")

        ensure_warehouse_basics()
        today = timezone.localdate()
        sample_occupancy = (6, 8, 7, 10, 9, 11)
        for index, occupied in enumerate(sample_occupancy):
            day = today - timedelta(days=6 - index)
            OccupancySnapshot.objects.get_or_create(
                date=day,
                defaults={"occupied": occupied, "free": 24 - occupied, "is_sample": True},
            )
        record_today_occupancy()
        self.stdout.write(self.style.SUCCESS("Warehouse locations, shuttle and seven-day history are ready."))

