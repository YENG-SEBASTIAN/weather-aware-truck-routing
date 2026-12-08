"""
Matching forecasts to checkpoint ETAs.

Status: interface only. Implemented in the weather milestone.

Rule (docs/05-decisions-log.md, D5):
* Wind is instantaneous at the hour mark: use the hour NEAREST the ETA.
* Rain/snow are totals for the preceding hour: use the hour whose period
  CONTAINS the ETA (the first hour mark at or after the ETA).
"""

from collections.abc import Sequence
from datetime import datetime

from .types import WeatherConditions


def conditions_at(hourly: Sequence[WeatherConditions], eta: datetime) -> WeatherConditions:
    raise NotImplementedError("Planned: weather milestone")
