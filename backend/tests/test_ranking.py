"""Route metrics and the recommendation order (docs/02 §4–5)."""

import pytest

from apps.risk.ranking import SegmentExposure, rank_routes, summarize_route
from apps.risk.rules import RiskLevel

L, M, H, S, NT = (
    RiskLevel.LOW,
    RiskLevel.MODERATE,
    RiskLevel.HIGH,
    RiskLevel.SEVERE,
    RiskLevel.NO_TRAVEL,
)
HOUR = 3600


def route(route_id: str, duration_hours: float, *segments: tuple[float, RiskLevel]):
    return summarize_route(
        route_id,
        [SegmentExposure(miles=miles, level=level) for miles, level in segments],
        duration_seconds=duration_hours * HOUR,
    )


def ranked_ids(*routes) -> list[str]:
    return [summary.route_id for summary in rank_routes(routes)]


class TestSummarizeRoute:
    def test_miles_by_level_and_distance_weighted_average(self) -> None:
        summary = route("a", 10, (100, L), (50, H), (50, S))

        assert summary.total_miles == 200
        assert summary.miles_by_level[L] == 100
        assert summary.high_miles == 50
        assert summary.severe_miles == 50
        assert summary.no_travel_miles == 0
        # (100*0 + 50*2 + 50*3) / 200 = 1.25 (weighted by miles, not by checkpoint count)
        assert summary.average_risk == pytest.approx(1.25)

    def test_short_final_segment_counts_proportionally(self) -> None:
        summary = route("a", 1, (25, L), (5, NT))
        assert summary.average_risk == pytest.approx(5 * 4 / 30)

    def test_rejects_empty_route(self) -> None:
        with pytest.raises(ValueError):
            summarize_route("a", [], duration_seconds=0)


class TestRankRoutes:
    def test_fewest_severe_miles_wins_even_if_slower(self) -> None:
        fast_risky = route("fast", 10, (150, L), (50, S))
        slow_safe = route("slow", 14, (100, L), (100, H))

        assert ranked_ids(fast_risky, slow_safe) == ["slow", "fast"]

    def test_high_miles_break_severe_tie(self) -> None:
        a = route("a", 10, (150, L), (50, H))
        b = route("b", 12, (190, L), (10, H))

        assert ranked_ids(a, b) == ["b", "a"]

    def test_average_risk_breaks_severe_and_high_tie(self) -> None:
        a = route("a", 10, (100, L), (100, M))
        b = route("b", 12, (180, L), (20, M))

        assert ranked_ids(a, b) == ["b", "a"]

    def test_travel_time_breaks_full_tie(self) -> None:
        slow = route("slow", 12, (200, L))
        fast = route("fast", 10, (200, L))

        assert ranked_ids(slow, fast) == ["fast", "slow"]

    def test_floating_point_noise_does_not_decide(self) -> None:
        a = route("a", 10, (100.0, L), (50.0000001, H))
        b = route("b", 9, (100.0, L), (50.0, H))

        assert ranked_ids(a, b) == ["b", "a"]  # high miles tie at 0.1 mi -> faster wins

    def test_any_no_travel_ranks_below_routes_without_it(self) -> None:
        # Documented addition (D3): No Travel is compared before Severe miles.
        one_no_travel_mile = route("nt", 8, (199, L), (1, NT))
        lots_of_severe = route("severe", 10, (0, L), (200, S))

        assert ranked_ids(one_no_travel_mile, lots_of_severe) == ["severe", "nt"]

    def test_three_routes_full_order(self) -> None:
        a = route("a", 9, (180, L), (20, S))
        b = route("b", 11, (180, L), (20, H))
        c = route("c", 10, (180, L), (20, H))

        assert ranked_ids(a, b, c) == ["c", "b", "a"]
