"""Shared pytest fixtures for the FlightTracker test suite."""

from __future__ import annotations

import pytest
from helpers import FakeSession

from flight_tracker import OpenSkyClient


@pytest.fixture
def session() -> FakeSession:
    """A fresh fake OpenSky session per test."""
    return FakeSession()


@pytest.fixture
def client(session: FakeSession) -> OpenSkyClient:
    """An OpenSkyClient wired to the fake session."""
    return OpenSkyClient(cache_ttl=60.0, session=session)
