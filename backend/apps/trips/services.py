"""
Trip planning orchestration.

Status: the request contract and validation are implemented; the pipeline is not.
`plan_trip` will coordinate the other apps in this order:

    1. routing.MapboxClient.geocode           origin + destination
    2. routing.MapboxClient.get_route_options up to 3 routes
    3. routing.checkpoints.generate_checkpoints  per route, with ETAs
    4. weather.OpenMeteoClient + weather.forecast.conditions_at
    5. risk.assessment.assess_conditions      per checkpoint
    6. risk.ranking.summarize_route + rank_routes
    7. persist a trips.models.TripPlan and return the serialized result
"""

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


def plan_trip(trip: TripRequest) -> dict[str, Any]:
    raise FeatureNotImplemented(
        "Route planning is not implemented yet. Your trip details passed validation."
    )
