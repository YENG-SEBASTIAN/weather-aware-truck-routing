from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from apps.common.exceptions import RouteNotFound
from apps.common.units import METERS_PER_MILE
from apps.risk.assessment import CheckpointRisk, assess_conditions
from apps.risk.ranking import RouteRiskSummary, SegmentExposure, rank_routes, summarize_route
from apps.risk.rules import RiskLevel
from apps.routing.checkpoints import generate_checkpoints
from apps.routing.geometry import simplify_line
from apps.routing.mapbox import MapboxClient
from apps.routing.types import Checkpoint, GeocodedPlace, RouteOption
from apps.weather.forecast import forecast_at_etas
from apps.weather.open_meteo import OpenMeteoClient
from apps.weather.types import WeatherConditions

from .heatmap import build_heatmap
from .models import TripPlan
from .recommendation import build_warnings, explain_recommendation

GEOMETRY_TOLERANCE_DEGREES = 0.0005
COORDINATE_DECIMALS = 5
MILES_DECIMALS = 1
COVERED_MILES_DECIMALS = 2
AVERAGE_RISK_DECIMALS = 2
WIND_DECIMALS = 1
PRECIPITATION_DECIMALS = 3


@dataclass(frozen=True)
class TripRequest:
    origin: str
    destination: str
    departure_at: datetime
    load_lb: int
    interval_miles: int


@dataclass(frozen=True)
class Providers:
    mapbox: MapboxClient
    weather: OpenMeteoClient

    @classmethod
    def from_settings(cls) -> "Providers":
        return cls(mapbox=MapboxClient.from_settings(), weather=OpenMeteoClient.from_settings())


@dataclass(frozen=True)
class AssessedCheckpoint:
    checkpoint: Checkpoint
    weather: WeatherConditions | None
    risk: CheckpointRisk | None


def plan_trip(
    trip: TripRequest, providers: Providers | None = None, now: datetime | None = None
) -> TripPlan:
    providers = providers or Providers.from_settings()
    origin, destination = _geocode_both(providers.mapbox, trip.origin, trip.destination)
    try:
        routes = providers.mapbox.get_route_options(origin.coordinate, destination.coordinate)
    except RouteNotFound as exc:
        raise RouteNotFound(f"{exc.detail} Matched: {origin.label} → {destination.label}.") from exc

    checkpoints = [
        checkpoint
        for route in routes
        for checkpoint in generate_checkpoints(route, trip.interval_miles, trip.departure_at)
    ]
    forecasts = forecast_at_etas(
        providers.weather, [(cp.coordinate, cp.eta) for cp in checkpoints], now=now
    )
    assessed: dict[str, list[AssessedCheckpoint]] = {route.route_id: [] for route in routes}
    for checkpoint, weather in zip(checkpoints, forecasts, strict=True):
        assessed[checkpoint.route_id].append(_assess(checkpoint, weather, trip.load_lb))

    summaries = {route.route_id: _summarize(route, assessed[route.route_id]) for route in routes}
    ranked = rank_routes(list(summaries.values()))
    labels = {route.route_id: f"Route {chr(ord('A') + i)}" for i, route in enumerate(routes)}
    no_forecast = sum(weather is None for weather in forecasts)

    result = {
        "origin": _place_result(trip.origin, origin),
        "destination": _place_result(trip.destination, destination),
        "departure_at": _iso(trip.departure_at),
        "load_lb": trip.load_lb,
        "interval_miles": trip.interval_miles,
        "recommended_route_id": ranked[0].route_id,
        "recommendation_reason": explain_recommendation(ranked, labels),
        "warnings": build_warnings(ranked, len(routes), no_forecast),
        "routes": [
            _route_result(
                route, summaries[route.route_id], assessed[route.route_id], trip.departure_at
            )
            for route in routes
        ],
    }
    return TripPlan.objects.create(
        origin=trip.origin,
        destination=trip.destination,
        departure_at=trip.departure_at,
        load_lb=trip.load_lb,
        interval_miles=trip.interval_miles,
        result=result,
    )


def plan_response(plan: TripPlan) -> dict[str, Any]:
    return {"id": str(plan.id), **(plan.result or {})}


def plan_heatmap(
    plan: TripPlan, weather: OpenMeteoClient | None = None, now: datetime | None = None
) -> dict[str, Any]:
    # Built on first request and saved, so reopening a plan costs no forecast calls.
    if plan.heatmap is None:
        plan.heatmap = build_heatmap(
            plan.result or {},
            plan.departure_at,
            plan.load_lb,
            weather or OpenMeteoClient.from_settings(),
            now=now,
        )
        plan.save(update_fields=["heatmap", "updated_at"])
    return plan.heatmap


