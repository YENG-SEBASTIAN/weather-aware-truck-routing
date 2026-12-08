from typing import Any

from django.utils import timezone
from rest_framework import serializers

from .constants import (
    CHECKPOINT_INTERVAL_MILES,
    DEFAULT_CHECKPOINT_INTERVAL_MILES,
    DEPARTURE_PAST_TOLERANCE,
    MAX_DEPARTURE_AHEAD,
    MAX_LOAD_LB,
    MAX_LOCATION_LENGTH,
)
from .services import TripRequest


class TripPlanRequestSerializer(serializers.Serializer):
    origin = serializers.CharField(max_length=MAX_LOCATION_LENGTH, trim_whitespace=True)
    destination = serializers.CharField(max_length=MAX_LOCATION_LENGTH, trim_whitespace=True)
    departure_at = serializers.DateTimeField()
    load_lb = serializers.IntegerField(min_value=0, max_value=MAX_LOAD_LB)
    interval_miles = serializers.ChoiceField(
        choices=CHECKPOINT_INTERVAL_MILES, default=DEFAULT_CHECKPOINT_INTERVAL_MILES
    )

    def validate_departure_at(self, value: Any) -> Any:
        now = timezone.now()
        if value < now - DEPARTURE_PAST_TOLERANCE:
            raise serializers.ValidationError("Departure time cannot be in the past.")
        if value > now + MAX_DEPARTURE_AHEAD:
            raise serializers.ValidationError(
                f"Departure must be within {MAX_DEPARTURE_AHEAD.days} days "
                "(the weather forecast horizon)."
            )
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if attrs["origin"].casefold() == attrs["destination"].casefold():
            raise serializers.ValidationError(
                {"destination": "Destination must be different from the origin."}
            )
        return attrs

    def to_trip_request(self) -> TripRequest:
        data = self.validated_data
        return TripRequest(
            origin=data["origin"],
            destination=data["destination"],
            departure_at=data["departure_at"],
            load_lb=data["load_lb"],
            interval_miles=data["interval_miles"],
        )
