from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from django.utils import timezone

from apps.common.exceptions import ExternalServiceError, LocationNotFound, RouteNotFound
from apps.routing.types import Coordinate, GeocodedPlace, RouteOption
from apps.trips import services
from apps.trips.models import TripPlan
from apps.weather.types import HourlyForecast, WeatherConditions
from tests.routing_helpers import polyline, route_option

PLAN_URL = "/api/v1/trips/plans/"
HOUR = timedelta(hours=1)

DIRECT = polyline((0, 0), (2, 0))
NORTH = polyline((0, 0), (1, 0.3), (2, 0))
SOUTH = polyline((0, 0), (1, -0.3), (2, 0))


class FakeMapbox:
    def __init__(
        self,
        routes: list[RouteOption],
        error: Exception | None = None,
        route_error: Exception | None = None,
    ) -> None:
        self._routes = routes
        self._error = error
        self._route_error = route_error

    def geocode(self, query: str) -> GeocodedPlace:
        if self._error:
            raise self._error
        point = Coordinate(lat=0, lon=0) if "origin" in query.lower() else Coordinate(lat=0, lon=2)
        return GeocodedPlace(label=f"{query.title()}, Testland", coordinate=point)

    def get_route_options(self, origin: Coordinate, destination: Coordinate) -> list[RouteOption]:
        if self._route_error:
            raise self._route_error
        return self._routes


class WindyCorridorWeather:
    """Direct route: 38 mph mid-route. North: heavy rain off-axis. South: 60 mph gale."""

    def get_hourly_forecasts(
        self, coordinates: Sequence[Coordinate], start: datetime, end: datetime
    ) -> list[HourlyForecast]:
        hours = [start + HOUR * i for i in range(int((end - start) / HOUR) + 1)]
        return [{hour: self._conditions(cell, hour) for hour in hours} for cell in coordinates]

    @staticmethod
    def _conditions(cell: Coordinate, hour: datetime) -> WeatherConditions:
        wind, rain = 10.0, 0.0
        if cell.lat == 0 and 0.75 <= cell.lon <= 1.25:
            wind = 38.0
        if cell.lat >= 0.1:
            rain = 0.3
        if cell.lat <= -0.1:
            wind = 60.0
        return WeatherConditions(hour, wind, wind + 8, rain, 0.0)


def three_routes() -> list[RouteOption]:
    return [
        replace(route_option(DIRECT), route_id="r1"),
        replace(route_option(NORTH, seconds_per_mile=65), route_id="r2"),
        replace(route_option(SOUTH, seconds_per_mile=62), route_id="r3"),
    ]


@pytest.fixture
def providers(monkeypatch: pytest.MonkeyPatch):
    def install(mapbox: FakeMapbox | None = None):
        fake = services.Providers(
            mapbox=mapbox or FakeMapbox(three_routes()),  # type: ignore[arg-type]
            weather=WindyCorridorWeather(),  # type: ignore[arg-type]
        )
        monkeypatch.setattr(services.Providers, "from_settings", classmethod(lambda cls: fake))

    install()
    return install


def payload(**overrides):
    body = {
        "origin": "origin town",
        "destination": "destination city",
        "departure_at": (timezone.now() + 2 * HOUR).isoformat(),
        "load_lb": 20_000,
        "interval_miles": 10,
    }
    body.update(overrides)
    return body


def post(api_client, **overrides):
    return api_client.post(PLAN_URL, payload(**overrides), format="json")


