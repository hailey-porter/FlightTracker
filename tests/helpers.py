"""Test helpers: OpenSky payload builders and a fake requests session."""

from __future__ import annotations

from typing import Any

import requests

from flight_tracker import OpenSkyClient


def build_state(
    icao24: str | None = "a1b2c3",
    callsign: str | None = "UAL1234",
    origin_country: str | None = "United States",
    longitude: float | None = -74.0,
    latitude: float | None = 40.0,
    baro_altitude: float | None = 10000.0,
    on_ground: bool | None = False,
    velocity: float | None = 200.0,
    true_track: float | None = 90.0,
    vertical_rate: float | None = 0.0,
) -> list[Any]:
    """Build one OpenSky positional-array state with the given values."""
    return [
        icao24,
        callsign,
        origin_country,
        0.0,
        0.0,
        longitude,
        latitude,
        baro_altitude,
        on_ground,
        velocity,
        true_track,
        vertical_rate,
        None,
        None,
        None,
        0,
        0,
    ]


def states_payload(states: list[list[Any]]) -> dict[str, Any]:
    """Wrap positional states in the OpenSky /states/all envelope."""
    return {"time": 0, "states": states}


class FakeResponse:
    """Minimal stand-in for requests.Response."""

    def __init__(self, payload: Any, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def json(self) -> Any:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    """Stand-in for requests.Session that records every call."""

    def __init__(
        self,
        payload: Any | None = None,
        status_code: int = 200,
        error: Exception | None = None,
    ) -> None:
        self._payload = payload if payload is not None else states_payload([])
        self._status_code = status_code
        self._error = error
        self.call_count = 0
        self.last_url: str | None = None

    def get(
        self, url: str, timeout: float | None = None, **kwargs: Any
    ) -> FakeResponse:
        self.call_count += 1
        self.last_url = url
        if self._error is not None:
            raise self._error
        return FakeResponse(self._payload, self._status_code)


def make_client(
    payload: Any | None = None,
    status_code: int = 200,
    error: Exception | None = None,
    cache_ttl: float = 60.0,
) -> tuple[OpenSkyClient, FakeSession]:
    """Build an OpenSkyClient backed by a fresh FakeSession."""
    session = FakeSession(payload=payload, status_code=status_code, error=error)
    client = OpenSkyClient(cache_ttl=cache_ttl, session=session)
    return client, session
