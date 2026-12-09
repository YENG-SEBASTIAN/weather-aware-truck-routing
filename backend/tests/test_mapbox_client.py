from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import pytest
import requests

from apps.common.exceptions import (
    ExternalServiceError,
    LocationNotFound,
    RouteNotFound,
    ServiceNotConfigured,
)
from apps.routing.mapbox import MapboxClient
from apps.routing.types import Coordinate
from tests.routing_helpers import (
    directions_body,
    geocoding_body,
    mapbox_route,
    polyline,
)

TOKEN = "pk.test-secret-token"
ORIGIN = Coordinate(lat=0, lon=0)
DESTINATION = Coordinate(lat=0, lon=2)

DIRECT = polyline((0, 0), (2, 0))
NORTH = polyline((0, 0), (1, 0.3), (2, 0))
SOUTH = polyline((0, 0), (1, -0.3), (2, 0))
FAR_NORTH = polyline((0, 0), (1, 0.15), (2, 0))
FAR_SOUTH = polyline((0, 0), (1, -0.15), (2, 0))
HUGE_DETOUR = polyline((0, 0), (1, 1.5), (2, 0))
OUT_AND_BACK = polyline((0, 0), (1, 0), (1, 0.25), (1, 0), (2, 0))


@dataclass
class FakeResponse:
    status_code: int = 200
    body: Any = None

    def json(self) -> Any:
        if self.body is None:
            raise ValueError("not JSON")
        return self.body


@dataclass
class Call:
    path: str
    params: dict[str, Any]
    timeout: float

    @property
    def waypoints(self) -> list[tuple[float, float]]:
        coords = self.path.rsplit("/", 1)[1].split(";")
        return [tuple(float(v) for v in c.split(",")) for c in coords]  # type: ignore[misc]


Handler = Callable[[Call], FakeResponse | Exception]


class FakeSession:
    def __init__(self, handler: Handler) -> None:
        self._handler = handler
        self.calls: list[Call] = []

    def get(self, url: str, params: dict[str, Any], timeout: float) -> FakeResponse:
        call = Call(path=urlsplit(url).path, params=params, timeout=timeout)
        self.calls.append(call)
        result = self._handler(call)
        if isinstance(result, Exception):
            raise result
        return result


def make_client(handler: Handler) -> tuple[MapboxClient, FakeSession]:
    session = FakeSession(handler)
    client = MapboxClient(TOKEN, "https://mapbox.test/", 7.5, session=session)  # type: ignore[arg-type]
    return client, session


def directions(
    primary: list[FakeResponse | Exception] | FakeResponse,
    via: list[FakeResponse | Exception] | None = None,
) -> Handler:
    via_queue = list(via or [])

    def handler(call: Call) -> FakeResponse | Exception:
        if len(call.waypoints) == 2:
            return primary if isinstance(primary, FakeResponse) else primary.pop(0)
        return via_queue.pop(0)

    return handler


def ok(*routes: dict[str, Any]) -> FakeResponse:
    return FakeResponse(200, directions_body(*routes))


class TestFromSettings:
    def test_missing_token_is_a_configuration_error(self, settings) -> None:
        settings.MAPBOX_ACCESS_TOKEN = ""

        with pytest.raises(ServiceNotConfigured):
            MapboxClient.from_settings()


