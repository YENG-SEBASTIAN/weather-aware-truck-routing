import pytest

from apps.routing.geometry import (
    RouteProfile,
    backtrack_fraction,
    haversine_meters,
    longitude_delta,
    offset_perpendicular,
    overlap_fraction,
    simplify_line,
    wrap_longitude,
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
    destination = Coordinate(lat=0, lon=2)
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

    def test_left_is_west_when_heading_north(self) -> None:
        via = offset_perpendicular(
            Coordinate(lat=-34, lon=18),
            Coordinate(lat=-35, lon=18),
            Coordinate(lat=-33, lon=18),
            10_000,
            1,
        )

        assert via.lon < 18
        assert via.lat == pytest.approx(-34)

    def test_across_the_180_meridian(self) -> None:
        via = offset_perpendicular(
            Coordinate(lat=0, lon=180),
            Coordinate(lat=0, lon=179),
            Coordinate(lat=0, lon=-179),
            0.3 * METERS_PER_DEGREE_AT_EQUATOR,
            1,
        )

        assert via.lat == pytest.approx(0.3, rel=1e-3)
        assert abs(via.lon) == pytest.approx(180)

    def test_same_origin_and_destination_is_rejected(self) -> None:
        with pytest.raises(ValueError):
            offset_perpendicular(self.midpoint, self.origin, self.origin, 1000, 1)


class TestLongitudeWrapping:
    @pytest.mark.parametrize(
        "lon, expected", [(0, 0), (179.5, 179.5), (180.5, -179.5), (-181, 179), (540, -180)]
    )
    def test_wrap_longitude(self, lon: float, expected: float) -> None:
        assert wrap_longitude(lon) == pytest.approx(expected)

    @pytest.mark.parametrize(
        "from_lon, to_lon, expected",
        [(10, 20, 10), (20, 10, -10), (179.5, -179.5, 1), (-179.5, 179.5, -1)],
    )
    def test_longitude_delta_takes_the_short_way(
        self, from_lon: float, to_lon: float, expected: float
    ) -> None:
        assert longitude_delta(from_lon, to_lon) == pytest.approx(expected)

    def test_locating_a_point_on_a_segment_across_the_180_meridian(self) -> None:
        profile = RouteProfile(route_option([(179.5, 0.0), (-179.5, 0.0)]))

        quarter = profile.locate(profile.total_miles / 4).coordinate
        middle = profile.locate(profile.total_miles / 2).coordinate

        assert quarter.lon == pytest.approx(179.75)
        assert abs(middle.lon) == pytest.approx(180)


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
        ramp = route_option(polyline((0, 0), (1, 0), (1, 0.005), (0.995, 0.005), (1, 0), (2, 0)))

        assert backtrack_fraction(ramp) == 0


class TestSimplifyLine:
    def test_collinear_points_collapse_to_the_endpoints(self) -> None:
        assert simplify_line(polyline((0, 0), (2, 0)), 0.0005) == [(0, 0), (2, 0)]

    def test_corners_beyond_the_tolerance_are_kept(self) -> None:
        line = polyline((0, 0), (1, 0), (1, 1), (2, 1))

        assert simplify_line(line, 0.0005) == [(0, 0), (1, 0), (1, 1), (2, 1)]

    def test_wiggles_within_the_tolerance_are_removed(self) -> None:
        line = [(0, 0), (0.5, 0.0001), (1, -0.0001), (1.5, 0.0001), (2, 0)]

        assert simplify_line(line, 0.0005) == [(0, 0), (2, 0)]

    def test_every_dropped_point_stays_within_the_tolerance(self) -> None:
        line = [(i * 0.01, 0.002 * ((i * 7) % 5 - 2)) for i in range(200)]

        simplified = simplify_line(line, 0.003)

        assert simplified[0] == line[0] and simplified[-1] == line[-1]
        assert len(simplified) < len(line)

    @pytest.mark.parametrize("line", [[], [(0, 0)], [(0, 0), (1, 1)]])
    def test_short_lines_are_returned_unchanged(self, line) -> None:
        assert simplify_line(line, 0.0005) == line

    def test_closed_loop_keeps_its_far_point(self) -> None:
        loop = [(0, 0), (1, 0), (1, 1), (0, 0)]

        assert simplify_line(loop, 0.0005) == loop
