import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from typing import Any

import requests
from django.conf import settings

from apps.common.exceptions import (
    ExternalServiceError,
    LocationNotFound,
    RouteNotFound,
    ServiceNotConfigured,
)

from .geometry import (
    RouteProfile,
    backtrack_fraction,
    haversine_meters,
    offset_perpendicular,
    overlap_fraction,
)
from .types import Coordinate, GeocodedPlace, RouteOption

logger = logging.getLogger(__name__)

GEOCODING_PATH = "/search/geocode/v6/forward"
DIRECTIONS_PATH = "/directions/v5/mapbox/driving/"
# No `language`: forcing one breaks matching ("München" → Münchenstein).
GEOCODING_PARAMS = {"limit": 1}
DIRECTIONS_PARAMS = {
    "geometries": "geojson",
    "overview": "full",
    "annotations": "distance,duration",
    "steps": "false",
}
NO_ROUTE_CODES = {"NoRoute", "NoSegment", "InvalidInput"}
TOO_LONG_MESSAGE = "maximum distance"

MAX_ROUTES = 3
VIA_FRACTIONS = (1 / 3, 1 / 2, 2 / 3)
VIA_OFFSET_RATIOS = (0.1, 0.2, 0.35)
MAX_VIA_REQUESTS_IN_FLIGHT = 6
# Each point of overlap costs as much as the same share of extra travel time,
# so a slower but separate corridor can beat a near-copy of a chosen route.
OVERLAP_PENALTY = 1.0
MAX_OVERLAP_RATIO = 0.9
MAX_DETOUR_RATIO = 1.5
MAX_BACKTRACK_RATIO = 0.05


