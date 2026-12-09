from collections.abc import Callable, Sequence
from dataclasses import dataclass

from apps.risk.ranking import AVERAGE_RISK_PRECISION, MILES_PRECISION, RouteRiskSummary

MAX_ROUTES = 3


@dataclass(frozen=True)
class Criterion:
    name: str
    value: Callable[[RouteRiskSummary], float]
    describe: Callable[[float], str]
    is_miles: bool = True


def _miles_of(name: str) -> Callable[[float], str]:
    return lambda value: f"{value:g} mi of {name} weather"


def format_duration(seconds: float) -> str:
    minutes = round(seconds / 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes:02d}m" if hours else f"{minutes}m"


RISK_CRITERIA = (
    Criterion(
        "No Travel",
        lambda s: round(s.no_travel_miles, MILES_PRECISION),
        _miles_of("No Travel"),
    ),
    Criterion("Severe", lambda s: round(s.severe_miles, MILES_PRECISION), _miles_of("Severe")),
    Criterion("High", lambda s: round(s.high_miles, MILES_PRECISION), _miles_of("High")),
    Criterion(
        "average risk",
        lambda s: round(s.average_risk, AVERAGE_RISK_PRECISION),
        lambda value: f"an average risk of {value:.2f}",
        is_miles=False,
    ),
)


def _short(criterion: Criterion, value: float) -> str:
    return f"{value:g} mi" if criterion.is_miles else f"{value:.2f}"


def explain_recommendation(ranked: Sequence[RouteRiskSummary], labels: dict[str, str]) -> str:
    best, others = ranked[0], ranked[1:]
    label = labels[best.route_id]
    if not others:
        return f"{label} is the only route found."

    runner_up = others[0]
    sentences: list[str] = []
    none_on_any: list[str] = []
    decided = False
    for criterion in RISK_CRITERIA:
        best_value = criterion.value(best)
        if best_value != criterion.value(runner_up):
            comparison = ", ".join(
                f"{labels[other.route_id]}: {_short(criterion, criterion.value(other))}"
                for other in others
            )
            sentences.append(
                f"{label} is recommended: it has {criterion.describe(best_value)} ({comparison})."
            )
            decided = True
            break
        if criterion.is_miles and all(criterion.value(other) == best_value for other in others):
            if best_value == 0:
                none_on_any.append(criterion.name)
            else:
                sentences.append(f"Every route has {criterion.describe(best_value)}.")

    if not decided:
        if best.duration_seconds < runner_up.duration_seconds:
            return f"Weather risk is the same on every route, and {label} is the fastest."
        return f"All routes have the same weather risk and travel time; {label} is listed first."

    if none_on_any:
        sentences.insert(0, f"No route has {' or '.join(none_on_any)} weather.")

    fastest = min(ranked, key=lambda summary: summary.duration_seconds)
    extra = best.duration_seconds - fastest.duration_seconds
    if extra >= 60:
        sentences.append(
            f"It takes {format_duration(extra)} longer than the fastest route "
            f"({labels[fastest.route_id]})."
        )
    return " ".join(sentences)


def build_warnings(
    ranked: Sequence[RouteRiskSummary], route_count: int, no_forecast_checkpoints: int
) -> list[str]:
    warnings = []
    if all(summary.no_travel_miles > 0 for summary in ranked):
        warnings.append(
            "Every route has No Travel conditions at this departure time. "
            "Try a different departure time."
        )
    if route_count < MAX_ROUTES:
        noun = "route" if route_count == 1 else "routes"
        warnings.append(f"Only {route_count} {noun} found between these locations.")
    if no_forecast_checkpoints:
        noun = "checkpoint is" if no_forecast_checkpoints == 1 else "checkpoints are"
        warnings.append(
            f"{no_forecast_checkpoints} {noun} beyond the 16-day forecast range. "
            "They have no forecast and count as Low risk."
        )
    return warnings