class TestGeocode:
    def test_returns_the_matched_place_and_coordinate(self) -> None:
        body = geocoding_body(11.5755, 48.1374, "München, Bavaria, Germany", "München")
        client, session = make_client(lambda call: FakeResponse(200, body))

        place = client.geocode("  München ")

        assert place.label == "München, Bavaria, Germany"
        assert place.coordinate == Coordinate(lat=48.1374, lon=11.5755)
        [call] = session.calls
        assert call.path == "/search/geocode/v6/forward"
        assert call.timeout == 7.5

    def test_search_is_worldwide_in_the_query_language(self) -> None:
        body = geocoding_body(-96.7998, 32.7813, "Dallas, Texas, United States", "Dallas")
        client, session = make_client(lambda call: FakeResponse(200, body))

        client.geocode("Dallas, TX")

        assert session.calls[0].params == {"q": "Dallas, TX", "limit": 1, "access_token": TOKEN}

    def test_label_falls_back_to_the_name(self) -> None:
        body = geocoding_body(-98.44, 35.16, None, "Nowhere")
        client, _ = make_client(lambda call: FakeResponse(200, body))

        assert client.geocode("nowhere").label == "Nowhere"

    def test_no_match_is_a_400_with_the_query(self) -> None:
        client, _ = make_client(lambda call: FakeResponse(200, {"features": []}))

        with pytest.raises(LocationNotFound) as exc_info:
            client.geocode("Atlantis")

        assert exc_info.value.status_code == 400
        assert exc_info.value.get_codes() == "location_not_found"
        assert "Atlantis" in str(exc_info.value.detail)

    def test_blank_query_makes_no_request(self) -> None:
        client, session = make_client(lambda call: FakeResponse(200, {"features": []}))

        with pytest.raises(LocationNotFound):
            client.geocode("   ")
        assert session.calls == []

    def test_malformed_feature_is_an_external_error(self) -> None:
        client, _ = make_client(lambda call: FakeResponse(200, {"features": [{"geometry": {}}]}))

        with pytest.raises(ExternalServiceError):
            client.geocode("Dallas")


class TestHttpFailures:
    @pytest.mark.parametrize("status", [401, 403])
    def test_rejected_token_is_a_configuration_error(self, status: int) -> None:
        client, _ = make_client(lambda call: FakeResponse(status, {"message": "Not Authorized"}))

        with pytest.raises(ServiceNotConfigured):
            client.geocode("Dallas")

    @pytest.mark.parametrize(
        "response",
        [
            FakeResponse(429, {"message": "Too Many Requests"}),
            FakeResponse(500, {"message": "error"}),
            FakeResponse(200, None),
            FakeResponse(422, {"message": "Query too long"}),
        ],
    )
    def test_provider_errors_are_502(self, response: FakeResponse) -> None:
        client, _ = make_client(lambda call: response)

        with pytest.raises(ExternalServiceError) as exc_info:
            client.geocode("Dallas")
        assert exc_info.value.status_code == 502

    @pytest.mark.parametrize(
        "error, message",
        [
            (requests.Timeout, "did not respond in time"),
            (requests.ConnectionError, "Could not reach Mapbox"),
        ],
    )
    def test_network_errors_never_leak_the_token(self, error: type, message: str) -> None:
        leaky = error(f"GET https://api.mapbox.com/x?access_token={TOKEN} failed")
        client, _ = make_client(lambda call: leaky)

        with pytest.raises(ExternalServiceError) as exc_info:
            client.get_route_options(ORIGIN, DESTINATION)

        assert message in str(exc_info.value.detail)
        assert TOKEN not in str(exc_info.value.detail)
        assert exc_info.value.__cause__ is None
        assert exc_info.value.__suppress_context__


