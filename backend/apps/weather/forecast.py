# Interface only. Wind: nearest hour; rain/snow: the hour containing the ETA (docs D5).
from collections.abc import Sequence
from datetime import datetime

from .types import WeatherConditions


def conditions_at(hourly: Sequence[WeatherConditions], eta: datetime) -> WeatherConditions:
    raise NotImplementedError("Planned: weather milestone")