class MapboxClient:
    def __init__(
        self,
        access_token: str,
        base_url: str,
        timeout_seconds: float,
        session: requests.Session | None = None,
    ) -> None:
        self._access_token = access_token
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._session = session or requests.Session()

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

    def geocode(self, query: str) -> GeocodedPlace:
        text = query.strip()
        if not text:
            raise LocationNotFound("Enter a location to search for.")

        status_code, body = self._get(GEOCODING_PATH, {"q": text, **GEOCODING_PARAMS})
        if status_code != 200:
            raise ExternalServiceError("Mapbox geocoding returned an error.")
        try:
            features = body["features"]
            if not features:
                raise LocationNotFound(f'No location found for "{text}".')
            feature = features[0]
            lon, lat = feature["geometry"]["coordinates"][:2]
            properties = feature.get("properties", {})
            label = properties.get("full_address") or properties.get("name") or text
            return GeocodedPlace(label=label, coordinate=Coordinate(lat=float(lat), lon=float(lon)))
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            raise ExternalServiceError("Mapbox geocoding returned an unexpected response.") from exc

    def get_route_options(self, origin: Coordinate, destination: Coordinate) -> list[RouteOption]:
        routes = self._directions([origin, destination], alternatives=True)
        if len(routes) < MAX_ROUTES:
            routes += self._via_point_routes(origin, destination, routes, MAX_ROUTES - len(routes))
        return [
            replace(route, route_id=f"r{number}")
            for number, route in enumerate(routes[:MAX_ROUTES], start=1)
        ]

    def _via_point_routes(
        self,
        origin: Coordinate,
        destination: Coordinate,
        existing: list[RouteOption],
        needed: int,
    ) -> list[RouteOption]:
        primary = existing[0]
        profile = RouteProfile(primary)
        straight_meters = haversine_meters(origin, destination)
        vias = [
            offset_perpendicular(
                profile.locate(profile.total_miles * fraction).coordinate,
                origin,
                destination,
                ratio * straight_meters,
                side,
            )
            for fraction in VIA_FRACTIONS
            for ratio in VIA_OFFSET_RATIOS
            for side in (1, -1)
        ]
        with ThreadPoolExecutor(max_workers=MAX_VIA_REQUESTS_IN_FLIGHT) as executor:
            candidates = list(
                executor.map(lambda via: self._via_route(origin, via, destination), vias)
            )

        pool = [c for c in candidates if c is not None and _is_reasonable_detour(c, primary)]
        chosen = list(existing)
        found: list[RouteOption] = []
        while len(found) < needed:
            scored = [
                (_alternative_score(c, primary, chosen), index)
                for index, c in enumerate(pool)
                if _max_overlap(c, chosen) <= MAX_OVERLAP_RATIO
            ]
            if not scored:
                break
            _, index = min(scored)
            best = pool.pop(index)
            chosen.append(best)
            found.append(best)
        return found

    def _via_route(
        self, origin: Coordinate, via: Coordinate, destination: Coordinate
    ) -> RouteOption | None:
        try:
            return self._directions([origin, via, destination], alternatives=False)[0]
        except (RouteNotFound, ExternalServiceError) as exc:
            logger.info("Skipped via-point route candidate: %s", type(exc).__name__)
            return None

    def _directions(self, waypoints: list[Coordinate], alternatives: bool) -> list[RouteOption]:
        path = DIRECTIONS_PATH + ";".join(f"{point.lon},{point.lat}" for point in waypoints)
        params = {**DIRECTIONS_PARAMS, "alternatives": "true" if alternatives else "false"}
        _, body = self._get(path, params)

        code = body.get("code") if isinstance(body, dict) else None
        if code in NO_ROUTE_CODES:
            if TOO_LONG_MESSAGE in str(body.get("message", "")).lower():
                raise RouteNotFound(
                    "This trip is longer than the routing provider supports (about 10,000 km)."
                )
            raise RouteNotFound()
        if code != "Ok":
            raise ExternalServiceError("Mapbox directions returned an error.")
        try:
            routes = [
                _parse_route(raw, route_id=f"mapbox-{i}") for i, raw in enumerate(body["routes"])
            ]
        except (KeyError, TypeError, ValueError) as exc:
            raise ExternalServiceError(
                "Mapbox directions returned an unexpected response."
            ) from exc
        if not routes:
            raise RouteNotFound()
        return routes

    def _get(self, path: str, params: dict[str, Any]) -> tuple[int, Any]:
        # Exception text is never surfaced: request URLs carry the access token.
        try:
            response = self._session.get(
                self._base_url + path,
                params={**params, "access_token": self._access_token},
                timeout=self._timeout_seconds,
            )
        except requests.Timeout:
            raise ExternalServiceError("Mapbox did not respond in time.") from None
        except requests.RequestException:
            raise ExternalServiceError("Could not reach Mapbox.") from None

        if response.status_code in (401, 403):
            raise ServiceNotConfigured("Mapbox rejected MAPBOX_ACCESS_TOKEN.")
        if response.status_code == 429:
            raise ExternalServiceError("Mapbox rate limit reached. Try again shortly.")
        if response.status_code >= 500:
            raise ExternalServiceError("Mapbox is unavailable. Try again shortly.")
        try:
            return response.status_code, response.json()
        except ValueError:
            raise ExternalServiceError("Mapbox returned an unreadable response.") from None


def _is_reasonable_detour(candidate: RouteOption, primary: RouteOption) -> bool:
    if candidate.distance_meters > MAX_DETOUR_RATIO * primary.distance_meters:
        return False
    if candidate.duration_seconds > MAX_DETOUR_RATIO * primary.duration_seconds:
        return False
    return backtrack_fraction(candidate) <= MAX_BACKTRACK_RATIO


def _max_overlap(candidate: RouteOption, chosen: list[RouteOption]) -> float:
    return max(overlap_fraction(candidate, route) for route in chosen)


def _alternative_score(
    candidate: RouteOption, primary: RouteOption, chosen: list[RouteOption]
) -> float:
    extra_time = candidate.duration_seconds / primary.duration_seconds - 1
    return extra_time + OVERLAP_PENALTY * _max_overlap(candidate, chosen)


def _parse_route(raw: dict[str, Any], route_id: str) -> RouteOption:
    geometry = [(float(lon), float(lat)) for lon, lat, *_ in raw["geometry"]["coordinates"]]
    legs = raw["legs"]
    distances = [float(d) for leg in legs for d in leg["annotation"]["distance"]]
    durations = [float(t) for leg in legs for t in leg["annotation"]["duration"]]
    if len(geometry) < 2 or len(distances) != len(geometry) - 1 or len(durations) != len(distances):
        raise ValueError("Route annotations do not match the geometry")
    return RouteOption(
        route_id=route_id,
        geometry=geometry,
        distance_meters=float(raw["distance"]),
        duration_seconds=float(raw["duration"]),
        segment_distances_meters=distances,
        segment_durations_seconds=durations,
    )
