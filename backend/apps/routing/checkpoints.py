"""
Checkpoint generation along a route.

Status: interface only. Implemented in the routing milestone.

Rules (docs/02-risk-and-recommendation-rules.md §4):
* Checkpoints at mile 0, every `interval_miles`, and at the destination.
* ETA = departure + cumulative per-segment duration up to that point
  (never distance / average speed).
* Each checkpoint covers the half-segments on either side of it, so the
  covered miles of all checkpoints sum to the route length.
"""

from datetime import datetime

from .types import Checkpoint, RouteOption


def generate_checkpoints(
    route: RouteOption, interval_miles: int, departure_at: datetime
) -> list[Checkpoint]:
    raise NotImplementedError("Planned: routing milestone")
