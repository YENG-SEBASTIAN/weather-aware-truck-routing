from apps.risk.ranking import SegmentExposure, rank_routes, summarize_route
from apps.risk.rules import RiskLevel
from apps.trips.recommendation import build_warnings, explain_recommendation, format_duration

L, M, H, S, NT = (
    RiskLevel.LOW,
    RiskLevel.MODERATE,
    RiskLevel.HIGH,
    RiskLevel.SEVERE,
    RiskLevel.NO_TRAVEL,
)
HOUR = 3600
LABELS = {"r1": "Route A", "r2": "Route B", "r3": "Route C"}


def route(route_id: str, hours: float, *segments: tuple[float, RiskLevel]):
    exposures = [SegmentExposure(miles=miles, level=level) for miles, level in segments]
    return summarize_route(route_id, exposures, duration_seconds=hours * HOUR)


def explain(*routes) -> str:
    return explain_recommendation(rank_routes(routes), LABELS)


class TestExplainRecommendation:
    def test_decided_by_severe_miles_and_slower(self) -> None:
        reason = explain(
            route("r1", 10, (150, L), (50, S)),
            route("r2", 12, (200, L)),
            route("r3", 11, (125, L), (75, S)),
        )

        assert reason == (
            "No route has No Travel weather. "
            "Route B is recommended: it has 0 mi of Severe weather "
            "(Route A: 50 mi, Route C: 75 mi). "
            "It takes 2h 00m longer than the fastest route (Route A)."
        )

    def test_decided_by_high_miles_after_shared_zeros(self) -> None:
        reason = explain(route("r1", 10, (180, L), (20, H)), route("r2", 10, (190, L), (10, H)))

        assert reason == (
            "No route has No Travel or Severe weather. "
            "Route B is recommended: it has 10 mi of High weather (Route A: 20 mi)."
        )

    def test_no_travel_beats_any_amount_of_severe(self) -> None:
        reason = explain(route("r1", 8, (199, L), (1, NT)), route("r2", 12, (200, S)))

        assert reason.startswith("Route B is recommended: it has 0 mi of No Travel weather")

    def test_decided_by_average_risk(self) -> None:
        reason = explain(route("r1", 10, (100, L), (100, M)), route("r2", 10, (150, L), (50, M)))

        assert "Route B is recommended: it has an average risk of 0.25 (Route A: 0.50)." in reason

    def test_same_risk_fastest_route_wins(self) -> None:
        reason = explain(route("r1", 10, (200, L)), route("r2", 9, (200, L)))

        assert reason == "Weather risk is the same on every route, and Route B is the fastest."

    def test_complete_tie_keeps_provider_order(self) -> None:
        reason = explain(route("r1", 10, (200, L)), route("r2", 10, (200, L)))

        assert reason == (
            "All routes have the same weather risk and travel time; Route A is listed first."
        )

    def test_single_route(self) -> None:
        assert explain(route("r1", 10, (200, L))) == "Route A is the only route found."

    def test_shared_non_zero_miles_are_stated(self) -> None:
        reason = explain(
            route("r1", 10, (150, L), (50, S), (10, H)), route("r2", 10, (150, L), (50, S))
        )

        assert reason.startswith(
            "No route has No Travel weather. Every route has 50 mi of Severe weather."
        )

    def test_no_duration_note_when_the_recommended_route_is_fastest(self) -> None:
        reason = explain(route("r1", 9, (200, L)), route("r2", 10, (150, L), (50, H)))

        assert "longer" not in reason


class TestFormatDuration:
    def test_hours_and_minutes(self) -> None:
        assert format_duration(3900) == "1h 05m"

    def test_minutes_only(self) -> None:
        assert format_duration(45 * 60) == "45m"


class TestBuildWarnings:
    def test_no_warnings_for_a_normal_plan(self) -> None:
        ranked = rank_routes([route("r1", 10, (200, L)), route("r2", 11, (200, L))])

        assert build_warnings(ranked, route_count=3, no_forecast_checkpoints=0) == []

    def test_every_route_with_no_travel(self) -> None:
        ranked = rank_routes([route("r1", 10, (190, L), (10, NT)), route("r2", 11, (5, NT))])

        [warning] = build_warnings(ranked, route_count=3, no_forecast_checkpoints=0)

        assert warning.startswith("Every route has No Travel conditions")

    def test_one_route_with_no_travel_is_not_a_warning(self) -> None:
        ranked = rank_routes([route("r1", 10, (190, L), (10, NT)), route("r2", 11, (200, L))])

        assert build_warnings(ranked, route_count=3, no_forecast_checkpoints=0) == []

    def test_fewer_than_three_routes(self) -> None:
        ranked = rank_routes([route("r1", 10, (200, L))])

        assert build_warnings(ranked, route_count=1, no_forecast_checkpoints=0) == [
            "Only 1 route found between these locations."
        ]
        assert "Only 2 routes" in build_warnings(ranked, 2, 0)[0]

    def test_checkpoints_beyond_the_forecast_range(self) -> None:
        ranked = rank_routes([route("r1", 10, (200, L))])

        warnings = build_warnings(ranked, route_count=3, no_forecast_checkpoints=4)

        assert warnings == [
            "4 checkpoints are beyond the 16-day forecast range. "
            "They have no forecast and count as Low risk."
        ]
