from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Location, OccupancySnapshot, Pallet, Shuttle, User


@admin.register(User)
class WarehouseUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Warehouse role", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Warehouse role", {"fields": ("role",)}),)
    list_display = ("username", "role", "is_active", "is_staff")
    list_filter = ("role", "is_active")


admin.site.register(Location)
admin.site.register(Pallet)
admin.site.register(Shuttle)
admin.site.register(OccupancySnapshot)

