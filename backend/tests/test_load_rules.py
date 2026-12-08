"""Load-dependent wind rules (docs/02 §2). Load thresholds are strict '>' comparisons."""

import pytest

from apps.risk.rules import RiskLevel, classify_wind, classify_wind_with_load


@pytest.mark.parametrize(
    ("wind_mph", "load_lb", "expected"),
    [
        # ≥55 mph -> No Travel for any load
        (55.0, 0, RiskLevel.NO_TRAVEL),
        (70.0, 10_000, RiskLevel.NO_TRAVEL),
        # 45–54 mph + >30,000 lb -> No Travel
        (45.0, 30_000, RiskLevel.SEVERE),  # exactly 30,000 is not "> 30,000"
        (45.0, 30_001, RiskLevel.NO_TRAVEL),
        (54.9, 45_000, RiskLevel.NO_TRAVEL),
        (50.0, 20_000, RiskLevel.SEVERE),
        # 35–44 mph + >40,000 lb -> Severe
        (35.0, 40_000, RiskLevel.HIGH),  # exactly 40,000 is not "> 40,000"
        (35.0, 40_001, RiskLevel.SEVERE),
        (44.9, 45_000, RiskLevel.SEVERE),
        # 35–44 mph with 30,001–40,000 lb: only the 45–54 rule mentions 30k
        (40.0, 35_000, RiskLevel.HIGH),
        # Below 35 mph, load never matters
        (34.9, 100_000, RiskLevel.MODERATE),
        (10.0, 100_000, RiskLevel.LOW),
    ],
)
def test_load_rules(wind_mph, load_lb, expected) -> None:
    assert classify_wind_with_load(wind_mph, load_lb) is expected


@pytest.mark.parametrize("wind_mph", [0, 24.9, 25, 34.9, 35, 44.9, 45, 54.9, 55, 60])
@pytest.mark.parametrize("load_lb", [0, 30_000, 30_001, 40_000, 40_001, 80_000])
def test_load_rules_never_lower_risk(wind_mph, load_lb) -> None:
    assert classify_wind_with_load(wind_mph, load_lb) >= classify_wind(wind_mph)


def test_rejects_negative_load() -> None:
    with pytest.raises(ValueError):
        classify_wind_with_load(40, -1)
