from unittest.mock import patch

import pytest
from django.db import DatabaseError
from django.urls import reverse

HEALTH_URL = "/api/v1/health/"


def test_health_url_is_versioned() -> None:
    assert reverse("health") == HEALTH_URL


@pytest.mark.django_db
def test_health_reports_ok_when_database_reachable(api_client) -> None:
    response = api_client.get(HEALTH_URL)

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


@pytest.mark.django_db
def test_health_returns_503_when_database_unreachable(api_client) -> None:
    with patch("apps.common.views.connection.cursor", side_effect=DatabaseError("down")):
        response = api_client.get(HEALTH_URL)

    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "unavailable"}