def _geocode_both(
    client: MapboxClient, origin: str, destination: str
) -> tuple[GeocodedPlace, GeocodedPlace]:
    with ThreadPoolExecutor(max_workers=2) as pool:
        origin_future = pool.submit(client.geocode, origin)
        destination_future = pool.submit(client.geocode, destination)
        return origin_future.result(), destination_future.result()


def _assess(
    checkpoint: Checkpoint, weather: WeatherConditions | None, load_lb: int
) -> AssessedCheckpoint:
    risk = (
        assess_conditions(
            wind_mph=weather.wind_mph,
            rain_in_per_hr=weather.rain_in_per_hr,
            snow_in_per_hr=weather.snow_in_per_hr,
            load_lb=load_lb,
        )
        if weather
        else None
    )
    return AssessedCheckpoint(checkpoint=checkpoint, weather=weather, risk=risk)


def _summarize(route: RouteOption, items: list[AssessedCheckpoint]) -> RouteRiskSummary:
    # Checkpoints without a forecast count as Low (decision D10).
    segments = [
        SegmentExposure(
            miles=item.checkpoint.covered_miles,
            level=item.risk.level if item.risk else RiskLevel.LOW,
        )
        for item in items
    ]
    return summarize_route(route.route_id, segments, route.duration_seconds)


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _place_result(query: str, place: GeocodedPlace) -> dict[str, Any]:
    return {
        "query": query,
        "label": place.label,
        "lat": round(place.coordinate.lat, COORDINATE_DECIMALS),
        "lon": round(place.coordinate.lon, COORDINATE_DECIMALS),
    }


def _weather_result(weather: WeatherConditions | None) -> dict[str, float] | None:
    if weather is None:
        return None
    return {
        "wind_mph": round(weather.wind_mph, WIND_DECIMALS),
        "gust_mph": round(weather.gust_mph, WIND_DECIMALS),
        "rain_in_per_hr": round(weather.rain_in_per_hr, PRECIPITATION_DECIMALS),
        "snow_in_per_hr": round(weather.snow_in_per_hr, PRECIPITATION_DECIMALS),
    }


def _checkpoint_result(item: AssessedCheckpoint) -> dict[str, Any]:
    checkpoint = item.checkpoint
    return {
        "index": checkpoint.index,
        "mile": round(checkpoint.mile, MILES_DECIMALS),
        "lat": round(checkpoint.coordinate.lat, COORDINATE_DECIMALS),
        "lon": round(checkpoint.coordinate.lon, COORDINATE_DECIMALS),
        "eta": _iso(checkpoint.eta),
        "covered_miles": round(checkpoint.covered_miles, COVERED_MILES_DECIMALS),
        "weather": _weather_result(item.weather),
        "risk_level": item.risk.level.slug if item.risk else None,
        "drivers": list(item.risk.drivers) if item.risk else [],
    }


def _route_result(
    route: RouteOption,
    summary: RouteRiskSummary,
    items: list[AssessedCheckpoint],
    departure_at: datetime,
) -> dict[str, Any]:
    geometry = simplify_line(route.geometry, GEOMETRY_TOLERANCE_DEGREES)
    no_forecast_miles = sum(item.checkpoint.covered_miles for item in items if item.weather is None)
    return {
        "id": route.route_id,
        "geometry": [
            [round(lon, COORDINATE_DECIMALS), round(lat, COORDINATE_DECIMALS)]
            for lon, lat in geometry
        ],
        "distance_miles": round(route.distance_meters / METERS_PER_MILE, MILES_DECIMALS),
        "duration_seconds": round(route.duration_seconds),
        "arrival_at": _iso(departure_at + timedelta(seconds=route.duration_seconds)),
        "summary": {
            "miles_by_level": {
                level.slug: round(miles, MILES_DECIMALS)
                for level, miles in summary.miles_by_level.items()
            },
            "severe_miles": round(summary.severe_miles, MILES_DECIMALS),
            "high_miles": round(summary.high_miles, MILES_DECIMALS),
            "no_travel_miles": round(summary.no_travel_miles, MILES_DECIMALS),
            "no_forecast_miles": round(no_forecast_miles, MILES_DECIMALS),
            "average_risk": round(summary.average_risk, AVERAGE_RISK_DECIMALS),
        },
        "checkpoints": [_checkpoint_result(item) for item in items],
    }
