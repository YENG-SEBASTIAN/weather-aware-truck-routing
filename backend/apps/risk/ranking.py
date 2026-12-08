"""
Route-level risk metrics and route recommendation.

Ranking order from the brief:
    1. Fewest Severe miles
    2. Fewest High miles
    3. Lowest average risk
    4. Shortest travel time

Documented addition (docs/05-decisions-log.md, D3): the brief never mentions
No Travel. A route with any No Travel miles must not beat one without, so
No Travel miles are compared BEFORE the brief's four criteria. When no route
has No Travel miles, the ordering is exactly the brief's.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from .rules import RiskLevel

# Rounding prevents floating-point noise from deciding a winner.
MILES_PRECISION = 1  # decimal places (0.1 mi)
AVERAGE_RISK_PRECISION = 2  # decimal places


@dataclass(frozen=True)
class SegmentExposure:
    """Miles of route represented by one checkpoint, and that checkpoint's level."""

    miles: float
    level: RiskLevel


@dataclass(frozen=True)
class RouteRiskSummary:
    route_id: str
    total_miles: float
    duration_seconds: float
    miles_by_level: dict[RiskLevel, float]
    average_risk: float  # distance-weighted mean of RiskLevel scores (0–4)

    @property
    def no_travel_miles(self) -> float:
        return self.miles_by_level[RiskLevel.NO_TRAVEL]

    @property
    def severe_miles(self) -> float:
        return self.miles_by_level[RiskLevel.SEVERE]

    @property
    def high_miles(self) -> float:
        return self.miles_by_level[RiskLevel.HIGH]


def summarize_route(
    route_id: str, segments: Sequence[SegmentExposure], duration_seconds: float
) -> RouteRiskSummary:
    if not segments:
        raise ValueError("A route needs at least one segment to be summarized")
    if any(segment.miles < 0 for segment in segments):
        raise ValueError("Segment miles must be non-negative")

    miles_by_level = {level: 0.0 for level in RiskLevel}
    for segment in segments:
        miles_by_level[segment.level] += segment.miles

    total_miles = sum(segment.miles for segment in segments)
    weighted = sum(segment.miles * int(segment.level) for segment in segments)
    average_risk = weighted / total_miles if total_miles > 0 else 0.0

    return RouteRiskSummary(
        route_id=route_id,
        total_miles=total_miles,
        duration_seconds=duration_seconds,
        miles_by_level=miles_by_level,
        average_risk=average_risk,
    )


def ranking_key(summary: RouteRiskSummary) -> tuple[float, float, float, float, float]:
    return (
        round(summary.no_travel_miles, MILES_PRECISION),
        round(summary.severe_miles, MILES_PRECISION),
        round(summary.high_miles, MILES_PRECISION),
        round(summary.average_risk, AVERAGE_RISK_PRECISION),
        summary.duration_seconds,
    )


def rank_routes(summaries: Sequence[RouteRiskSummary]) -> list[RouteRiskSummary]:
    """Return routes best-first. The first element is the recommended route.

    Sorting is stable, so fully tied routes keep the provider's original order.
    """
    return sorted(summaries, key=ranking_key)
