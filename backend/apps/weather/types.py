from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class WeatherConditions:
    """Normalised forecast for one location and hour, in the units the risk rules use."""

    valid_at: datetime  # timezone-aware, UTC
    wind_mph: float  # sustained wind at 10 m (scored)
    gust_mph: float  # shown for context, not scored (docs/05 D4)
    rain_in_per_hr: float
    snow_in_per_hr: float
