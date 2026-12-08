# Interface only. ETA = departure + cumulative segment durations.
from datetime import datetime

from .types import Checkpoint, RouteOption


def generate_checkpoints(
    route: RouteOption, interval_miles: int, departure_at: datetime
) -> list[Checkpoint]:
    raise NotImplementedError("Planned: routing milestone")
