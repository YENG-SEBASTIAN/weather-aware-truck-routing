"""
Central weather-risk rules. THE single source of truth for every threshold.

Values come from the Spotter assessment brief. Do not copy them anywhere else
(views, serializers, frontend): import from here.

Boundary convention
-------------------
The brief's ranges touch or overlap at their endpoints (rain "0.10–0.25" and
"0.25–0.50" both include 0.25) and wind uses integer ranges that leave gaps
for decimal readings ("25–34" then "35–44": where does 34.5 go?).

We resolve this consistently without moving any published number:

* Each band's LOWER bound is INCLUSIVE and it extends up to the next band's
  lower bound. So 0.25 in/hr is High (the higher band), 34.5 mph is Moderate.
* Where the brief writes No Travel as a strict "greater than" (rain > 1.00,
  snow > 3.0), that threshold is EXCLUSIVE: exactly 1.00 in/hr stays Severe.
* Wind No Travel is written "≥ 55 mph", so 55.0 is No Travel.

See docs/02-risk-and-recommendation-rules.md for the full table and tests.
"""

from dataclasses import dataclass
from enum import IntEnum


class RiskLevel(IntEnum):
    """Ordered risk levels. The integer value is the score used for averaging."""

    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def slug(self) -> str:
        """API/JSON representation, e.g. ``"no_travel"``."""
        return self.name.lower()


@dataclass(frozen=True)
class Threshold:
    """A value at or above ``bound`` (or strictly above, if not inclusive) reaches ``level``."""

    level: RiskLevel
    bound: float
    inclusive: bool = True

    def is_reached_by(self, value: float) -> bool:
        return value >= self.bound if self.inclusive else value > self.bound


# Thresholds are listed in ascending order. Anything below the first is LOW.

WIND_MPH_THRESHOLDS: tuple[Threshold, ...] = (
    Threshold(RiskLevel.MODERATE, 25.0),
    Threshold(RiskLevel.HIGH, 35.0),
    Threshold(RiskLevel.SEVERE, 45.0),
    Threshold(RiskLevel.NO_TRAVEL, 55.0),  # "≥55 mph"
)

RAIN_IN_PER_HR_THRESHOLDS: tuple[Threshold, ...] = (
    Threshold(RiskLevel.MODERATE, 0.10),
    Threshold(RiskLevel.HIGH, 0.25),
    Threshold(RiskLevel.SEVERE, 0.50),
    Threshold(RiskLevel.NO_TRAVEL, 1.00, inclusive=False),  # ">1.00"
)

SNOW_IN_PER_HR_THRESHOLDS: tuple[Threshold, ...] = (
    Threshold(RiskLevel.MODERATE, 0.5),
    Threshold(RiskLevel.HIGH, 1.0),
    Threshold(RiskLevel.SEVERE, 2.0),
    Threshold(RiskLevel.NO_TRAVEL, 3.0, inclusive=False),  # ">3.0"
)


@dataclass(frozen=True)
class LoadRule:
    """
    Raise wind risk to ``level`` when wind is in [min_wind_mph, max_wind_mph)
    AND the load is strictly greater than ``load_over_lb``.
    """

    min_wind_mph: float
    max_wind_mph: float
    load_over_lb: int
    level: RiskLevel

    def applies_to(self, wind_mph: float, load_lb: float) -> bool:
        return self.min_wind_mph <= wind_mph < self.max_wind_mph and load_lb > self.load_over_lb


# "≥55 mph → No Travel for any load" is already guaranteed by WIND_MPH_THRESHOLDS.
LOAD_RULES: tuple[LoadRule, ...] = (
    LoadRule(min_wind_mph=45.0, max_wind_mph=55.0, load_over_lb=30_000, level=RiskLevel.NO_TRAVEL),
    LoadRule(min_wind_mph=35.0, max_wind_mph=45.0, load_over_lb=40_000, level=RiskLevel.SEVERE),
)


def _validate_measurement(name: str, value: float) -> None:
    # `value != value` is True only for NaN.
    if value != value or value < 0:
        raise ValueError(f"{name} must be a non-negative number, got {value!r}")


def _classify(value: float, thresholds: tuple[Threshold, ...]) -> RiskLevel:
    level = RiskLevel.LOW
    for threshold in thresholds:
        if threshold.is_reached_by(value):
            level = threshold.level
    return level


def classify_wind(wind_mph: float) -> RiskLevel:
    _validate_measurement("wind_mph", wind_mph)
    return _classify(wind_mph, WIND_MPH_THRESHOLDS)


def classify_rain(rain_in_per_hr: float) -> RiskLevel:
    _validate_measurement("rain_in_per_hr", rain_in_per_hr)
    return _classify(rain_in_per_hr, RAIN_IN_PER_HR_THRESHOLDS)


def classify_snow(snow_in_per_hr: float) -> RiskLevel:
    _validate_measurement("snow_in_per_hr", snow_in_per_hr)
    return _classify(snow_in_per_hr, SNOW_IN_PER_HR_THRESHOLDS)


def classify_wind_with_load(wind_mph: float, load_lb: float) -> RiskLevel:
    """Wind level after load rules. Load rules only ever RAISE the level."""
    _validate_measurement("load_lb", load_lb)
    level = classify_wind(wind_mph)
    for rule in LOAD_RULES:
        if rule.applies_to(wind_mph, load_lb):
            level = max(level, rule.level)
    return level
