import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from .geometry import haversine_meters, longitude_delta, wrap_longitude
from .types import Coordinate

KM_PER_DEGREE_LAT = 111.32
MIN_COS_LAT = 0.1
SPACING_GROWTH = 1.15

Line = Sequence[Sequence[float]]  # (lon, lat) pairs


@dataclass(frozen=True)
class CorridorGrid:
    cell_degrees: float
    spacing_km: float
    points: list[Coordinate]


def cell_width_degrees(cell_degrees: float, lat: float) -> float:
    return cell_degrees / max(math.cos(math.radians(lat)), MIN_COS_LAT)


def corridor_grid(
    lines: Sequence[Line], spacing_km: float, half_width_km: float, max_points: int
) -> CorridorGrid:
    """Grid cell centres within half_width_km of any line, coarsened until max_points fit."""
    if spacing_km <= 0 or half_width_km <= 0 or max_points < 1:
        raise ValueError("spacing, half-width and max_points must be positive")
    # A corridor around the longest line alone needs about 2 * width_ratio * length / spacing
    # cells, so starting there skips passes that could never fit.
    width_ratio = half_width_km / spacing_km
    estimate_km = 2 * width_ratio * max(map(_length_km, lines), default=0) / max_points
    if estimate_km > spacing_km:
        spacing_km, half_width_km = estimate_km, estimate_km * width_ratio
    while True:
        grid = _grid(lines, spacing_km, half_width_km)
        if len(grid.points) <= max_points:
            return grid
        spacing_km *= SPACING_GROWTH
        half_width_km *= SPACING_GROWTH


def _grid(lines: Sequence[Line], spacing_km: float, half_width_km: float) -> CorridorGrid:
    cell_degrees = spacing_km / KM_PER_DEGREE_LAT
    half_width_meters = half_width_km * 1000
    reach = math.ceil(half_width_km / spacing_km)
    cells: dict[tuple[int, int], Coordinate] = {}
    for sample in _samples(lines, step_km=spacing_km / 2):
        center_row = round(sample.lat / cell_degrees)
        for row in range(center_row - reach, center_row + reach + 1):
            lat = row * cell_degrees
            if abs(lat) > 90:
                continue
            width = cell_width_degrees(cell_degrees, lat)
            center_col = round(sample.lon / width)
            for col in range(center_col - reach, center_col + reach + 1):
                if (row, col) in cells:
                    continue
                center = Coordinate(lat=round(lat, 5), lon=round(wrap_longitude(col * width), 5))
                if haversine_meters(center, sample) <= half_width_meters:
                    cells[(row, col)] = center
    points = [cells[key] for key in sorted(cells)]
    return CorridorGrid(cell_degrees=cell_degrees, spacing_km=spacing_km, points=points)


def _length_km(line: Line) -> float:
    return (
        sum(
            haversine_meters(Coordinate(lat=a[1], lon=a[0]), Coordinate(lat=b[1], lon=b[0]))
            for a, b in zip(line, line[1:], strict=False)
        )
        / 1000
    )


def _samples(lines: Sequence[Line], step_km: float) -> Iterator[Coordinate]:
    """Points every step_km along each line, plus both ends."""
    step_meters = step_km * 1000
    for line in lines:
        if not line:
            continue
        previous = Coordinate(lat=line[0][1], lon=line[0][0])
        yield previous
        since_sample = 0.0
        for lon, lat in line[1:]:
            current = Coordinate(lat=lat, lon=lon)
            segment = haversine_meters(previous, current)
            lon_delta = longitude_delta(previous.lon, lon)
            along = step_meters - since_sample
            while along <= segment:
                fraction = along / segment
                yield Coordinate(
                    lat=previous.lat + (lat - previous.lat) * fraction,
                    lon=wrap_longitude(previous.lon + lon_delta * fraction),
                )
                along += step_meters
            since_sample = segment - (along - step_meters)
            previous = current
        yield previous
