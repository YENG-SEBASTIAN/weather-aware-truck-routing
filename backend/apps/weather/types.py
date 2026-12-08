from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class WeatherConditions:
    valid_at: datetime  # UTC
    wind_mph: float  # sustained, scored
    gust_mph: float  # not scored (docs D4)
    rain_in_per_hr: float
    snow_in_per_hr: float
