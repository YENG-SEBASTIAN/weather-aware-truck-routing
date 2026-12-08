# Interface only; implemented in the routing milestone. Mapbox has no truck profile (docs D8).
from django.conf import settings

from apps.common.exceptions import ServiceNotConfigured

from .types import Coordinate, RouteOption


class MapboxClient:
    def __init__(self, access_token: str, base_url: str, timeout_seconds: float) -> None:
        self._access_token = access_token
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    @classmethod
    def from_settings(cls) -> "MapboxClient":
        if not settings.MAPBOX_ACCESS_TOKEN:
            raise ServiceNotConfigured(
                "MAPBOX_ACCESS_TOKEN is not set. Add it to .env to enable routing."
            )
        return cls(
            access_token=settings.MAPBOX_ACCESS_TOKEN,
            base_url=settings.MAPBOX_BASE_URL,
            timeout_seconds=settings.EXTERNAL_API_TIMEOUT_SECONDS,
        )

    def geocode(self, query: str) -> Coordinate:
        raise NotImplementedError("Planned: routing milestone")

    def get_route_options(self, origin: Coordinate, destination: Coordinate) -> list[RouteOption]:
        raise NotImplementedError("Planned: routing milestone")
