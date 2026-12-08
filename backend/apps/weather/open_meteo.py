# Interface only. Imperial units are requested, so no conversion is needed.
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
# Batching keeps request URLs short.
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
        raise NotImplementedError("Planned: weather milestone")
