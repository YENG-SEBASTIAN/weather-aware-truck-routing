import logging
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

import requests
from django.conf import settings

from apps.common.exceptions import ExternalServiceError
from apps.routing.types import Coordinate

from .types import HourlyForecast, WeatherConditions

logger = logging.getLogger(__name__)

FORECAST_PATH = "/forecast"
# `rain` is large-scale only; thunderstorm downpours are reported as `showers`.
HOURLY_VARIABLES = ("wind_speed_10m", "wind_gusts_10m", "rain", "showers", "snowfall")
EXPECTED_UNITS = {
    "wind_speed_10m": "mp/h",
    "wind_gusts_10m": "mp/h",
    "rain": "inch",
    "showers": "inch",
    "snowfall": "inch",
}
UNIT_PARAMS = {
    "wind_speed_unit": "mph",
    "precipitation_unit": "inch",
    "timezone": "UTC",
    "timeformat": "unixtime",
}
MAX_COORDINATES_PER_REQUEST = 200
# Short enough to finish well inside the 60 s gunicorn timeout. Only the per-minute limit is
# retried: the hourly and daily ones will not clear in seconds.
RATE_LIMIT_RETRY_DELAYS_SECONDS = (3.0, 6.0)
FORECAST_DAYS = 16
HOUR_FORMAT = "%Y-%m-%dT%H:%M"


def forecast_horizon(now: datetime) -> datetime:
    midnight = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight + timedelta(days=FORECAST_DAYS) - timedelta(hours=1)


class OpenMeteoClient:
    def __init__(
        self,
        base_url: str,
        timeout_seconds: float,
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._session = session or requests.Session()
        self._sleep = sleep

    @classmethod
    def from_settings(cls) -> "OpenMeteoClient":
        return cls(
            base_url=settings.OPEN_METEO_BASE_URL,
            timeout_seconds=settings.EXTERNAL_API_TIMEOUT_SECONDS,
        )

    def get_hourly_forecasts(
        self, coordinates: Sequence[Coordinate], start: datetime, end: datetime
    ) -> list[HourlyForecast]:
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("start and end must be timezone-aware")
        forecasts: list[HourlyForecast] = []
        for offset in range(0, len(coordinates), MAX_COORDINATES_PER_REQUEST):
            batch = coordinates[offset : offset + MAX_COORDINATES_PER_REQUEST]
            forecasts += self._fetch(batch, start.astimezone(UTC), end.astimezone(UTC))
        return forecasts

    def _fetch(
        self, batch: Sequence[Coordinate], start: datetime, end: datetime
    ) -> list[HourlyForecast]:
        params = {
            "latitude": ",".join(f"{point.lat:.4f}" for point in batch),
            "longitude": ",".join(f"{point.lon:.4f}" for point in batch),
            "hourly": ",".join(HOURLY_VARIABLES),
            "start_hour": start.strftime(HOUR_FORMAT),
            "end_hour": end.strftime(HOUR_FORMAT),
            **UNIT_PARAMS,
        }
        for delay in (*RATE_LIMIT_RETRY_DELAYS_SECONDS, None):
            response = self._get(params)
            if response.status_code != 429:
                break
            reason = _reason(response)
            logger.warning("Open-Meteo rate limit (%s locations): %s", len(batch), reason)
            if not _is_minutely(reason):
                raise ExternalServiceError(
                    "Weather service usage limit reached for now. Try again later."
                )
            if delay is None:
                raise ExternalServiceError(
                    "Weather service rate limit reached. Try again in a minute."
                )
            self._sleep(delay)

        try:
            body = response.json()
        except ValueError:
            raise ExternalServiceError(
                "The weather service returned an unreadable response."
            ) from None
        if response.status_code != 200:
            reason = body.get("reason") if isinstance(body, dict) else None
            logger.warning("Open-Meteo returned %s: %s", response.status_code, reason)
            raise ExternalServiceError("The weather service returned an error.")

        locations = body if isinstance(body, list) else [body]
        if len(locations) != len(batch):
            raise ExternalServiceError(
                "The weather service returned the wrong number of locations."
            )
        try:
            return [_parse_location(location) for location in locations]
        except (KeyError, TypeError, ValueError) as exc:
            raise ExternalServiceError(
                "The weather service returned an unexpected response."
            ) from exc

    def _get(self, params: dict[str, str]) -> requests.Response:
        try:
            return self._session.get(
                self._base_url + FORECAST_PATH, params=params, timeout=self._timeout_seconds
            )
        except requests.Timeout:
            raise ExternalServiceError("The weather service did not respond in time.") from None
        except requests.RequestException:
            raise ExternalServiceError("Could not reach the weather service.") from None


def _reason(response: requests.Response) -> str | None:
    try:
        body = response.json()
    except ValueError:
        return None
    reason = body.get("reason") if isinstance(body, dict) else None
    return reason if isinstance(reason, str) else None


def _is_minutely(reason: str | None) -> bool:
    # With no reason given, assume the per-minute limit: the only one a retry can clear.
    if reason is None:
        return True
    lowered = reason.lower()
    return "hourly" not in lowered and "daily" not in lowered


def _parse_location(location: dict[str, Any]) -> HourlyForecast:
    units = location["hourly_units"]
    wrong = {
        name: units.get(name) for name, unit in EXPECTED_UNITS.items() if units.get(name) != unit
    }
    if wrong:
        raise ExternalServiceError(f"The weather service returned unexpected units: {wrong}.")

    hourly = location["hourly"]
    series = [hourly["time"], *(hourly[name] for name in HOURLY_VARIABLES)]
    if len({len(values) for values in series}) != 1:
        raise ValueError("Hourly series have different lengths")

    forecast: HourlyForecast = {}
    for timestamp, wind, gust, rain, showers, snow in zip(*series, strict=True):
        if None in (wind, gust, rain, showers, snow):
            continue
        valid_at = datetime.fromtimestamp(timestamp, UTC)
        forecast[valid_at] = WeatherConditions(
            valid_at=valid_at,
            wind_mph=float(wind),
            gust_mph=float(gust),
            rain_in_per_hr=float(rain) + float(showers),
            snow_in_per_hr=float(snow),
        )
    return forecast
