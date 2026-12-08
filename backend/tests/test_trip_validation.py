from datetime import timedelta

import pytest
from django.utils import timezone

from apps.trips.constants import DEFAULT_CHECKPOINT_INTERVAL_MILES, MAX_LOAD_LB
from apps.trips.serializers import TripPlanRequestSerializer

PLAN_URL = "/api/v1/trips/plans/"


def valid_payload(**overrides):
    payload = {
        "origin": "Dallas, TX",
        "destination": "Denver, CO",
        "departure_at": (timezone.now() + timedelta(hours=2)).isoformat(),
        "load_lb": 42_000,
        "interval_miles": 25,
    }
    payload.update(overrides)
    return payload


def errors_for(payload) -> dict:
    serializer = TripPlanRequestSerializer(data=payload)
    assert not serializer.is_valid()
    return serializer.errors


class TestTripPlanRequestSerializer:
    def test_valid_payload_builds_trip_request(self) -> None:
        serializer = TripPlanRequestSerializer(data=valid_payload(origin="  Dallas, TX  "))
        assert serializer.is_valid(), serializer.errors

        trip = serializer.to_trip_request()
        assert trip.origin == "Dallas, TX"  # whitespace trimmed
        assert trip.load_lb == 42_000
        assert trip.interval_miles == 25
        assert trip.departure_at.tzinfo is not None

    @pytest.mark.parametrize("interval", [10, 25, 50])
    def test_accepts_supported_intervals(self, interval) -> None:
        serializer = TripPlanRequestSerializer(data=valid_payload(interval_miles=interval))
        assert serializer.is_valid(), serializer.errors

    @pytest.mark.parametrize("interval", [0, 5, 15, 30, 100])
    def test_rejects_unsupported_intervals(self, interval) -> None:
        assert "interval_miles" in errors_for(valid_payload(interval_miles=interval))

    def test_interval_defaults_when_omitted(self) -> None:
        payload = valid_payload()
        del payload["interval_miles"]
        serializer = TripPlanRequestSerializer(data=payload)
        assert serializer.is_valid(), serializer.errors
        assert serializer.validated_data["interval_miles"] == DEFAULT_CHECKPOINT_INTERVAL_MILES

    @pytest.mark.parametrize("load", [0, 1, MAX_LOAD_LB])
    def test_accepts_load_within_bounds(self, load) -> None:
        assert TripPlanRequestSerializer(data=valid_payload(load_lb=load)).is_valid()

    @pytest.mark.parametrize("load", [-1, MAX_LOAD_LB + 1, "heavy"])
    def test_rejects_load_out_of_bounds(self, load) -> None:
        assert "load_lb" in errors_for(valid_payload(load_lb=load))

    @pytest.mark.parametrize("field", ["origin", "destination", "departure_at", "load_lb"])
    def test_required_fields(self, field) -> None:
        payload = valid_payload()
        del payload[field]
        assert field in errors_for(payload)

    def test_rejects_blank_origin(self) -> None:
        assert "origin" in errors_for(valid_payload(origin="   "))

    def test_rejects_same_origin_and_destination_case_insensitive(self) -> None:
        errors = errors_for(valid_payload(origin="Denver, CO", destination="denver, co"))
        assert "destination" in errors

    def test_rejects_departure_in_the_past(self) -> None:
        past = (timezone.now() - timedelta(hours=2)).isoformat()
        assert "departure_at" in errors_for(valid_payload(departure_at=past))

    def test_rejects_departure_beyond_forecast_horizon(self) -> None:
        far = (timezone.now() + timedelta(days=17)).isoformat()
        assert "departure_at" in errors_for(valid_payload(departure_at=far))


class TestTripPlanEndpoint:
    def test_invalid_request_returns_400_with_standard_error_shape(self, api_client) -> None:
        response = api_client.post(PLAN_URL, valid_payload(load_lb=-5), format="json")

        assert response.status_code == 400
        error = response.json()["error"]
        assert error["code"] == "validation_error"
        assert "load_lb" in error["details"]

    def test_valid_request_reaches_pipeline_which_is_not_implemented_yet(self, api_client) -> None:
        response = api_client.post(PLAN_URL, valid_payload(), format="json")

        assert response.status_code == 501
        assert response.json()["error"]["code"] == "not_implemented"
