"""API tests for the Flask application (app)."""

from __future__ import annotations

from typing import Any

import pytest
import requests
from flask.testing import FlaskClient
from helpers import FakeSession, build_state, states_payload

import app as app_module
from flight_tracker import OpenSkyClient

UNITED_STATES: list[list[Any]] = [
    build_state(callsign="UAL1234", latitude=40.0, longitude=-74.0),
    build_state(callsign="UAL5678", latitude=41.0, longitude=-73.0),
]


@pytest.fixture
def api_client(monkeypatch: pytest.MonkeyPatch) -> FlaskClient:
    """Flask test client backed by a fake OpenSky session."""
    fake = FakeSession(payload=states_payload(UNITED_STATES))
    monkeypatch.setattr(app_module, "client", OpenSkyClient(session=fake))
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


@pytest.fixture
def failing_api_client(monkeypatch: pytest.MonkeyPatch) -> FlaskClient:
    """Flask test client whose OpenSky session always fails."""
    fake = FakeSession(error=requests.ConnectionError("network down"))
    monkeypatch.setattr(app_module, "client", OpenSkyClient(session=fake))
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_home_page_renders(api_client: FlaskClient) -> None:
    """GET / returns the landing page."""
    response = api_client.get("/")
    assert response.status_code == 200
    assert b"Flight Tracker" in response.data


def test_track_redirect_to_dashboard(api_client: FlaskClient) -> None:
    """GET /track/UA1234 redirects onto the dashboard with the track param."""
    response = api_client.get("/track/UA1234")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/?track=UA1234")


def test_flights_api_returns_matching_airline(api_client: FlaskClient) -> None:
    """GET /api/flights?airline=United lists the United callsigns."""
    response = api_client.get("/api/flights?airline=United")
    assert response.status_code == 200
    callsigns = [item["callsign"] for item in response.get_json()]
    assert callsigns == ["UAL1234", "UAL5678"]


def test_flights_api_unknown_prefix_returns_empty(api_client: FlaskClient) -> None:
    """An airline with no live aircraft returns an empty list."""
    response = api_client.get("/api/flights?airline=ZZZ")
    assert response.status_code == 200
    assert response.get_json() == []


def test_flights_api_upstream_failure_returns_502(
    failing_api_client: FlaskClient,
) -> None:
    """OpenSky connection errors surface as a 502 JSON error."""
    response = failing_api_client.get("/api/flights")
    assert response.status_code == 502
    assert response.get_json() == {"error": "flight data unavailable"}


def test_flight_api_found(api_client: FlaskClient) -> None:
    """GET /api/flight/UA1234 resolves via shorthand matching."""
    response = api_client.get("/api/flight/UA1234")
    assert response.status_code == 200
    body = response.get_json()
    assert body["identifier"] == "UA1234"
    assert [item["callsign"] for item in body["matches"]] == ["UAL1234"]


def test_flight_api_not_found(api_client: FlaskClient) -> None:
    """An identifier with no live match returns 404."""
    response = api_client.get("/api/flight/ZZ9999")
    assert response.status_code == 404
    assert "error" in response.get_json()


def test_flight_api_tailnum_returns_400(api_client: FlaskClient) -> None:
    """Tail-number input returns a helpful 400 (lookup seam not built)."""
    response = api_client.get("/api/flight/N12345")
    assert response.status_code == 400
    assert "flight number or callsign" in response.get_json()["error"]


def test_flight_api_upstream_failure_returns_502(
    failing_api_client: FlaskClient,
) -> None:
    """OpenSky connection errors surface as a 502 JSON error."""
    response = failing_api_client.get("/api/flight/UA1234")
    assert response.status_code == 502
