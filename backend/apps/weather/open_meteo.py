"""
Open-Meteo forecast integration (no API key required).

Status: interface only. The HTTP call is implemented in the weather milestone.

We request imperial units directly from the API so no unit conversion happens
in our code: wind in mph, precipitation and snowfall in inches. Hourly values
for rain/snowfall are totals over the preceding hour, i.e. in/hr.
"""

from collections.abc import Sequence
from datetime import datetime

from django.conf import settings

from apps.routing.types import Coordinate

from .types import WeatherConditions

HOURLY_VARIABLES = ("wind_speed_10m", "wind_gusts_10m", "rain", "snowfall")
UNIT_PARAMS = {
    "wind_speed_unit": "mph",
    "precipitation_unit": "inch",
    "timezone": "UTC",
}
# Open-Meteo accepts many coordinates per request; batching keeps URLs short.
MAX_COORDINATES_PER_REQUEST = 100


class OpenMeteoClient:
    def __init__(self, base_url: str, timeout_seconds: float) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    @classmethod
    def from_settings(cls) -> "OpenMeteoClient":
        return cls(
            base_url=settings.OPEN_METEO_BASE_URL,
            timeout_seconds=settings.EXTERNAL_API_TIMEOUT_SECONDS,
        )

    def get_hourly_forecasts(
        self, coordinates: Sequence[Coordinate], start: datetime, end: datetime
    ) -> list[list[WeatherConditions]]:
        """Hourly forecasts for each coordinate (same order as input) between start and end."""
        raise NotImplementedError("Planned: weather milestone")
