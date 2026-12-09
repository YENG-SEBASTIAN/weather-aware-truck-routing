from datetime import UTC, datetime, timedelta, timezone

import pytest

from apps.routing.types import Coordinate
from apps.weather.forecast import (
    ceil_hour,
    conditions_at,
    floor_hour,
    grid_cell,
    nearest_hour,
)
from apps.weather.open_meteo import forecast_horizon
from apps.weather.types import HourlyForecast, WeatherConditions


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 9, hour, minute, tzinfo=UTC)


def hourly(*hours: int) -> HourlyForecast:
    return {
        at(h): WeatherConditions(
            at(h), wind_mph=h, gust_mph=h + 100, rain_in_per_hr=h / 100, snow_in_per_hr=h / 1000
        )
        for h in hours
    }


class TestHourRounding:
    @pytest.mark.parametrize(
        "moment, floor, ceil, nearest",
        [
            (at(14), at(14), at(14), at(14)),
            (at(14, 20), at(14), at(15), at(14)),
            (at(14, 30), at(14), at(15), at(15)),
            (at(14, 40), at(14), at(15), at(15)),
            (at(23, 50), at(23), at(23) + timedelta(hours=1), at(23) + timedelta(hours=1)),
        ],
    )
    def test_floor_ceil_nearest(
        self, moment: datetime, floor: datetime, ceil: datetime, nearest: datetime
    ) -> None:
        assert (floor_hour(moment), ceil_hour(moment), nearest_hour(moment)) == (
            floor,
            ceil,
            nearest,
        )

    def test_seconds_count_towards_the_next_hour(self) -> None:
        assert ceil_hour(at(14) + timedelta(seconds=1)) == at(15)

    def test_results_are_utc(self) -> None:
        local = datetime(2026, 12, 9, 16, 20, tzinfo=timezone(timedelta(hours=2)))

        assert floor_hour(local) == at(14)
        assert floor_hour(local).tzinfo == UTC


class TestConditionsAt:
    def test_eta_on_the_hour_uses_that_hour_for_everything(self) -> None:
        conditions = conditions_at(hourly(13, 14, 15), at(14))

        assert conditions is not None
        assert (conditions.wind_mph, conditions.rain_in_per_hr) == (14, 0.14)

    def test_early_in_the_hour_wind_is_nearest_but_rain_is_the_period_containing_the_eta(
        self,
    ) -> None:
        conditions = conditions_at(hourly(14, 15), at(14, 20))

        assert conditions is not None
        assert conditions.wind_mph == 14
        assert conditions.rain_in_per_hr == 0.15
        assert conditions.snow_in_per_hr == 0.015
        assert conditions.gust_mph == 115

    def test_late_in_the_hour_everything_comes_from_the_next_hour(self) -> None:
        conditions = conditions_at(hourly(14, 15), at(14, 40))

        assert conditions is not None
        assert (conditions.wind_mph, conditions.rain_in_per_hr) == (15, 0.15)

    def test_valid_at_is_the_eta(self) -> None:
        conditions = conditions_at(hourly(14, 15), at(14, 20))

        assert conditions is not None
        assert conditions.valid_at == at(14, 20)

    @pytest.mark.parametrize(
        "available, eta",
        [
            pytest.param((14,), at(14, 20), id="period-hour-missing"),
            pytest.param((15,), at(14, 20), id="wind-hour-missing"),
            pytest.param((), at(14), id="empty"),
        ],
    )
    def test_missing_hours_mean_no_forecast(
        self, available: tuple[int, ...], eta: datetime
    ) -> None:
        assert conditions_at(hourly(*available), eta) is None

    def test_naive_eta_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="timezone-aware"):
            conditions_at(hourly(14), datetime(2026, 12, 9, 14, 0))


class TestGridCell:
    def test_snaps_to_005_degree_cells(self) -> None:
        assert grid_cell(Coordinate(lat=32.7767, lon=-96.797)) == Coordinate(lat=32.8, lon=-96.8)
        assert grid_cell(Coordinate(lat=32.7249, lon=-96.774)) == Coordinate(lat=32.7, lon=-96.75)

    def test_nearby_points_share_a_cell(self) -> None:
        a = grid_cell(Coordinate(lat=39.741, lon=-104.991))
        b = grid_cell(Coordinate(lat=39.739, lon=-104.989))

        assert a == b

    def test_longitude_is_wrapped(self) -> None:
        assert grid_cell(Coordinate(lat=0, lon=180.02)) == Coordinate(lat=0, lon=-180.0)

    def test_southern_and_western_hemispheres(self) -> None:
        assert grid_cell(Coordinate(lat=-33.9249, lon=18.4241)) == Coordinate(lat=-33.9, lon=18.4)


class TestForecastHorizon:
    def test_last_hour_is_2300_utc_fifteen_days_after_today(self) -> None:
        now = datetime(2026, 12, 8, 23, 30, tzinfo=UTC)

        assert forecast_horizon(now) == datetime(2026, 12, 23, 23, 0, tzinfo=UTC)

    def test_uses_the_utc_date(self) -> None:
        now = datetime(2026, 12, 9, 1, 0, tzinfo=timezone(timedelta(hours=3)))

        assert forecast_horizon(now) == datetime(2026, 12, 23, 23, 0, tzinfo=UTC)
