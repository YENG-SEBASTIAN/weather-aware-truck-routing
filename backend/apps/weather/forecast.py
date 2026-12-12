import logging
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from django.core.cache import cache
from redis.exceptions import RedisError

from apps.routing.geometry import wrap_longitude
from apps.routing.types import Coordinate

from .open_meteo import OpenMeteoClient, forecast_horizon
from .types import HourlyForecast, WeatherConditions

logger = logging.getLogger(__name__)

HOUR = timedelta(hours=1)
GRID_DEGREES = 0.05
CACHE_TTL_SECONDS = 60 * 60
CACHE_KEY_PREFIX = "open-meteo:v1"
FETCH_AHEAD = timedelta(hours=96)


def floor_hour(moment: datetime) -> datetime:
    return moment.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def ceil_hour(moment: datetime) -> datetime:
    floored = floor_hour(moment)
    return floored if floored == moment else floored + HOUR


def nearest_hour(moment: datetime) -> datetime:
    floored = floor_hour(moment)
    return floored + HOUR if moment - floored >= HOUR / 2 else floored


def conditions_at(hourly: HourlyForecast, eta: datetime) -> WeatherConditions | None:
    # Wind is instantaneous: nearest hour. Rain, snow and gusts cover the preceding hour:
    # the hour ending at or after the ETA.
    if eta.tzinfo is None:
        raise ValueError("eta must be timezone-aware")
    instant = hourly.get(nearest_hour(eta))
    period = hourly.get(ceil_hour(eta))
    if instant is None or period is None:
        return None
    return WeatherConditions(
        valid_at=eta.astimezone(UTC),
        wind_mph=instant.wind_mph,
        gust_mph=period.gust_mph,
        rain_in_per_hr=period.rain_in_per_hr,
        snow_in_per_hr=period.snow_in_per_hr,
    )


def grid_cell(point: Coordinate) -> Coordinate:
    def snap(value: float) -> float:
        return round(round(value / GRID_DEGREES) * GRID_DEGREES, 4)

    return Coordinate(lat=snap(point.lat), lon=snap(wrap_longitude(point.lon)))


def forecast_at_etas(
    client: OpenMeteoClient,
    points: Sequence[tuple[Coordinate, datetime]],
    now: datetime | None = None,
) -> list[WeatherConditions | None]:
    now = now or datetime.now(UTC)
    horizon = forecast_horizon(now)
    in_range = [(grid_cell(location), eta) for location, eta in points if ceil_hour(eta) <= horizon]
    if not in_range:
        return [None] * len(points)

    start = floor_hour(min(eta for _, eta in in_range))
    end = ceil_hour(max(eta for _, eta in in_range))
    cells = list(dict.fromkeys(cell for cell, _ in in_range))
    hourly_by_cell = hourly_for_cells(client, cells, start, end, now)
    return [
        conditions_at(hourly_by_cell[grid_cell(location)], eta)
        if ceil_hour(eta) <= horizon
        else None
        for location, eta in points
    ]


def _cache_key(cell: Coordinate) -> str:
    return f"{CACHE_KEY_PREFIX}:{cell.lat:.4f}:{cell.lon:.4f}"


def _covers(hourly: HourlyForecast, start: datetime, end: datetime) -> bool:
    hour = start
    while hour <= end:
        if hour not in hourly:
            return False
        hour += HOUR
    return True


def fetch_window(start: datetime, end: datetime, now: datetime) -> tuple[datetime, datetime]:
    current_hour = floor_hour(now)
    return min(start, current_hour), max(end, current_hour + FETCH_AHEAD)


def hourly_for_cells(
    client: OpenMeteoClient,
    cells: list[Coordinate],
    start: datetime,
    end: datetime,
    now: datetime,
) -> dict[Coordinate, HourlyForecast]:
    cached = _read_cache([_cache_key(cell) for cell in cells])
    result: dict[Coordinate, HourlyForecast] = {}
    missing: list[Coordinate] = []
    for cell in cells:
        hourly = cached.get(_cache_key(cell))
        if hourly is not None and _covers(hourly, start, end):
            result[cell] = hourly
        else:
            missing.append(cell)

    if missing:
        fetched = client.get_hourly_forecasts(missing, *fetch_window(start, end, now))
        result.update(zip(missing, fetched, strict=True))
        _write_cache(
            {_cache_key(cell): hourly for cell, hourly in zip(missing, fetched, strict=True)}
        )
    return result


def _read_cache(keys: list[str]) -> dict[str, Any]:
    try:
        return cache.get_many(keys)
    except RedisError:
        logger.warning("Forecast cache unavailable; fetching from Open-Meteo")
        return {}


def _write_cache(values: dict[str, HourlyForecast]) -> None:
    try:
        cache.set_many(values, timeout=CACHE_TTL_SECONDS)
    except RedisError:
        logger.warning("Forecast cache unavailable; results not cached")
