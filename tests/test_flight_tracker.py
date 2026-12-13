"""Unit tests for the OpenSky client (flight_tracker)."""

from __future__ import annotations

import time
from typing import Any

import pytest
import requests
from helpers import build_state, make_client, states_payload

from flight_tracker import (
    OpenSkyError,
    TailnumLookupUnavailable,
    normalize_identifier,
)


def test_get_states_parses_positional_arrays() -> None:
    """States are parsed from positional arrays into typed fields."""
    client, _ = make_client(
        states_payload(
            [
                build_state(callsign="UAL1234", latitude=40.0, longitude=-74.0),
                build_state(callsign="UAL5678", latitude=41.0, longitude=-73.0),
            ]
        )
    )
    states = client.get_states()
    assert len(states) == 2
    assert states[0].callsign == "UAL1234"
    assert states[0].latitude == 40.0
    assert states[0].baro_altitude == 10000.0
    assert states[1].callsign == "UAL5678"


def test_get_states_tolerates_null_and_ragged_entries() -> None:
    """Null callsigns and short arrays parse without raising."""
    client, _ = make_client(
        states_payload([build_state(callsign=None), ["a1", "UAL1"]])
    )
    states = client.get_states()
    assert len(states) == 2
    assert states[0].callsign is None
    assert states[0].callsign_upper == ""
    assert states[1].callsign == "UAL1"
    assert states[1].latitude is None


def test_cache_serves_repeated_lookups_with_one_request() -> None:
    """Repeated fetches within the TTL hit the network once."""
    client, session = make_client(states_payload([build_state()]))
    client.get_states()
    client.get_states()
    client.get_states()
    assert session.call_count == 1


def test_force_refresh_bypasses_cache() -> None:
    """force_refresh triggers a new request even inside the TTL."""
    client, session = make_client(states_payload([build_state()]))
    client.get_states()
    client.get_states(force_refresh=True)
    assert session.call_count == 2


def test_cache_expiry_triggers_refetch(monkeypatch: pytest.MonkeyPatch) -> None:
    """Once the TTL elapses, the next call refetches."""
    clock: dict[str, float] = {"now": 0.0}
    monkeypatch.setattr(time, "monotonic", lambda: clock["now"])
    client, session = make_client(states_payload([build_state()]), cache_ttl=10.0)
    client.get_states()
    clock["now"] = 5.0
    client.get_states()
    assert session.call_count == 1
    clock["now"] = 11.0
    client.get_states()
    assert session.call_count == 2


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ua1234", "UA1234"),
        ("UAL 1234", "UAL1234"),
        ("ual-1234", "UAL1234"),
        ("UAL_1234", "UAL1234"),
        ("  ua1234  ", "UA1234"),
    ],
)
def test_normalize_identifier(raw: str, expected: str) -> None:
    """User input is uppercased and stripped of separators."""
    assert normalize_identifier(raw) == expected


@pytest.mark.parametrize(
    ("identifier", "expected_callsign"),
    [
        ("UAL1234", "UAL1234"),
        ("ual 1234", "UAL1234"),
        ("UA1234", "UAL1234"),
        ("UAL12", "UAL1234"),
    ],
)
def test_find_by_identifier_matches_broadcast_callsigns(
    identifier: str, expected_callsign: str
) -> None:
    """Exact, shorthand, and prefix identifiers all resolve."""
    client, _ = make_client(
        states_payload(
            [
                build_state(callsign="UAL1234"),
                build_state(callsign="UAL5678"),
                build_state(callsign=None),
            ]
        )
    )
    matches = client.find_by_identifier(identifier)
    assert [state.callsign for state in matches] == [expected_callsign]


def test_find_by_identifier_unknown_returns_empty() -> None:
    """An identifier that matches nothing returns an empty list."""
    client, _ = make_client(states_payload([build_state(callsign="UAL1234")]))
    assert client.find_by_identifier("ZZ9999") == []


def test_find_by_callsign_prefix_filters_locally() -> None:
    """Prefix filtering uses the cached states, one request total."""
    client, session = make_client(
        states_payload(
            [
                build_state(callsign="UAL1234"),
                build_state(callsign="AAL4321"),
                build_state(callsign="UAL5678"),
            ]
        )
    )
    matches = client.find_by_callsign_prefix("UAL")
    assert [state.callsign for state in matches] == ["UAL1234", "UAL5678"]
    assert session.call_count == 1


def test_tailnum_lookup_raises_seam_exception() -> None:
    """N-number input raises the documented seam exception."""
    client, _ = make_client(states_payload([]))
    with pytest.raises(TailnumLookupUnavailable, match="flight number or callsign"):
        client.find_by_identifier("N12345")


@pytest.mark.parametrize(
    ("status_code", "error"),
    [
        (429, None),
        (503, None),
        (200, requests.ConnectionError("network down")),
    ],
)
def test_api_failures_raise_opensky_error(status_code: int, error: Any) -> None:
    """HTTP errors and connection failures surface as OpenSkyError."""
    client, _ = make_client(states_payload([]), status_code=status_code, error=error)
    with pytest.raises(OpenSkyError):
        client.get_states()


def test_payload_missing_states_raises() -> None:
    """A payload without a states array raises OpenSkyError."""
    client, _ = make_client({"time": 0})
    with pytest.raises(OpenSkyError, match="states"):
        client.get_states()
