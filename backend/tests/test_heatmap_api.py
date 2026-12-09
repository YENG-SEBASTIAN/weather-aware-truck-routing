from datetime import UTC, datetime, timedelta

import pytest
from django.utils import timezone

from apps.common.exceptions import ExternalServiceError
from apps.routing.types import Coordinate
from apps.trips import services
from apps.trips.heatmap import HEATMAP_HOURS
from apps.trips.models import TripPlan
from apps.weather.forecast import grid_cell
from tests.test_plan_api import WindyCorridorWeather, post, providers  # noqa: F401

HOUR = timedelta(hours=1)


class CountingWeather(WindyCorridorWeather):
    def __init__(self, error: Exception | None = None) -> None:
        self.calls = 0
        self.error = error

    def get_hourly_forecasts(self, coordinates, start, end):
        self.calls += 1
        if self.error:
            raise self.error
        return super().get_hourly_forecasts(coordinates, start, end)


@pytest.fixture
def weather(monkeypatch: pytest.MonkeyPatch) -> CountingWeather:
    fake = CountingWeather()
    monkeypatch.setattr(services.OpenMeteoClient, "from_settings", classmethod(lambda cls: fake))
    return fake


def tomorrow_at_six() -> datetime:
    day = (timezone.now() + timedelta(days=1)).astimezone(UTC)
    return day.replace(hour=6, minute=0, second=0, microsecond=0)


def heatmap_url(plan_id: str) -> str:
    return f"/api/v1/trips/plans/{plan_id}/heatmap/"


def plan_and_heatmap(api_client, **overrides):
    plan = post(api_client, **overrides).json()
    response = api_client.get(heatmap_url(plan["id"]))
    assert response.status_code == 200
    return plan, response.json()


def scores_where(heatmap, predicate) -> set[int | None]:
    return {
        frame[index]
        for frame in heatmap["frames"]
        for index, (lon, lat) in enumerate(heatmap["points"])
        if predicate(grid_cell(Coordinate(lat=lat, lon=lon)))
    }


@pytest.mark.django_db
@pytest.mark.usefixtures("providers")
class TestHeatmap:
    def test_response_shape(self, api_client, weather) -> None:
        departure = tomorrow_at_six()
        _, heatmap = plan_and_heatmap(api_client, departure_at=departure.isoformat())

        assert set(heatmap) == {"start", "hours", "cell_degrees", "points", "frames"}
        assert heatmap["start"] == departure.isoformat().replace("+00:00", "Z")
        assert heatmap["hours"] == HEATMAP_HOURS
        assert len(heatmap["frames"]) == HEATMAP_HOURS + 1
        assert heatmap["points"]
        assert all(len(frame) == len(heatmap["points"]) for frame in heatmap["frames"])
        assert heatmap["cell_degrees"] > 0

    def test_corridor_covers_every_route(self, api_client, weather) -> None:
        _, heatmap = plan_and_heatmap(api_client)
        lats = [lat for _, lat in heatmap["points"]]

        assert min(lats) < -0.3 < 0.3 < max(lats)

    def test_scores_follow_the_risk_rules(self, api_client, weather) -> None:
        _, heatmap = plan_and_heatmap(api_client, load_lb=20_000)

        assert scores_where(heatmap, lambda cell: cell.lat <= -0.1) == {4}
        assert scores_where(heatmap, lambda cell: cell.lat >= 0.1) == {2}
        assert scores_where(heatmap, lambda cell: cell.lat == 0 and 0.75 <= cell.lon <= 1.25) == {2}

    def test_load_weight_raises_wind_risk(self, api_client, weather) -> None:
        _, heatmap = plan_and_heatmap(api_client, load_lb=45_000)

        assert scores_where(heatmap, lambda cell: cell.lat == 0 and 0.75 <= cell.lon <= 1.25) == {3}

    def test_built_once_then_served_from_the_plan(
        self,
        api_client,
        weather,
    ) -> None:
        plan, first = plan_and_heatmap(api_client)
        calls_after_first = weather.calls

        second = api_client.get(heatmap_url(plan["id"])).json()

        assert second == first
        assert weather.calls == calls_after_first == 1
        assert TripPlan.objects.get(pk=plan["id"]).heatmap == first

    def test_hours_past_the_forecast_range_are_null(self, api_client) -> None:
        departure = tomorrow_at_six()
        plan_id = post(api_client, departure_at=departure.isoformat()).json()["id"]
        plan = TripPlan.objects.get(pk=plan_id)

        # Horizon: 23:00 on the departure day.
        heatmap = services.plan_heatmap(
            plan, weather=CountingWeather(), now=departure - timedelta(days=15)
        )

        last_in_range = 23 - departure.hour
        assert all(score is not None for score in heatmap["frames"][last_in_range])
        assert all(score is None for score in heatmap["frames"][last_in_range + 1])
        assert all(score is None for score in heatmap["frames"][-1])

    def test_weather_failure_is_502_and_retried_later(
        self,
        api_client,
        monkeypatch,
    ) -> None:
        failing = CountingWeather(error=ExternalServiceError("down"))
        monkeypatch.setattr(
            services.OpenMeteoClient, "from_settings", classmethod(lambda cls: failing)
        )
        plan_id = post(api_client).json()["id"]

        assert api_client.get(heatmap_url(plan_id)).status_code == 502
        assert TripPlan.objects.get(pk=plan_id).heatmap is None

        failing.error = None
        assert api_client.get(heatmap_url(plan_id)).status_code == 200

    def test_unknown_plan_is_404(self, api_client) -> None:
        response = api_client.get(heatmap_url("00000000-0000-0000-0000-000000000000"))

        assert response.status_code == 404
