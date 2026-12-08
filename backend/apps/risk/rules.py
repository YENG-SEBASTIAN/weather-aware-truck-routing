# Single source of truth for risk thresholds (docs/02).
# Lower bounds are inclusive; rain/snow No Travel is strictly greater than the bound.
from dataclasses import dataclass
from enum import IntEnum


class RiskLevel(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def slug(self) -> str:
        return self.name.lower()


@dataclass(frozen=True)
class Threshold:
    level: RiskLevel
    bound: float
    inclusive: bool = True

    def is_reached_by(self, value: float) -> bool:
        return value >= self.bound if self.inclusive else value > self.bound


# Ascending; anything below the first threshold is LOW.

WIND_MPH_THRESHOLDS: tuple[Threshold, ...] = (
    Threshold(RiskLevel.MODERATE, 25.0),
    Threshold(RiskLevel.HIGH, 35.0),
    Threshold(RiskLevel.SEVERE, 45.0),
    Threshold(RiskLevel.NO_TRAVEL, 55.0),
)

RAIN_IN_PER_HR_THRESHOLDS: tuple[Threshold, ...] = (
    Threshold(RiskLevel.MODERATE, 0.10),
    Threshold(RiskLevel.HIGH, 0.25),
    Threshold(RiskLevel.SEVERE, 0.50),
    Threshold(RiskLevel.NO_TRAVEL, 1.00, inclusive=False),
)

SNOW_IN_PER_HR_THRESHOLDS: tuple[Threshold, ...] = (
    Threshold(RiskLevel.MODERATE, 0.5),
    Threshold(RiskLevel.HIGH, 1.0),
    Threshold(RiskLevel.SEVERE, 2.0),
    Threshold(RiskLevel.NO_TRAVEL, 3.0, inclusive=False),
)


@dataclass(frozen=True)
class LoadRule:
    min_wind_mph: float
    max_wind_mph: float
    load_over_lb: int
    level: RiskLevel

    def applies_to(self, wind_mph: float, load_lb: float) -> bool:
        return self.min_wind_mph <= wind_mph < self.max_wind_mph and load_lb > self.load_over_lb


# ≥55 mph is No Travel for any load via WIND_MPH_THRESHOLDS.
LOAD_RULES: tuple[LoadRule, ...] = (
    LoadRule(min_wind_mph=45.0, max_wind_mph=55.0, load_over_lb=30_000, level=RiskLevel.NO_TRAVEL),
    LoadRule(min_wind_mph=35.0, max_wind_mph=45.0, load_over_lb=40_000, level=RiskLevel.SEVERE),
)


def _validate_measurement(name: str, value: float) -> None:
    # value != value only for NaN.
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
    # Load rules only ever raise the level.
    _validate_measurement("load_lb", load_lb)
    level = classify_wind(wind_mph)
    for rule in LOAD_RULES:
        if rule.applies_to(wind_mph, load_lb):
            level = max(level, rule.level)
    return level
