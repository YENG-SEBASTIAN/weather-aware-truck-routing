from datetime import UTC, datetime, timedelta, timezone

import pytest

from apps.common.units import METERS_PER_MILE
from apps.routing.checkpoints import checkpoint_miles, covered_miles, generate_checkpoints
from apps.routing.types import RouteOption

DEPARTURE = datetime(2026, 12, 9, 14, 0, tzinfo=UTC)
MINUTE = 60


def straight_route(
    seconds_per_mile: list[float], miles_per_segment: float = 1.0, route_id: str = "r1"
) -> RouteOption:
    """A west-to-east route along the equator; one segment per entry, 0.01° of longitude each."""
    count = len(seconds_per_mile)
    distances = [miles_per_segment * METERS_PER_MILE] * count
    durations = [pace * miles_per_segment for pace in seconds_per_mile]
    return RouteOption(
        route_id=route_id,
        geometry=[(i * 0.01, 0.0) for i in range(count + 1)],
        distance_meters=sum(distances),
        duration_seconds=sum(durations),
        segment_distances_meters=distances,
        segment_durations_seconds=durations,
    )


def at_60_mph(miles: int) -> RouteOption:
    return straight_route([60.0] * miles)


class TestPlacement:
    def test_origin_every_interval_and_destination(self) -> None:
        checkpoints = generate_checkpoints(at_60_mph(100), 25, DEPARTURE)

        assert [cp.mile for cp in checkpoints] == pytest.approx([0, 25, 50, 75, 100])
        assert [cp.index for cp in checkpoints] == [0, 1, 2, 3, 4]
        assert {cp.route_id for cp in checkpoints} == {"r1"}

    def test_positions_are_interpolated_along_the_geometry(self) -> None:
        checkpoints = generate_checkpoints(at_60_mph(100), 25, DEPARTURE)

        assert [cp.coordinate.lon for cp in checkpoints] == pytest.approx([0, 0.25, 0.5, 0.75, 1.0])
        assert all(cp.coordinate.lat == 0 for cp in checkpoints)

    def test_point_inside_a_long_segment(self) -> None:
        route = straight_route([60.0], miles_per_segment=50)  # one 50-mile segment

        midpoint = generate_checkpoints(route, 25, DEPARTURE)[1]

        assert midpoint.mile == 25
        assert midpoint.coordinate.lon == pytest.approx(0.005)
        assert midpoint.eta == DEPARTURE + timedelta(minutes=25)

    def test_route_shorter_than_the_interval_has_origin_and_destination(self) -> None:
        checkpoints = generate_checkpoints(at_60_mph(8), 10, DEPARTURE)

        assert [cp.mile for cp in checkpoints] == [0, 8]
        assert [cp.covered_miles for cp in checkpoints] == [4, 4]
        assert checkpoints[-1].eta == DEPARTURE + timedelta(minutes=8)

    def test_exact_multiple_does_not_duplicate_the_destination(self) -> None:
        assert checkpoint_miles(100, 50) == [0, 50, 100]

    def test_regular_checkpoint_right_before_the_destination_is_dropped(self) -> None:
        assert checkpoint_miles(100.05, 25) == [0, 25, 50, 75, 100.05]

    def test_regular_checkpoint_beyond_the_threshold_is_kept(self) -> None:
        assert checkpoint_miles(100.2, 25) == [0, 25, 50, 75, 100, 100.2]

    @pytest.mark.parametrize("interval, expected_count", [(10, 12), (25, 6), (50, 4)])
    def test_each_interval(self, interval: int, expected_count: int) -> None:
        checkpoints = generate_checkpoints(straight_route([60.0] * 1037, 0.1), interval, DEPARTURE)

        assert len(checkpoints) == expected_count
        assert checkpoints[-1].mile == pytest.approx(103.7)

    def test_zero_length_route_has_a_single_checkpoint(self) -> None:
        assert checkpoint_miles(0, 25) == [0]

    def test_non_positive_interval_is_rejected(self) -> None:
        with pytest.raises(ValueError):
            checkpoint_miles(100, 0)


