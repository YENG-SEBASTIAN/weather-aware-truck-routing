"""Builders for synthetic routes and Mapbox-shaped responses (Directions v5, Geocoding v6)."""

from typing import Any

from apps.common.units import METERS_PER_MILE
from apps.routing.geometry import haversine_meters
from apps.routing.types import Coordinate, RouteOption

Point = tuple[float, float]  # (lon, lat)
STEP_DEGREES = 0.005  # denser than the 0.01° overlap cells, like real Mapbox geometry


def polyline(*corners: Point) -> list[Point]:
    """Straight runs between corners, with a vertex every STEP_DEGREES."""
    points: list[Point] = [corners[0]]
    for (lon_a, lat_a), (lon_b, lat_b) in zip(corners, corners[1:], strict=False):
        steps = max(1, round(max(abs(lon_b - lon_a), abs(lat_b - lat_a)) / STEP_DEGREES))
        points += [
            (lon_a + (lon_b - lon_a) * i / steps, lat_a + (lat_b - lat_a) * i / steps)
            for i in range(1, steps + 1)
        ]
    return points


def segment_meters(points: list[Point]) -> list[float]:
    return [
        haversine_meters(Coordinate(lat=a[1], lon=a[0]), Coordinate(lat=b[1], lon=b[0]))
        for a, b in zip(points, points[1:], strict=False)
    ]


def route_option(points: list[Point], seconds_per_mile: float = 60.0) -> RouteOption:
    distances = segment_meters(points)
    durations = [meters / METERS_PER_MILE * seconds_per_mile for meters in distances]
    return RouteOption("test", points, sum(distances), sum(durations), distances, durations)


def mapbox_route(
    points: list[Point], seconds_per_mile: float = 60.0, split_at: int | None = None
) -> dict[str, Any]:
    """A Directions route. split_at makes two legs that share the vertex at that index."""
    route = route_option(points, seconds_per_mile)
    bounds = [0, split_at, len(points) - 1] if split_at else [0, len(points) - 1]
    legs = [
        {
            "summary": "",
            "distance": sum(route.segment_distances_meters[start:end]),
            "duration": sum(route.segment_durations_seconds[start:end]),
            "steps": [],
            "annotation": {
                "distance": route.segment_distances_meters[start:end],
                "duration": route.segment_durations_seconds[start:end],
            },
        }
        for start, end in zip(bounds, bounds[1:], strict=False)
    ]
    return {
        "geometry": {"type": "LineString", "coordinates": [list(p) for p in points]},
        "distance": route.distance_meters,
        "duration": route.duration_seconds,
        "weight": route.duration_seconds,
        "weight_name": "auto",
        "legs": legs,
    }


def directions_body(*routes: dict[str, Any]) -> dict[str, Any]:
    return {"code": "Ok", "routes": list(routes), "waypoints": [], "uuid": "test"}


def geocoding_body(lon: float, lat: float, full_address: str | None, name: str) -> dict[str, Any]:
    properties: dict[str, Any] = {"feature_type": "place", "name": name}
    if full_address:
        properties["full_address"] = full_address
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": properties,
            }
        ],
    }
