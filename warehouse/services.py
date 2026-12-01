from datetime import timedelta

from django.utils import timezone

from .models import Location, OccupancySnapshot, Pallet, Shuttle


def record_today_occupancy():
    occupied = Pallet.objects.count()
    today = timezone.localdate()
    snapshot, _ = OccupancySnapshot.objects.update_or_create(
        date=today,
        defaults={"occupied": occupied, "free": 24 - occupied, "is_sample": False},
    )
    return snapshot


def ensure_recent_snapshots():
    """Fill gaps with current state so the dashboard always has seven dated values."""
    today = timezone.localdate()
    current_occupied = Pallet.objects.count()
    for offset in range(7):
        day = today - timedelta(days=6 - offset)
        OccupancySnapshot.objects.get_or_create(
            date=day,
            defaults={
                "occupied": current_occupied,
                "free": 24 - current_occupied,
                "is_sample": day != today,
            },
        )
    record_today_occupancy()
    return list(OccupancySnapshot.objects.filter(date__gte=today - timedelta(days=6), date__lte=today))


def ensure_warehouse_basics():
    for row in range(1, 6):
        for column, letter in enumerate("ABCDE", start=1):
            code = f"{letter}{row}"
            Location.objects.get_or_create(
                code=code,
                defaults={"row": row, "column": column, "is_transfer": code == "A1"},
            )
    Shuttle.objects.get_or_create(
        identifier="SH-01",
        defaults={"status": "Ready", "battery_percent": 92},
    )

