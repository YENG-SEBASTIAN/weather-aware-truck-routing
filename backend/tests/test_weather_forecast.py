from collections.abc import Iterator, Sequence
from datetime import UTC, datetime, timedelta

import pytest
from django.core.cache import cache
from redis.exceptions import ConnectionError as RedisConnectionError

from apps.routing.types import Coordinate
from apps.weather.forecast import FETCH_AHEAD, forecast_at_etas, grid_cell
from apps.weather.types import HourlyForecast, WeatherConditions

NOW = datetime(2026, 12, 9, 13, 50, tzinfo=UTC)
HORIZON = datetime(2026, 12, 24, 23, 0, tzinfo=UTC)
DALLAS = Coordinate(lat=32.78, lon=-96.8)
NEAR_DALLAS = Coordinate(lat=32.79, lon=-96.81)
DENVER = Coordinate(lat=39.74, lon=-104.99)


def at(hour: int, minute: int = 0, day: int = 9) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC)


class FakeClient:
    def __init__(self) -> None:
        self.calls: list[tuple[list[Coordinate], datetime, datetime]] = []

    def get_hourly_forecasts(
        self, coordinates: Sequence[Coordinate], start: datetime, end: datetime
    ) -> list[HourlyForecast]:
        self.calls.append((list(coordinates), start, end))
        hours = [
            start + timedelta(hours=i) for i in range(int((end - start) / timedelta(hours=1)) + 1)
        ]
        return [
            {
                hour: WeatherConditions(hour, hour.hour, hour.hour + 5, cell.lat / 1000, 0.0)
                for hour in hours
            }
            for cell in coordinates
        ]


@pytest.fixture(autouse=True)
def empty_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def client() -> FakeClient:
    return FakeClient()


def run(client: FakeClient, *points: tuple[Coordinate, datetime]) -> list[WeatherConditions | None]:
    return forecast_at_etas(client, points, now=NOW)  # type: ignore[arg-type]


class TestFetching:
    def test_conditions_for_each_point_in_order(self, client: FakeClient) -> None:
        results = run(client, (DALLAS, at(14)), (DENVER, at(18)))

        assert [r.wind_mph for r in results if r] == [14, 18]
        assert [r.rain_in_per_hr for r in results if r] == pytest.approx([0.0328, 0.03975])

    def test_nearby_points_share_one_location(self, client: FakeClient) -> None:
        run(client, (DALLAS, at(14)), (NEAR_DALLAS, at(15)), (DENVER, at(18)))

        [(cells, _, _)] = client.calls
        assert cells == [grid_cell(DALLAS), grid_cell(DENVER)]

    def test_window_runs_from_the_current_hour_to_the_fetch_ahead_limit(
        self, client: FakeClient
    ) -> None:
        run(client, (DALLAS, at(14, 20)), (DENVER, at(18, 10)))

        [(_, start, end)] = client.calls
        assert (start, end) == (at(13), at(13) + FETCH_AHEAD)

    def test_window_stretches_to_cover_later_etas(self, client: FakeClient) -> None:
        late = at(13) + FETCH_AHEAD + timedelta(hours=30, minutes=10)

        run(client, (DALLAS, at(14)), (DENVER, late))

        [(_, start, end)] = client.calls
        assert (start, end) == (at(13), late.replace(minute=0) + timedelta(hours=1))

    def test_window_starts_at_the_earliest_eta_when_it_is_before_now(
        self, client: FakeClient
    ) -> None:
        run(client, (DALLAS, at(12, 55)))

        [(_, start, _)] = client.calls
        assert start == at(12)

    def test_no_points_makes_no_request(self, client: FakeClient) -> None:
        assert run(client) == []
        assert client.calls == []


class TestForecastRange:
    def test_points_beyond_the_horizon_have_no_forecast_and_are_not_fetched(
        self, client: FakeClient
    ) -> None:
        beyond = HORIZON + timedelta(hours=3)

        results = run(client, (DALLAS, at(14)), (DENVER, beyond))

        assert results[0] is not None and results[1] is None
        [(cells, _, end)] = client.calls
        assert cells == [grid_cell(DALLAS)]
        assert end < HORIZON

    def test_eta_in_the_final_partial_hour_has_no_forecast(self, client: FakeClient) -> None:
        results = run(client, (DALLAS, HORIZON + timedelta(minutes=10)))

        assert results == [None]

    def test_eta_on_the_last_hour_is_covered(self, client: FakeClient) -> None:
        [result] = run(client, (DALLAS, HORIZON))

        assert result is not None

    def test_all_points_beyond_the_horizon_make_no_request(self, client: FakeClient) -> None:
        beyond = HORIZON + timedelta(days=1)

        assert run(client, (DALLAS, beyond), (DENVER, beyond)) == [None, None]
        assert client.calls == []


class TestCache:
    def test_repeat_request_is_served_from_the_cache(self, client: FakeClient) -> None:
        first = run(client, (DALLAS, at(14)), (DENVER, at(18)))
        second = run(client, (DALLAS, at(14)), (DENVER, at(18)))

        assert second == first
        assert len(client.calls) == 1

    def test_only_uncached_cells_are_fetched(self, client: FakeClient) -> None:
        run(client, (DALLAS, at(14)))
        run(client, (DALLAS, at(14)), (DENVER, at(14)))

        assert [cells for cells, _, _ in client.calls] == [[grid_cell(DALLAS)], [grid_cell(DENVER)]]

    def test_later_eta_within_the_fetched_window_is_served_from_the_cache(
        self, client: FakeClient
    ) -> None:
        run(client, (DALLAS, at(14)))
        later = run(client, (DALLAS, at(20, day=11)))

        assert later[0] is not None
        assert len(client.calls) == 1

    def test_cached_cell_missing_hours_is_refetched(self, client: FakeClient) -> None:
        beyond_window = at(13) + FETCH_AHEAD + timedelta(hours=5)
        run(client, (DALLAS, at(14)))
        run(client, (DALLAS, beyond_window))

        assert len(client.calls) == 2
        assert client.calls[1][1:] == (at(13), beyond_window)

    def test_unreachable_cache_falls_back_to_fetching(
        self, client: FakeClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def unreachable(*args: object, **kwargs: object) -> None:
            raise RedisConnectionError("Connection refused")

        monkeypatch.setattr(cache, "get_many", unreachable)
        monkeypatch.setattr(cache, "set_many", unreachable)

        results = run(client, (DALLAS, at(14)))

        assert results[0] is not None
        assert len(client.calls) == 1
