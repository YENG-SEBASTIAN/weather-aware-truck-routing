from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import pytest
import requests

from apps.common.exceptions import ExternalServiceError
from apps.routing.types import Coordinate
from apps.weather.open_meteo import (
    MAX_COORDINATES_PER_REQUEST,
    RATE_LIMIT_RETRY_DELAYS_SECONDS,
    OpenMeteoClient,
)
from tests.weather_helpers import open_meteo_location

START = datetime(2026, 12, 9, 14, tzinfo=UTC)
HOURS = [START + timedelta(hours=i) for i in range(3)]
DALLAS = Coordinate(lat=32.78, lon=-96.8)


@dataclass
class FakeResponse:
    status_code: int = 200
    body: Any = None

    def json(self) -> Any:
        if self.body is None:
            raise ValueError("not JSON")
        return self.body


class FakeSession:
    def __init__(self, *responses: FakeResponse | Exception) -> None:
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, params: dict[str, Any], timeout: float) -> FakeResponse:
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def make_client(
    *responses: FakeResponse | Exception, sleeps: list[float] | None = None
) -> tuple[OpenMeteoClient, FakeSession]:
    session = FakeSession(*responses)
    client = OpenMeteoClient(
        "https://weather.test/v1/",
        4.0,
        session=session,  # type: ignore[arg-type]
        sleep=(sleeps if sleeps is not None else []).append,
    )
    return client, session


def fetch(client: OpenMeteoClient, coordinates: list[Coordinate] | None = None) -> list:
    return client.get_hourly_forecasts(coordinates or [DALLAS], START, HOURS[-1])


class TestRequest:
    def test_parameters(self) -> None:
        client, session = make_client(FakeResponse(200, open_meteo_location(HOURS)))

        fetch(client, [Coordinate(lat=32.78, lon=-96.8)])

        [call] = session.calls
        assert call["url"] == "https://weather.test/v1/forecast"
        assert call["timeout"] == 4.0
        assert call["params"] == {
            "latitude": "32.7800",
            "longitude": "-96.8000",
            "hourly": "wind_speed_10m,wind_gusts_10m,rain,showers,snowfall",
            "start_hour": "2026-12-09T14:00",
            "end_hour": "2026-12-09T16:00",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
            "timeformat": "unixtime",
        }

    def test_window_is_sent_in_utc(self) -> None:
        client, session = make_client(FakeResponse(200, open_meteo_location(HOURS)))
        plus_two = timezone(timedelta(hours=2))

        client.get_hourly_forecasts([DALLAS], START.astimezone(plus_two), HOURS[-1])

        assert session.calls[0]["params"]["start_hour"] == "2026-12-09T14:00"

    def test_naive_window_is_rejected(self) -> None:
        client, _ = make_client()

        with pytest.raises(ValueError):
            client.get_hourly_forecasts([DALLAS], datetime(2026, 12, 9, 14), HOURS[-1])

    def test_large_requests_are_split_into_batches(self) -> None:
        count = 2 * MAX_COORDINATES_PER_REQUEST + 50
        coordinates = [Coordinate(lat=i * 0.01, lon=0) for i in range(count)]
        batches = [MAX_COORDINATES_PER_REQUEST, MAX_COORDINATES_PER_REQUEST, 50]
        client, session = make_client(
            *(FakeResponse(200, [open_meteo_location(HOURS)] * size) for size in batches)
        )

        forecasts = fetch(client, coordinates)

        assert len(forecasts) == count
        assert [len(call["params"]["latitude"].split(",")) for call in session.calls] == batches
        assert session.calls[2]["params"]["latitude"].split(",")[0] == f"{400 * 0.01:.4f}"


