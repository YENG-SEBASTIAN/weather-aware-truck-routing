import uuid

from django.db import models

from apps.common.models import TimeStampedModel

from .constants import CHECKPOINT_INTERVAL_MILES, MAX_LOCATION_LENGTH


class TripPlan(TimeStampedModel):
    """
    A planned trip: the driver's inputs plus the computed result.

    Persisting plans makes results shareable by ID (/plan/:id). ``result`` stays
    empty until the planning pipeline is implemented.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    origin = models.CharField(max_length=MAX_LOCATION_LENGTH)
    destination = models.CharField(max_length=MAX_LOCATION_LENGTH)
    departure_at = models.DateTimeField()
    load_lb = models.PositiveIntegerField()
    interval_miles = models.PositiveSmallIntegerField(
        choices=[(miles, f"{miles} miles") for miles in CHECKPOINT_INTERVAL_MILES]
    )
    result = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.origin} → {self.destination} @ {self.departure_at:%Y-%m-%d %H:%M}"
