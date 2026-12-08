from dataclasses import dataclass
from datetime import datetime
from typing import Any

from apps.common.exceptions import FeatureNotImplemented


@dataclass(frozen=True)
class TripRequest:
    origin: str
    destination: str
    departure_at: datetime
    load_lb: int
    interval_miles: int


# Planned pipeline: geocode → routes → checkpoints → weather → risk → rank → persist.
def plan_trip(trip: TripRequest) -> dict[str, Any]:
    raise FeatureNotImplemented(
        "Route planning is not implemented yet. Your trip details passed validation."
    )