class TestParsing:
    def test_single_location_object(self) -> None:
        body = open_meteo_location(HOURS, wind=[10, 20, 30], gust=[15, 25, 35])
        client, _ = make_client(FakeResponse(200, body))

        [forecast] = fetch(client)

        assert list(forecast) == HOURS
        assert [c.wind_mph for c in forecast.values()] == [10, 20, 30]
        assert [c.gust_mph for c in forecast.values()] == [15, 25, 35]
        assert all(c.valid_at.tzinfo == UTC for c in forecast.values())

    def test_list_of_locations_keeps_request_order(self) -> None:
        body = [open_meteo_location(HOURS, wind=[w, w, w]) for w in (1, 2)]
        client, _ = make_client(FakeResponse(200, body))

        forecasts = fetch(client, [DALLAS, Coordinate(lat=39.74, lon=-104.99)])

        assert [f[START].wind_mph for f in forecasts] == [1, 2]

    def test_rain_includes_convective_showers(self) -> None:
        body = open_meteo_location(HOURS, rain=[0.05, 0, 0.2], showers=[0.3, 0.6, 0])
        client, _ = make_client(FakeResponse(200, body))

        [forecast] = fetch(client)

        assert [c.rain_in_per_hr for c in forecast.values()] == pytest.approx([0.35, 0.6, 0.2])

    def test_snowfall_is_passed_through_in_inches(self) -> None:
        body = open_meteo_location(HOURS, snow=[0.4, 1.2, 3.5])
        client, _ = make_client(FakeResponse(200, body))

        [forecast] = fetch(client)

        assert [c.snow_in_per_hr for c in forecast.values()] == [0.4, 1.2, 3.5]

    def test_hours_with_missing_values_are_left_out(self) -> None:
        body = open_meteo_location(HOURS, wind=[10, None, 30])
        client, _ = make_client(FakeResponse(200, body))

        [forecast] = fetch(client)

        assert list(forecast) == [HOURS[0], HOURS[2]]

    @pytest.mark.parametrize(
        "units",
        [
            pytest.param({"wind_speed_10m": "km/h"}, id="metric-wind"),
            pytest.param({"rain": "mm"}, id="metric-rain"),
            pytest.param({"snowfall": "cm"}, id="metric-snow"),
            pytest.param({"wind_gusts_10m": "m/s"}, id="metric-gusts"),
        ],
    )
    def test_unexpected_units_are_rejected(self, units: dict[str, str]) -> None:
        expected = open_meteo_location(HOURS)["hourly_units"]
        body = open_meteo_location(HOURS, units={**expected, **units})
        client, _ = make_client(FakeResponse(200, body))

        with pytest.raises(ExternalServiceError, match="unexpected units"):
            fetch(client)

    def test_wrong_number_of_locations_is_rejected(self) -> None:
        client, _ = make_client(FakeResponse(200, [open_meteo_location(HOURS)]))

        with pytest.raises(ExternalServiceError, match="wrong number"):
            fetch(client, [DALLAS, DALLAS])

    def test_series_of_different_lengths_are_rejected(self) -> None:
        body = open_meteo_location(HOURS)
        body["hourly"]["rain"] = [0.0]
        client, _ = make_client(FakeResponse(200, body))

        with pytest.raises(ExternalServiceError):
            fetch(client)


class TestFailures:
    @pytest.mark.parametrize(
        "response, message",
        [
            (
                FakeResponse(
                    400, {"error": True, "reason": "Parameter 'end_hour' is out of range"}
                ),
                "returned an error",
            ),
            (FakeResponse(502, None), "unreadable"),
            (requests.Timeout(), "did not respond in time"),
            (requests.ConnectionError(), "Could not reach"),
        ],
    )
    def test_failures_are_502(self, response: FakeResponse | Exception, message: str) -> None:
        client, _ = make_client(response)

        with pytest.raises(ExternalServiceError, match=message) as exc_info:
            fetch(client)
        assert exc_info.value.status_code == 502


def rate_limited(reason: str | None) -> FakeResponse:
    return FakeResponse(429, {"error": True, "reason": reason} if reason else None)


MINUTELY = "Minutely API request limit exceeded. Please try again in one minute."


class TestRateLimit:
    def test_minutely_limit_is_retried_after_a_pause(self) -> None:
        sleeps: list[float] = []
        client, session = make_client(
            rate_limited(MINUTELY), FakeResponse(200, open_meteo_location(HOURS)), sleeps=sleeps
        )

        [forecast] = fetch(client)

        assert len(forecast) == 3
        assert len(session.calls) == 2
        assert sleeps == [RATE_LIMIT_RETRY_DELAYS_SECONDS[0]]

    def test_gives_up_after_the_last_retry(self) -> None:
        attempts = len(RATE_LIMIT_RETRY_DELAYS_SECONDS) + 1
        sleeps: list[float] = []
        client, session = make_client(*[rate_limited(MINUTELY)] * attempts, sleeps=sleeps)

        with pytest.raises(ExternalServiceError, match="Try again in a minute") as exc_info:
            fetch(client)
        assert exc_info.value.status_code == 502
        assert len(session.calls) == attempts
        assert sleeps == list(RATE_LIMIT_RETRY_DELAYS_SECONDS)

    def test_missing_reason_is_treated_as_minutely(self) -> None:
        client, session = make_client(
            rate_limited(None), FakeResponse(200, open_meteo_location(HOURS))
        )

        fetch(client)

        assert len(session.calls) == 2

    @pytest.mark.parametrize(
        "reason",
        [
            "Hourly API request limit exceeded. Please try again in the next hour.",
            "Daily API request limit exceeded. Please try again tomorrow.",
        ],
    )
    def test_hourly_and_daily_limits_fail_without_retrying(self, reason: str) -> None:
        sleeps: list[float] = []
        client, session = make_client(rate_limited(reason), sleeps=sleeps)

        with pytest.raises(ExternalServiceError, match="Try again later"):
            fetch(client)
        assert len(session.calls) == 1
        assert sleeps == []

    def test_reason_is_logged(self, caplog: pytest.LogCaptureFixture) -> None:
        client, _ = make_client(rate_limited("Daily API request limit exceeded."))

        with pytest.raises(ExternalServiceError):
            fetch(client)

        assert "Daily API request limit exceeded." in caplog.text
