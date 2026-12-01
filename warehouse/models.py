from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        AUDITOR = "auditor", "Auditor"
        TECHNICIAN = "technician", "Technician"

    role = models.CharField(max_length=16, choices=Role.choices, default=Role.TECHNICIAN)

    def __str__(self):
        return f"{self.username} ({self.role})"


class Location(models.Model):
    code = models.CharField(max_length=2, primary_key=True)
    row = models.PositiveSmallIntegerField()
    column = models.PositiveSmallIntegerField()
    is_transfer = models.BooleanField(default=False)

    class Meta:
        ordering = ("row", "column")

    def __str__(self):
        return self.code


class Pallet(models.Model):
    number = models.CharField(max_length=48, unique=True)
    barcode = models.CharField(max_length=96, unique=True)
    product_name = models.CharField(max_length=120)
    quantity = models.PositiveIntegerField()
    location = models.OneToOneField(
        Location,
        related_name="pallet",
        on_delete=models.PROTECT,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("location__row", "location__column")

    def __str__(self):
        return f"{self.number} at {self.location_id}"


class Shuttle(models.Model):
    identifier = models.CharField(max_length=32, unique=True)
    status = models.CharField(max_length=32, default="Ready")
    battery_percent = models.PositiveSmallIntegerField(default=100)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.identifier


class OccupancySnapshot(models.Model):
    date = models.DateField(unique=True)
    occupied = models.PositiveSmallIntegerField()
    free = models.PositiveSmallIntegerField()
    is_sample = models.BooleanField(default=False)

    class Meta:
        ordering = ("date",)

    def __str__(self):
        return f"{self.date}: {self.occupied} occupied"

