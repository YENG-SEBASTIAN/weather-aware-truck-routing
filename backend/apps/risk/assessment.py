"""Checkpoint-level risk: combine wind (with load rules), rain and snow."""

from dataclasses import dataclass

from .rules import RiskLevel, classify_rain, classify_snow, classify_wind_with_load


@dataclass(frozen=True)
class CheckpointRisk:
    level: RiskLevel
    wind_level: RiskLevel
    rain_level: RiskLevel
    snow_level: RiskLevel
    # Factors that produced the overall level, e.g. ("wind",). Empty when LOW.
    drivers: tuple[str, ...]


def assess_conditions(
    *, wind_mph: float, rain_in_per_hr: float, snow_in_per_hr: float, load_lb: float
) -> CheckpointRisk:
    """Overall level is the worst of the three factors."""
    factor_levels = {
        "wind": classify_wind_with_load(wind_mph, load_lb),
        "rain": classify_rain(rain_in_per_hr),
        "snow": classify_snow(snow_in_per_hr),
    }
    level = max(factor_levels.values())
    drivers = (
        tuple(name for name, lvl in factor_levels.items() if lvl == level)
        if level > RiskLevel.LOW
        else ()
    )
    return CheckpointRisk(
        level=level,
        wind_level=factor_levels["wind"],
        rain_level=factor_levels["rain"],
        snow_level=factor_levels["snow"],
        drivers=drivers,
    )
