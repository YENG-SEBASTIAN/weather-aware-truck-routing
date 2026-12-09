import pytest

from apps.routing.corridor import cell_width_degrees, corridor_grid
from apps.routing.geometry import haversine_meters
from apps.routing.types import Coordinate
from tests.routing_helpers import polyline

EAST_WEST = polyline((-1.0, 40.0), (1.0, 40.0))


def distance_to_line_km(point: Coordinate, line) -> float:
    return min(haversine_meters(point, Coordinate(lat=lat, lon=lon)) for lon, lat in line) / 1000


class TestCorridorGrid:
    def test_every_point_is_inside_the_corridor(self) -> None:
        grid = corridor_grid([EAST_WEST], spacing_km=25, half_width_km=50, max_points=1000)

        assert grid.points
        assert all(distance_to_line_km(point, EAST_WEST) <= 50.5 for point in grid.points)

    def test_the_whole_corridor_is_covered(self) -> None:
        grid = corridor_grid([EAST_WEST], spacing_km=25, half_width_km=50, max_points=1000)

        for lon, lat in EAST_WEST[::20]:
            sample = Coordinate(lat=lat, lon=lon)
            nearest_km = min(haversine_meters(sample, point) for point in grid.points) / 1000
            assert nearest_km < 25

    def test_cells_are_about_square_on_the_ground(self) -> None:
        grid = corridor_grid([EAST_WEST], spacing_km=25, half_width_km=50, max_points=1000)
        width = cell_width_degrees(grid.cell_degrees, 40.0)

        west = Coordinate(lat=40.0, lon=0.0)
        east = Coordinate(lat=40.0, lon=width)
        assert haversine_meters(west, east) / 1000 == pytest.approx(25, rel=0.02)

    def test_overlapping_routes_share_cells(self) -> None:
        one = corridor_grid([EAST_WEST], spacing_km=25, half_width_km=50, max_points=1000)
        twice = corridor_grid(
            [EAST_WEST, EAST_WEST], spacing_km=25, half_width_km=50, max_points=1000
        )

        assert twice.points == one.points

    def test_long_routes_are_coarsened_to_the_cap(self) -> None:
        long_line = polyline((-100.0, 35.0), (-80.0, 35.0))

        grid = corridor_grid([long_line], spacing_km=25, half_width_km=50, max_points=300)

        assert 0 < len(grid.points) <= 300
        assert grid.spacing_km > 25

    def test_points_are_deterministic_and_unique(self) -> None:
        grid = corridor_grid([EAST_WEST], spacing_km=25, half_width_km=50, max_points=1000)

        assert len(set(grid.points)) == len(grid.points)
        assert grid.points == corridor_grid([EAST_WEST], 25, 50, 1000).points

    def test_routes_crossing_the_antimeridian(self) -> None:
        line = [(179.5, -17.0), (-179.5, -17.0)]

        grid = corridor_grid([line], spacing_km=25, half_width_km=50, max_points=1000)

        assert grid.points
        assert all(-180 <= point.lon <= 180 for point in grid.points)
        assert all(
            distance_to_line_km(
                point,
                polyline((179.5, -17.0), (180.0, -17.0))
                + polyline((-180.0, -17.0), (-179.5, -17.0)),
            )
            <= 50.5
            for point in grid.points
        )

    @pytest.mark.parametrize("args", [(0, 50, 10), (25, 0, 10), (25, 50, 0)])
    def test_invalid_arguments(self, args) -> None:
        with pytest.raises(ValueError):
            corridor_grid([EAST_WEST], *args)