@pytest.mark.django_db
class TestCreatePlan:
    def test_response_matches_the_frontend_contract(self, api_client, providers) -> None:
        response = post(api_client)

        assert response.status_code == 201
        body = response.json()
        assert set(body) == {
            "id",
            "origin",
            "destination",
            "departure_at",
            "load_lb",
            "interval_miles",
            "recommended_route_id",
            "recommendation_reason",
            "warnings",
            "routes",
        }
        route = body["routes"][0]
        assert set(route) == {
            "id",
            "geometry",
            "distance_miles",
            "duration_seconds",
            "arrival_at",
            "summary",
            "checkpoints",
        }
        assert set(route["summary"]) == {
            "miles_by_level",
            "severe_miles",
            "high_miles",
            "no_travel_miles",
            "no_forecast_miles",
            "average_risk",
        }
        assert set(route["summary"]["miles_by_level"]) == {
            "low",
            "moderate",
            "high",
            "severe",
            "no_travel",
        }
        assert set(route["checkpoints"][0]) == {
            "index",
            "mile",
            "lat",
            "lon",
            "eta",
            "covered_miles",
            "weather",
            "risk_level",
            "drivers",
        }
        assert set(route["checkpoints"][0]["weather"]) == {
            "wind_mph",
            "gust_mph",
            "rain_in_per_hr",
            "snow_in_per_hr",
        }

    def test_matched_places_are_returned(self, api_client, providers) -> None:
        body = post(api_client).json()

        assert body["origin"] == {
            "query": "origin town",
            "label": "Origin Town, Testland",
            "lat": 0,
            "lon": 0,
        }
        assert body["destination"]["label"] == "Destination City, Testland"

    def test_light_load_recommends_the_fast_route(self, api_client, providers) -> None:
        body = post(api_client, load_lb=20_000).json()

        assert body["recommended_route_id"] == "r1"
        direct, north, south = body["routes"]
        assert direct["summary"]["severe_miles"] == 0
        assert direct["summary"]["high_miles"] < north["summary"]["high_miles"]
        assert south["summary"]["no_travel_miles"] > 0
        assert "Route A is recommended: it has" in body["recommendation_reason"]

    def test_heavy_load_turns_the_windy_stretch_severe_and_changes_the_pick(
        self, api_client, providers
    ) -> None:
        body = post(api_client, load_lb=45_000).json()

        assert body["recommended_route_id"] == "r2"
        direct = body["routes"][0]
        assert direct["summary"]["severe_miles"] > 0
        windy = [cp for cp in direct["checkpoints"] if cp["risk_level"] == "severe"]
        assert windy and all(cp["drivers"] == ["wind"] for cp in windy)
        assert "Severe weather" in body["recommendation_reason"]

    def test_checkpoints_and_etas(self, api_client, providers) -> None:
        departure = timezone.now() + 2 * HOUR
        body = post(api_client, departure_at=departure.isoformat()).json()

        direct = body["routes"][0]
        checkpoints = direct["checkpoints"]
        assert [cp["mile"] for cp in checkpoints[:3]] == [0, 10, 20]
        assert checkpoints[-1]["mile"] == direct["distance_miles"]
        assert sum(cp["covered_miles"] for cp in checkpoints) == pytest.approx(
            direct["distance_miles"], abs=0.1
        )
        first_eta = datetime.fromisoformat(checkpoints[0]["eta"])
        assert abs(first_eta - departure) < timedelta(seconds=1)
        last_eta = datetime.fromisoformat(checkpoints[-1]["eta"])
        assert abs(last_eta - datetime.fromisoformat(direct["arrival_at"])) <= timedelta(seconds=1)

    def test_geometry_is_simplified(self, api_client, providers) -> None:
        body = post(api_client).json()

        direct, north, _ = body["routes"]
        assert direct["geometry"] == [[0, 0], [2, 0]]
        assert len(north["geometry"]) == 3

    def test_plan_is_saved(self, api_client, providers) -> None:
        body = post(api_client, load_lb=33_000).json()

        plan = TripPlan.objects.get(pk=body["id"])
        assert plan.load_lb == 33_000
        assert plan.interval_miles == 10
        assert plan.result["recommended_route_id"] == body["recommended_route_id"]

    def test_fewer_than_three_routes_warns(self, api_client, providers) -> None:
        providers(FakeMapbox(three_routes()[:1]))

        body = post(api_client).json()

        assert "Only 1 route found between these locations." in body["warnings"]
        assert body["recommendation_reason"] == "Route A is the only route found."


@pytest.mark.django_db
class TestForecastRange:
    def test_checkpoints_past_the_forecast_range_have_no_forecast(
        self, api_client, providers, monkeypatch
    ) -> None:
        from apps.weather import forecast

        # A horizon 30 minutes after departure: only the first checkpoints are covered.
        monkeypatch.setattr(
            forecast,
            "forecast_horizon",
            lambda now: (
                (timezone.now() + 2 * HOUR).replace(minute=0, second=0, microsecond=0) + HOUR
            ),
        )

        body = post(api_client).json()

        direct = body["routes"][0]
        missing = [cp for cp in direct["checkpoints"] if cp["weather"] is None]
        assert missing
        assert all(cp["risk_level"] is None and cp["drivers"] == [] for cp in missing)
        assert direct["summary"]["no_forecast_miles"] > 0
        assert any("beyond the 16-day forecast range" in w for w in body["warnings"])


@pytest.mark.django_db
class TestErrors:
    def test_unknown_location_is_400(self, api_client, providers) -> None:
        providers(FakeMapbox([], error=LocationNotFound('No location found for "Atlantis".')))

        response = post(api_client, origin="Atlantis")

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "location_not_found"
        assert TripPlan.objects.count() == 0

    def test_no_route_error_names_the_matched_places(self, api_client, providers) -> None:
        providers(FakeMapbox([], route_error=RouteNotFound()))

        response = post(api_client)

        assert response.status_code == 400
        error = response.json()["error"]
        assert error["code"] == "route_not_found"
        assert error["message"] == (
            "No drivable route was found between these locations. "
            "Matched: Origin Town, Testland → Destination City, Testland."
        )

    def test_provider_failure_is_502(self, api_client, providers) -> None:
        providers(FakeMapbox([], error=ExternalServiceError("Mapbox did not respond in time.")))

        response = post(api_client)

        assert response.status_code == 502
        assert response.json()["error"]["code"] == "external_service_error"

    def test_missing_mapbox_token_is_503(self, api_client, settings) -> None:
        settings.MAPBOX_ACCESS_TOKEN = ""

        response = post(api_client)

        assert response.status_code == 503
        assert response.json()["error"]["code"] == "service_not_configured"


@pytest.mark.django_db
class TestGetPlan:
    def test_saved_plan_is_returned_unchanged(self, api_client, providers) -> None:
        created = post(api_client).json()

        response = api_client.get(f"{PLAN_URL}{created['id']}/")

        assert response.status_code == 200
        assert response.json() == created

    def test_unknown_plan_is_404(self, api_client) -> None:
        response = api_client.get(f"{PLAN_URL}00000000-0000-0000-0000-000000000000/")

        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"

    def test_invalid_id_is_404(self, api_client) -> None:
        assert api_client.get(f"{PLAN_URL}not-a-uuid/").status_code == 404
