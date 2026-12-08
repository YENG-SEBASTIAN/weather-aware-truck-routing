"""Boundary tests for the assessment's weather thresholds (docs/02 §1)."""

import math

import pytest

from apps.risk.assessment import assess_conditions
from apps.risk.rules import RiskLevel, classify_rain, classify_snow, classify_wind

L, M, H, S, NT = (
    RiskLevel.LOW,
    RiskLevel.MODERATE,
    RiskLevel.HIGH,
    RiskLevel.SEVERE,
    RiskLevel.NO_TRAVEL,
)


@pytest.mark.parametrize(
    ("wind_mph", "expected"),
    [
        (0, L),
        (24.9, L),
        (25.0, M),  # "25–34" Moderate
        (34.0, M),
        (34.9, M),  # gap between integer ranges -> stays in lower band
        (35.0, H),
        (44.9, H),
        (45.0, S),
        (54.9, S),
        (55.0, NT),  # "≥55 mph"
        (80.0, NT),
    ],
)
def test_wind_boundaries(wind_mph, expected) -> None:
    assert classify_wind(wind_mph) is expected


@pytest.mark.parametrize(
    ("rain", "expected"),
    [
        (0.0, L),
        (0.099, L),
        (0.10, M),
        (0.249, M),
        (0.25, H),  # overlapping endpoint resolved to the higher band
        (0.499, H),
        (0.50, S),
        (1.00, S),  # No Travel is strictly ">1.00"
        (1.001, NT),
    ],
)
def test_rain_boundaries(rain, expected) -> None:
    assert classify_rain(rain) is expected


@pytest.mark.parametrize(
    ("snow", "expected"),
    [
        (0.0, L),
        (0.49, L),
        (0.5, M),
        (1.0, H),
        (1.99, H),
        (2.0, S),
        (3.0, S),  # No Travel is strictly ">3.0"
        (3.01, NT),
    ],
)
def test_snow_boundaries(snow, expected) -> None:
    assert classify_snow(snow) is expected


@pytest.mark.parametrize("classify", [classify_wind, classify_rain, classify_snow])
@pytest.mark.parametrize("bad_value", [-0.1, math.nan])
def test_rejects_invalid_measurements(classify, bad_value) -> None:
    with pytest.raises(ValueError):
        classify(bad_value)


class TestAssessConditions:
    def test_overall_level_is_worst_factor_and_reports_driver(self) -> None:
        risk = assess_conditions(wind_mph=10, rain_in_per_hr=0.6, snow_in_per_hr=0, load_lb=0)

        assert risk.level is S
        assert (risk.wind_level, risk.rain_level, risk.snow_level) == (L, S, L)
        assert risk.drivers == ("rain",)

    def test_reports_every_factor_tied_at_the_worst_level(self) -> None:
        risk = assess_conditions(wind_mph=40, rain_in_per_hr=0.3, snow_in_per_hr=0, load_lb=0)

        assert risk.level is H
        assert risk.drivers == ("wind", "rain")

    def test_calm_weather_is_low_with_no_drivers(self) -> None:
        risk = assess_conditions(wind_mph=5, rain_in_per_hr=0, snow_in_per_hr=0, load_lb=45_000)

        assert risk.level is L
        assert risk.drivers == ()

    def test_load_rules_feed_into_overall_level(self) -> None:
        risk = assess_conditions(wind_mph=40, rain_in_per_hr=0, snow_in_per_hr=0, load_lb=40_001)

        assert risk.level is S
        assert risk.drivers == ("wind",)
