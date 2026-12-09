import math
from bisect import bisect_right
from dataclasses import dataclass
from itertools import accumulate

from apps.common.units import METERS_PER_MILE

from .types import Coordinate, RouteOption

EARTH_RADIUS_METERS = 6_371_008.8
OVERLAP_CELL_DEGREES = 0.01


@dataclass(frozen=True)
class Position:
    coordinate: Coordinate
    elapsed_seconds: float


def wrap_longitude(lon: float) -> float:
    return (lon + 180) % 360 - 180


def longitude_delta(from_lon: float, to_lon: float) -> float:
    return wrap_longitude(to_lon - from_lon)


def _cumulative(values: list[float], expected_total: float) -> list[float]:
    if any(value < 0 for value in values):
        raise ValueError("Segment values must be non-negative")
    running = [0.0, *accumulate(values)]
    measured = running[-1]
    scale = expected_total / measured if measured > 0 and expected_total > 0 else 1.0
    return [value * scale for value in running]


class RouteProfile:
    def __init__(self, route: RouteOption) -> None:
        segment_count = len(route.geometry) - 1
        if segment_count < 1:
            raise ValueError("A route needs at least two points")
        if (
            len(route.segment_distances_meters) != segment_count
            or len(route.segment_durations_seconds) != segment_count
        ):
            raise ValueError("Segment annotations need one entry per geometry segment")

        self._geometry = route.geometry
        cumulative_meters = _cumulative(route.segment_distances_meters, route.distance_meters)
        self._cumulative_miles = [meters / METERS_PER_MILE for meters in cumulative_meters]
        self._cumulative_seconds = _cumulative(
            route.segment_durations_seconds, route.duration_seconds
        )

    @property
    def total_miles(self) -> float:
        return self._cumulative_miles[-1]

    @property
    def total_seconds(self) -> float:
        return self._cumulative_seconds[-1]

    def locate(self, mile: float) -> Position:
        if mile <= 0:
            return self._position_at_vertex(0)
        if mile >= self.total_miles:
            return self._position_at_vertex(len(self._geometry) - 1)

        index = bisect_right(self._cumulative_miles, mile) - 1
        start_mile = self._cumulative_miles[index]
        segment_miles = self._cumulative_miles[index + 1] - start_mile
        fraction = (mile - start_mile) / segment_miles if segment_miles > 0 else 0.0

        (lon_a, lat_a), (lon_b, lat_b) = self._geometry[index], self._geometry[index + 1]
        start_seconds = self._cumulative_seconds[index]
        segment_seconds = self._cumulative_seconds[index + 1] - start_seconds
        return Position(
            coordinate=Coordinate(
                lat=lat_a + (lat_b - lat_a) * fraction,
                lon=wrap_longitude(lon_a + longitude_delta(lon_a, lon_b) * fraction),
            ),
            elapsed_seconds=start_seconds + segment_seconds * fraction,
        )

    def _position_at_vertex(self, index: int) -> Position:
        lon, lat = self._geometry[index]
        return Position(Coordinate(lat=lat, lon=lon), self._cumulative_seconds[index])


def haversine_meters(a: Coordinate, b: Coordinate) -> float:
    lat_a, lat_b = math.radians(a.lat), math.radians(b.lat)
    d_lat = lat_b - lat_a
    d_lon = math.radians(b.lon - a.lon)
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat_a) * math.cos(lat_b) * math.sin(d_lon / 2) ** 2
    return 2 * EARTH_RADIUS_METERS * math.asin(math.sqrt(h))


def offset_perpendicular(
    point: Coordinate,
    origin: Coordinate,
    destination: Coordinate,
    distance_meters: float,
    side: int,
) -> Coordinate:
    """side: +1 moves left of the origin→destination direction, -1 right."""
    meters_per_degree = math.radians(EARTH_RADIUS_METERS)
    lon_scale = math.cos(math.radians(point.lat))
    dx = longitude_delta(origin.lon, destination.lon) * lon_scale
    dy = destination.lat - origin.lat
    length = math.hypot(dx, dy)
    if length == 0:
        raise ValueError("Origin and destination must differ to define a direction")
    perp_x, perp_y = -dy / length * side, dx / length * side
    offset_degrees = distance_meters / meters_per_degree
    lat = max(-85.0, min(85.0, point.lat + perp_y * offset_degrees))
    lon = wrap_longitude(point.lon + perp_x * offset_degrees / lon_scale)
    return Coordinate(lat=lat, lon=lon)


def _cell(lon: float, lat: float) -> tuple[int, int]:
    return math.floor(lon / OVERLAP_CELL_DEGREES), math.floor(lat / OVERLAP_CELL_DEGREES)


def overlap_fraction(candidate: RouteOption, other: RouteOption) -> float:
    other_cells = {_cell(lon, lat) for lon, lat in other.geometry}
    total = sum(candidate.segment_distances_meters)
    if total <= 0:
        return 1.0

    shared = 0.0
    for (lon, lat), meters in zip(
        candidate.geometry, candidate.segment_distances_meters, strict=False
    ):
        cx, cy = _cell(lon, lat)
        if any((cx + i, cy + j) in other_cells for i in (-1, 0, 1) for j in (-1, 0, 1)):
            shared += meters
    return shared / total


def backtrack_fraction(route: RouteOption, min_loop_meters: float = 5_000) -> float:
    total = sum(route.segment_distances_meters)
    if total <= 0:
        return 0.0

    first_seen_at: dict[tuple[int, int], float] = {}
    travelled = 0.0
    backtracked = 0.0
    for (lon, lat), meters in zip(route.geometry, route.segment_distances_meters, strict=False):
        cell = _cell(lon, lat)
        first = first_seen_at.setdefault(cell, travelled)
        if travelled - first > min_loop_meters:
            backtracked += meters
        travelled += meters
    return backtracked / total


def simplify_line(
    points: list[tuple[float, float]], tolerance_degrees: float
) -> list[tuple[float, float]]:
    if len(points) <= 2:
        return list(points)

    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        (x1, y1), (x2, y2) = points[first], points[last]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        farthest, farthest_distance = -1, tolerance_degrees
        for i in range(first + 1, last):
            x, y = points[i]
            distance = (
                abs(dy * x - dx * y + x2 * y1 - y2 * x1) / length
                if length
                else math.hypot(x - x1, y - y1)
            )
            if distance > farthest_distance:
                farthest, farthest_distance = i, distance
        if farthest != -1:
            keep[farthest] = True
            stack += [(first, farthest), (farthest, last)]
    return [point for point, kept in zip(points, keep, strict=True) if kept]
