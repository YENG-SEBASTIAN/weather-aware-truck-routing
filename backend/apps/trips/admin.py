from django.contrib import admin

from .models import TripPlan


@admin.register(TripPlan)
class TripPlanAdmin(admin.ModelAdmin):
    list_display = (
        "origin",
        "destination",
        "departure_at",
        "load_lb",
        "interval_miles",
        "created_at",
    )
    search_fields = ("origin", "destination")
    readonly_fields = ("id", "created_at", "updated_at")