class TestEta:
    def test_constant_speed(self) -> None:
        checkpoints = generate_checkpoints(at_60_mph(100), 25, DEPARTURE)

        assert [cp.eta - DEPARTURE for cp in checkpoints] == [
            timedelta(minutes=m) for m in (0, 25, 50, 75, 100)
        ]

    def test_slow_middle_section_delays_every_later_checkpoint(self) -> None:
        # 40 mi at 60 mph, 20 mi at 15 mph, 40 mi at 60 mph.
        route = straight_route([60.0] * 40 + [240.0] * 20 + [60.0] * 40)

        checkpoints = generate_checkpoints(route, 25, DEPARTURE)

        assert [(cp.eta - DEPARTURE).total_seconds() / MINUTE for cp in checkpoints] == (
            pytest.approx([0, 25, 40 + 10 * 4, 40 + 80 + 15, 40 + 80 + 40])
        )

    def test_eta_is_returned_in_utc(self) -> None:
        departure = datetime(2026, 12, 9, 16, 0, tzinfo=timezone(timedelta(hours=2)))

        checkpoints = generate_checkpoints(at_60_mph(30), 25, departure)

        assert checkpoints[0].eta == DEPARTURE
        assert checkpoints[0].eta.utcoffset() == timedelta(0)

    def test_naive_departure_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="timezone-aware"):
            generate_checkpoints(at_60_mph(30), 25, datetime(2026, 12, 9, 14, 0))


class TestCoveredMiles:
    def test_half_the_gap_to_each_neighbour(self) -> None:
        checkpoints = generate_checkpoints(at_60_mph(100), 25, DEPARTURE)

        assert [cp.covered_miles for cp in checkpoints] == pytest.approx([12.5, 25, 25, 25, 12.5])

    @pytest.mark.parametrize("interval", [10, 25, 50])
    def test_adds_up_to_the_route_length(self, interval: int) -> None:
        checkpoints = generate_checkpoints(straight_route([60.0] * 1037, 0.1), interval, DEPARTURE)

        assert sum(cp.covered_miles for cp in checkpoints) == pytest.approx(103.7)

    def test_short_final_segment(self) -> None:
        assert covered_miles([0, 25, 50, 60]) == [12.5, 25, 17.5, 5]


class TestProviderTotals:
    def test_annotations_are_scaled_to_the_reported_route_totals(self) -> None:
        route = at_60_mph(99)
        route = RouteOption(
            route_id=route.route_id,
            geometry=route.geometry,
            # The provider reports 100 mi, but the annotations add up to 99 mi.
            distance_meters=100 * METERS_PER_MILE,
            duration_seconds=100 * MINUTE,
            segment_distances_meters=route.segment_distances_meters,
            segment_durations_seconds=route.segment_durations_seconds,
        )

        checkpoints = generate_checkpoints(route, 50, DEPARTURE)

        assert checkpoints[-1].mile == pytest.approx(100)
        assert checkpoints[-1].eta == DEPARTURE + timedelta(minutes=100)
        assert checkpoints[-1].coordinate.lon == pytest.approx(0.99)

    def test_mismatched_annotations_are_rejected(self) -> None:
        route = at_60_mph(10)
        broken = RouteOption(
            route_id="r1",
            geometry=route.geometry,
            distance_meters=route.distance_meters,
            duration_seconds=route.duration_seconds,
            segment_distances_meters=route.segment_distances_meters[:-1],
            segment_durations_seconds=route.segment_durations_seconds,
        )

        with pytest.raises(ValueError, match="one entry per geometry segment"):
            generate_checkpoints(broken, 25, DEPARTURE)

    def test_single_point_route_is_rejected(self) -> None:
        route = RouteOption("r1", [(0.0, 0.0)], 0, 0, [], [])

        with pytest.raises(ValueError, match="at least two points"):
            generate_checkpoints(route, 25, DEPARTURE)
