"""Plain data types exchanged between the routing service and the rest of the backend."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Coordinate:
    lat: float
    lon: float


@dataclass(frozen=True)
class RouteOption:
    """One candidate route as returned by the routing provider, normalised."""

    route_id: str
    geometry: list[tuple[float, float]]  # [(lon, lat), ...] in GeoJSON order
    distance_meters: float
    duration_seconds: float
    # Per-segment annotations between consecutive geometry points. Used to compute
    # accurate checkpoint ETAs instead of assuming a constant average speed.
    segment_distances_meters: list[float]
    segment_durations_seconds: list[float]


@dataclass(frozen=True)
class Checkpoint:
    route_id: str
    index: int
    mile: float  # distance from origin along the route
    coordinate: Coordinate
    eta: datetime  # timezone-aware, UTC
    covered_miles: float  # length of route this checkpoint represents
