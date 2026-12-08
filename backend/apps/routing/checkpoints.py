# Checkpoints at mile 0, every N miles and at the destination.
# ETA = departure + cumulative per-segment durations, so slow stretches delay later checkpoints.
from datetime import UTC, datetime, timedelta

from .geometry import RouteProfile
from .types import Checkpoint, RouteOption

# A regular checkpoint this close to the destination is dropped; the destination replaces it.
MIN_FINAL_GAP_MILES = 0.1


def checkpoint_miles(total_miles: float, interval_miles: float) -> list[float]:
    if interval_miles <= 0:
        raise ValueError("interval_miles must be positive")
    miles = [0.0]
    step = 1
    while step * interval_miles < total_miles - MIN_FINAL_GAP_MILES:
        miles.append(float(step * interval_miles))
        step += 1
    if total_miles > 0:
        miles.append(total_miles)
    return miles


def covered_miles(miles: list[float]) -> list[float]:
    # Each checkpoint covers half the gap to each neighbour, so the total equals the route length.
    last = len(miles) - 1
    return [
        ((mile - miles[i - 1]) / 2 if i > 0 else 0.0)
        + ((miles[i + 1] - mile) / 2 if i < last else 0.0)
        for i, mile in enumerate(miles)
    ]


def generate_checkpoints(
    route: RouteOption, interval_miles: int, departure_at: datetime
) -> list[Checkpoint]:
    if departure_at.tzinfo is None:
        raise ValueError("departure_at must be timezone-aware")
    departure_utc = departure_at.astimezone(UTC)

    profile = RouteProfile(route)
    miles = checkpoint_miles(profile.total_miles, interval_miles)
    coverage = covered_miles(miles)

    checkpoints = []
    for index, (mile, covered) in enumerate(zip(miles, coverage, strict=True)):
        position = profile.locate(mile)
        checkpoints.append(
            Checkpoint(
                route_id=route.route_id,
                index=index,
                mile=mile,
                coordinate=position.coordinate,
                eta=departure_utc + timedelta(seconds=position.elapsed_seconds),
                covered_miles=covered,
            )
        )
    return checkpoints
