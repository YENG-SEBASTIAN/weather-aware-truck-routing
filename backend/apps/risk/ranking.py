# Brief's ranking order, with No Travel miles compared first (the brief doesn't rank them).
from collections.abc import Sequence
from dataclasses import dataclass

from .rules import RiskLevel

# Rounding stops floating-point noise from deciding a winner.
MILES_PRECISION = 1
AVERAGE_RISK_PRECISION = 2


@dataclass(frozen=True)
class SegmentExposure:
    miles: float
    level: RiskLevel


@dataclass(frozen=True)
class RouteRiskSummary:
    route_id: str
    total_miles: float
    duration_seconds: float
    miles_by_level: dict[RiskLevel, float]
    average_risk: float  # distance-weighted, 0–4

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
    # Best first; stable sort keeps provider order on full ties.
    return sorted(summaries, key=ranking_key)
