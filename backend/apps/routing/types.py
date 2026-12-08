from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Coordinate:
    lat: float
    lon: float


@dataclass(frozen=True)
class GeocodedPlace:
    label: str
    coordinate: Coordinate


@dataclass(frozen=True)
class RouteOption:
    route_id: str
    geometry: list[tuple[float, float]]  # (lon, lat)
    distance_meters: float
    duration_seconds: float
    segment_distances_meters: list[float]
    segment_durations_seconds: list[float]


@dataclass(frozen=True)
class Checkpoint:
    route_id: str
    index: int
    mile: float
    coordinate: Coordinate
    eta: datetime  # UTC
    covered_miles: float
