import pytest

from apps.routing.geometry import (
    backtrack_fraction,
    haversine_meters,
    offset_perpendicular,
    overlap_fraction,
)
from apps.routing.types import Coordinate
from tests.routing_helpers import polyline, route_option

METERS_PER_DEGREE_AT_EQUATOR = 111_195


class TestHaversine:
    def test_one_degree_of_latitude(self) -> None:
        distance = haversine_meters(Coordinate(lat=0, lon=0), Coordinate(lat=1, lon=0))

        assert distance == pytest.approx(METERS_PER_DEGREE_AT_EQUATOR, rel=1e-4)

    def test_dallas_to_denver_straight_line(self) -> None:
        dallas = Coordinate(lat=32.7767, lon=-96.797)
        denver = Coordinate(lat=39.7392, lon=-104.9903)

        assert haversine_meters(dallas, denver) == pytest.approx(1_064_000, rel=0.01)


class TestOffsetPerpendicular:
    origin = Coordinate(lat=0, lon=0)
    destination = Coordinate(lat=0, lon=2)  # due east
    midpoint = Coordinate(lat=0, lon=1)

    @pytest.mark.parametrize("side, expected_lat", [(1, 0.3), (-1, -0.3)])
    def test_left_is_north_and_right_is_south_when_heading_east(
        self, side: int, expected_lat: float
    ) -> None:
        via = offset_perpendicular(
            self.midpoint, self.origin, self.destination, 0.3 * METERS_PER_DEGREE_AT_EQUATOR, side
        )

        assert via.lon == pytest.approx(1.0)
        assert via.lat == pytest.approx(expected_lat, rel=1e-3)

    def test_same_origin_and_destination_is_rejected(self) -> None:
        with pytest.raises(ValueError):
            offset_perpendicular(self.midpoint, self.origin, self.origin, 1000, 1)


class TestOverlapFraction:
    direct = route_option(polyline((0, 0), (2, 0)))

    def test_identical_routes_fully_overlap(self) -> None:
        assert overlap_fraction(self.direct, self.direct) == pytest.approx(1.0)

    def test_distant_parallel_routes_do_not_overlap(self) -> None:
        parallel = route_option(polyline((0, 0.5), (2, 0.5)))

        assert overlap_fraction(parallel, self.direct) == 0

    def test_route_sharing_part_of_its_length(self) -> None:
        # 1° on the same road, then 0.5° north and 1° on a road 0.5° away: 1 of 2.5 is shared.
        diverging = route_option(polyline((0, 0), (1, 0), (1, 0.5), (2, 0.5)))

        assert overlap_fraction(diverging, self.direct) == pytest.approx(0.4, abs=0.02)


class TestBacktrackFraction:
    def test_straight_route_never_backtracks(self) -> None:
        assert backtrack_fraction(route_option(polyline((0, 0), (2, 0)))) == 0

    def test_out_and_back_spur_is_detected(self) -> None:
        # East 1°, north 0.25° and back, then east 1°: the 0.25° return retraces the spur.
        spur = route_option(polyline((0, 0), (1, 0), (1, 0.25), (1, 0), (2, 0)))

        assert backtrack_fraction(spur) == pytest.approx(0.25 / 2.5, abs=0.02)

    def test_short_loops_such_as_interchange_ramps_are_ignored(self) -> None:
        # A ~1 km loop, shorter than the 5 km minimum.
        ramp = route_option(polyline((0, 0), (1, 0), (1, 0.005), (0.995, 0.005), (1, 0), (2, 0)))

        assert backtrack_fraction(ramp) == 0
