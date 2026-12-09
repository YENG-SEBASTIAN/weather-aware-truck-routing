from datetime import datetime
from typing import Any

from apps.weather.open_meteo import EXPECTED_UNITS

Series = list[float | None]


def open_meteo_location(
    hours: list[datetime],
    wind: Series | None = None,
    gust: Series | None = None,
    rain: Series | None = None,
    showers: Series | None = None,
    snow: Series | None = None,
    units: dict[str, str] | None = None,
) -> dict[str, Any]:
    zeros: Series = [0.0] * len(hours)
    return {
        "latitude": 32.78,
        "longitude": -96.8,
        "generationtime_ms": 0.5,
        "utc_offset_seconds": 0,
        "timezone": "GMT",
        "hourly_units": {"time": "unixtime", **(units or EXPECTED_UNITS)},
        "hourly": {
            "time": [int(hour.timestamp()) for hour in hours],
            "wind_speed_10m": wind or zeros,
            "wind_gusts_10m": gust or zeros,
            "rain": rain or zeros,
            "showers": showers or zeros,
            "snowfall": snow or zeros,
        },
    }
