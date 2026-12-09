from django.db import models

from apps.common.models import BaseModel

from .constants import CHECKPOINT_INTERVAL_MILES, MAX_LOCATION_LENGTH


class TripPlan(BaseModel):
    origin = models.CharField(max_length=MAX_LOCATION_LENGTH)
    destination = models.CharField(max_length=MAX_LOCATION_LENGTH)
    departure_at = models.DateTimeField()
    load_lb = models.PositiveIntegerField()
    interval_miles = models.PositiveSmallIntegerField(
        choices=[(miles, f"{miles} miles") for miles in CHECKPOINT_INTERVAL_MILES]
    )
    result = models.JSONField(null=True, blank=True)
    heatmap = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.origin} → {self.destination} @ {self.departure_at:%Y-%m-%d %H:%M}"