class TestDirections:
    def test_three_routes_from_mapbox_need_no_fallback(self) -> None:
        client, session = make_client(
            directions(ok(mapbox_route(DIRECT), mapbox_route(NORTH), mapbox_route(SOUTH)))
        )

        routes = client.get_route_options(ORIGIN, DESTINATION)

        assert [r.route_id for r in routes] == ["r1", "r2", "r3"]
        [call] = session.calls
        assert call.path == "/directions/v5/mapbox/driving/0,0;2,0"
        assert call.params == {
            "geometries": "geojson",
            "overview": "full",
            "annotations": "distance,duration",
            "steps": "false",
            "alternatives": "true",
            "access_token": TOKEN,
        }

    def test_route_is_normalised(self) -> None:
        raw = mapbox_route(DIRECT, seconds_per_mile=75)
        client, _ = make_client(directions(ok(raw, mapbox_route(NORTH), mapbox_route(SOUTH))))

        route = client.get_route_options(ORIGIN, DESTINATION)[0]

        assert route.geometry == DIRECT
        assert route.distance_meters == raw["distance"]
        assert route.duration_seconds == raw["duration"]
        assert len(route.segment_distances_meters) == len(DIRECT) - 1
        assert route.segment_durations_seconds == raw["legs"][0]["annotation"]["duration"]

    def test_annotations_of_every_leg_are_joined(self) -> None:
        raw = mapbox_route(NORTH, split_at=len(NORTH) // 2)
        client, _ = make_client(directions(ok(raw, mapbox_route(DIRECT), mapbox_route(SOUTH))))

        route = client.get_route_options(ORIGIN, DESTINATION)[0]

        assert len(raw["legs"]) == 2
        assert len(route.segment_distances_meters) == len(NORTH) - 1
        assert sum(route.segment_distances_meters) == pytest.approx(raw["distance"])

    @pytest.mark.parametrize(
        "response",
        [
            FakeResponse(200, {"code": "NoRoute", "message": "No route found", "routes": []}),
            FakeResponse(200, {"code": "NoSegment", "message": "No road near point"}),
            FakeResponse(422, {"code": "InvalidInput", "message": "Coordinate is invalid"}),
            FakeResponse(200, {"code": "Ok", "routes": []}),
        ],
    )
    def test_no_drivable_route_is_a_400(self, response: FakeResponse) -> None:
        client, _ = make_client(directions(response))

        with pytest.raises(RouteNotFound) as exc_info:
            client.get_route_options(ORIGIN, DESTINATION)
        assert exc_info.value.status_code == 400

    def test_trip_over_the_provider_distance_limit_says_so(self) -> None:
        body = {"code": "InvalidInput", "message": "Route exceeds maximum distance limitation"}
        client, _ = make_client(directions(FakeResponse(422, body)))

        with pytest.raises(RouteNotFound) as exc_info:
            client.get_route_options(ORIGIN, DESTINATION)
        assert "longer than the routing provider supports" in str(exc_info.value.detail)

    def test_unknown_error_code_is_502(self) -> None:
        client, _ = make_client(directions(FakeResponse(404, {"code": "ProfileNotFound"})))

        with pytest.raises(ExternalServiceError):
            client.get_route_options(ORIGIN, DESTINATION)

    def test_annotations_that_do_not_match_the_geometry_are_502(self) -> None:
        raw = mapbox_route(DIRECT)
        raw["legs"][0]["annotation"]["duration"].pop()
        client, _ = make_client(directions(ok(raw)))

        with pytest.raises(ExternalServiceError):
            client.get_route_options(ORIGIN, DESTINATION)


NO_ROUTE = FakeResponse(200, {"code": "NoRoute", "message": "No route found", "routes": []})
NEAR_COPY = polyline((0, 0), (1.6, 0), (1.8, 0.1), (2, 0))
# The primary runs along the equator, so a via point sits at (2 × fraction, ±2 × ratio).
VIA_GRID = [
    (2 * fraction, side * 2 * ratio)
    for fraction in (1 / 3, 1 / 2, 2 / 3)
    for ratio in (0.1, 0.2, 0.35)
    for side in (1, -1)
]


def via_points(
    primary: FakeResponse, by_via: dict[tuple[float, float], FakeResponse | Exception]
) -> Handler:
    def handler(call: Call) -> FakeResponse | Exception:
        if len(call.waypoints) == 2:
            return primary
        lon, lat = call.waypoints[1]
        for (x, y), result in by_via.items():
            if abs(lon - x) < 1e-3 and abs(lat - y) < 1e-3:
                return result
        return NO_ROUTE

    return handler


class TestViaPointFallback:
    def test_tries_a_grid_of_via_points_on_both_sides(self) -> None:
        client, session = make_client(via_points(ok(mapbox_route(DIRECT)), {}))

        routes = client.get_route_options(ORIGIN, DESTINATION)

        assert [r.route_id for r in routes] == ["r1"]
        vias = sorted(
            (round(lon, 3), round(lat, 3))
            for lon, lat in (c.waypoints[1] for c in session.calls[1:])
        )
        assert vias == sorted((round(lon, 3), round(lat, 3)) for lon, lat in VIA_GRID)
        assert all(call.params["alternatives"] == "false" for call in session.calls[1:])

    def test_fills_up_to_three_routes(self) -> None:
        client, _ = make_client(
            via_points(
                ok(mapbox_route(DIRECT)),
                {(1.0, 0.4): ok(mapbox_route(NORTH)), (1.0, -0.4): ok(mapbox_route(SOUTH, 66))},
            )
        )

        routes = client.get_route_options(ORIGIN, DESTINATION)

        assert [r.route_id for r in routes] == ["r1", "r2", "r3"]
        assert [r.geometry for r in routes] == [DIRECT, NORTH, SOUTH]

    def test_a_separate_corridor_beats_a_faster_near_copy(self) -> None:
        client, _ = make_client(
            via_points(
                ok(mapbox_route(DIRECT)),
                {
                    (4 / 3, 0.2): ok(mapbox_route(NEAR_COPY, seconds_per_mile=50)),
                    (1.0, 0.4): ok(mapbox_route(NORTH)),
                    (1.0, -0.4): ok(mapbox_route(SOUTH, 66)),
                },
            )
        )

        routes = client.get_route_options(ORIGIN, DESTINATION)

        assert [r.geometry for r in routes] == [DIRECT, NORTH, SOUTH]

    def test_a_near_copy_is_used_when_nothing_else_is_found(self) -> None:
        client, _ = make_client(
            via_points(
                ok(mapbox_route(DIRECT)),
                {(4 / 3, 0.2): ok(mapbox_route(NEAR_COPY)), (1.0, 0.4): ok(mapbox_route(NORTH))},
            )
        )

        routes = client.get_route_options(ORIGIN, DESTINATION)

        assert [r.geometry for r in routes] == [DIRECT, NORTH, NEAR_COPY]

    def test_only_the_missing_routes_are_added(self) -> None:
        client, _ = make_client(
            via_points(
                ok(mapbox_route(DIRECT), mapbox_route(SOUTH)),
                {(1.0, 0.4): ok(mapbox_route(NORTH)), (1.0, 0.7): ok(mapbox_route(FAR_NORTH))},
            )
        )

        routes = client.get_route_options(ORIGIN, DESTINATION)

        assert [r.geometry for r in routes] == [DIRECT, SOUTH, NORTH]

    @pytest.mark.parametrize(
        "rejected",
        [
            pytest.param(mapbox_route(HUGE_DETOUR), id="too-long"),
            pytest.param(mapbox_route(polyline((0, 0), (2, 0.01)), 60), id="same-road"),
            pytest.param(mapbox_route(NORTH, seconds_per_mile=120), id="too-slow"),
            pytest.param(mapbox_route(OUT_AND_BACK), id="out-and-back"),
        ],
    )
    def test_unsuitable_candidates_are_dropped(self, rejected: dict[str, Any]) -> None:
        client, session = make_client(
            via_points(ok(mapbox_route(DIRECT)), {via: ok(rejected) for via in VIA_GRID})
        )

        routes = client.get_route_options(ORIGIN, DESTINATION)

        assert [r.route_id for r in routes] == ["r1"]
        assert len(session.calls) == 1 + len(VIA_GRID)

    def test_candidate_matching_another_alternative_is_dropped(self) -> None:
        client, _ = make_client(
            via_points(
                ok(mapbox_route(DIRECT), mapbox_route(NORTH)),
                {(1.0, 0.4): ok(mapbox_route(NORTH)), (1.0, -0.4): ok(mapbox_route(SOUTH))},
            )
        )

        routes = client.get_route_options(ORIGIN, DESTINATION)

        assert [r.geometry for r in routes] == [DIRECT, NORTH, SOUTH]

    def test_failed_via_requests_are_skipped(self) -> None:
        client, _ = make_client(
            via_points(
                ok(mapbox_route(DIRECT)),
                {
                    (1.0, 0.4): FakeResponse(200, {"code": "NoSegment"}),
                    (1.0, -0.4): FakeResponse(503, {"message": "unavailable"}),
                    (1.0, 0.7): ok(mapbox_route(FAR_NORTH)),
                    (1.0, -0.7): requests.Timeout(),
                },
            )
        )

        routes = client.get_route_options(ORIGIN, DESTINATION)

        assert [r.geometry for r in routes] == [DIRECT, FAR_NORTH]

    def test_rejected_token_during_fallback_is_not_swallowed(self) -> None:
        client, _ = make_client(
            via_points(ok(mapbox_route(DIRECT)), {(1.0, 0.4): FakeResponse(401, {"message": "no"})})
        )

        with pytest.raises(ServiceNotConfigured):
            client.get_route_options(ORIGIN, DESTINATION)
