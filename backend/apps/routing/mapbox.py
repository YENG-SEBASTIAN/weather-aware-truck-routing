"""
Mapbox integration: geocoding and alternative routes.

Status: interface only. The HTTP calls are implemented in the routing milestone.

Planned requests
----------------
Geocoding (v6 forward):
    GET {base}/search/geocode/v6/forward?q=<text>&limit=1&access_token=<token>

Directions (v5):
    GET {base}/directions/v5/mapbox/driving/{lon,lat};{lon,lat}
        ?alternatives=true          # primary + up to 2 alternatives (3 total)
        &geometries=geojson
        &overview=full
        &annotations=distance,duration  # per-segment data for accurate ETAs
        &access_token=<token>

Known limitation: Mapbox has no truck profile, so load weight cannot influence
the road network. Load weight is applied in risk scoring (apps.risk.rules).
"""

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
        """Resolve free text (e.g. "Dallas, TX") to a coordinate."""
        raise NotImplementedError("Planned: routing milestone")

    def get_route_options(self, origin: Coordinate, destination: Coordinate) -> list[RouteOption]:
        """Return up to 3 alternative driving routes, best (provider order) first."""
        raise NotImplementedError("Planned: routing milestone")
