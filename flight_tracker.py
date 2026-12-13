"""OpenSky Network client for live aircraft tracking.

OpenSky's ``/states/all`` endpoint returns::

    {"time": <epoch>, "states": [[...], ...]}

Each state is a positional array (OpenSky API matrix):
0 icao24, 1 callsign, 2 origin_country, 3 time_position, 4
last_contact, 5 longitude, 6 latitude, 7 baro_altitude (m), 8
on_ground, 9 velocity (m/s), 10 true_track, 11 vertical_rate, 12
sensors, 13 geo_altitude, 14 squawk, 15 spi, 16 position_source.
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass
from typing import Any, Protocol, cast

import requests

STATES_URL: str = "https://opensky-network.org/api/states/all"
DEFAULT_TIMEOUT: float = 30.0
DEFAULT_CACHE_TTL: float = 15.0

_TAILNUM_RE: re.Pattern[str] = re.compile(r"^N\d{1,5}[A-Z]{0,2}$")
_FLIGHTNUM_RE: re.Pattern[str] = re.compile(r"^[A-Z]{1,3}\d{1,5}[A-Z]?$")


class SessionProtocol(Protocol):
    """Structural type for the HTTP session used by the client.

    Both requests.Session and test doubles satisfying this shape can be
    injected, which keeps the client testable without monkeypatching.
    """

    def get(self, url: str, timeout: float | None = None, **kwargs: Any) -> Any: ...


class OpenSkyError(Exception):
    """Raised when the OpenSky API cannot be reached or returns bad data."""


class TailnumLookupUnavailable(Exception):
    """Raised when a tail-number (N-number) lookup is requested.

    OpenSky live states carry no registration field, so resolving an
    N-number to a transponder code requires an external source. This
    exception marks the seam where such a source plugs in (see issue
    tracker: "How should tail number (N-number) lookups resolve?").
    """


def _as_optional_str(value: Any) -> str | None:
    """Return value as an optional stripped string."""
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return None


def _as_optional_float(value: Any) -> float | None:
    """Return value as an optional float."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def _as_optional_bool(value: Any) -> bool | None:
    """Return value as an optional bool."""
    return value if isinstance(value, bool) else None


@dataclass(frozen=True)
class AircraftState:
    """One aircraft's live state vector from OpenSky."""

    icao24: str | None
    callsign: str | None
    origin_country: str | None
    time_position: float | None
    last_contact: float | None
    longitude: float | None
    latitude: float | None
    baro_altitude: float | None
    on_ground: bool | None
    velocity: float | None
    true_track: float | None
    vertical_rate: float | None

    @classmethod
    def from_array(cls, raw: list[Any]) -> AircraftState:
        """Build a state from an OpenSky positional array, tolerating gaps."""

        def cell(index: int) -> Any:
            return raw[index] if len(raw) > index else None

        return cls(
            icao24=_as_optional_str(cell(0)),
            callsign=_as_optional_str(cell(1)),
            origin_country=_as_optional_str(cell(2)),
            time_position=_as_optional_float(cell(3)),
            last_contact=_as_optional_float(cell(4)),
            longitude=_as_optional_float(cell(5)),
            latitude=_as_optional_float(cell(6)),
            baro_altitude=_as_optional_float(cell(7)),
            on_ground=_as_optional_bool(cell(8)),
            velocity=_as_optional_float(cell(9)),
            true_track=_as_optional_float(cell(10)),
            vertical_rate=_as_optional_float(cell(11)),
        )

    @property
    def callsign_upper(self) -> str:
        """Uppercased callsign, or empty string when absent."""
        return (self.callsign or "").upper()


def normalize_identifier(identifier: str) -> str:
    """Normalize user input to an uppercase, separator-free form."""
    return re.sub(r"[\s\-_]", "", identifier).upper()


def _callsign_matches(state_callsign: str, identifier: str) -> bool:
    """Match a broadcast callsign against a user-supplied identifier.

    Handles exact matches, prefix searches ("UAL12" matches "UAL1234"),
    and airline-code shorthand ("UA1234" matches "UAL1234").
    """
    if not state_callsign or not identifier:
        return False
    if state_callsign == identifier or state_callsign.startswith(identifier):
        return True
    if _FLIGHTNUM_RE.match(identifier):
        letters = "".join(ch for ch in identifier if ch.isalpha())
        digits = "".join(ch for ch in identifier if ch.isdigit())
        if digits and state_callsign.endswith(digits):
            if state_callsign.startswith(letters[:2]):
                return True
    return False


class OpenSkyClient:
    """Live aircraft states from OpenSky with a short-lived cache.

    A single request serves every lookup within the cache TTL, which
    keeps the client well inside OpenSky's anonymous rate limits.
    """

    def __init__(
        self,
        cache_ttl: float = DEFAULT_CACHE_TTL,
        timeout: float = DEFAULT_TIMEOUT,
        session: SessionProtocol | None = None,
    ) -> None:
        self._cache_ttl = cache_ttl
        self._timeout = timeout
        if session is None:
            # requests is only loosely typed; the cast documents that the
            # real session satisfies SessionProtocol structurally at runtime
            session = cast(SessionProtocol, requests.Session())
        self._session: SessionProtocol = session
        self._lock = threading.Lock()
        self._states: list[AircraftState] | None = None
        self._fetched_at: float = 0.0

    def get_states(self, force_refresh: bool = False) -> list[AircraftState]:
        """Return live aircraft states, reusing a cached response when fresh."""
        with self._lock:
            if not force_refresh and self._states is not None:
                if time.monotonic() - self._fetched_at < self._cache_ttl:
                    return self._states
            states = self._fetch_states()
            self._states = states
            self._fetched_at = time.monotonic()
            return states

    def find_by_identifier(self, identifier: str) -> list[AircraftState]:
        """Find aircraft by flight number, callsign, or tail number.

        Args:
            identifier: e.g. "UA1234", "UAL1234", "ual 1234", or "N36471".

        Returns:
            Matching aircraft states (usually zero or one).

        Raises:
            OpenSkyError: when the API cannot be reached.
            TailnumLookupUnavailable: for N-number input (seam, not built).
        """
        normalized = normalize_identifier(identifier)
        if _TAILNUM_RE.match(normalized):
            return self.resolve_tailnum(normalized)
        return [
            state
            for state in self.get_states()
            if _callsign_matches(state.callsign_upper, normalized)
        ]

    def find_by_callsign_prefix(self, prefix: str) -> list[AircraftState]:
        """Return all states whose callsign starts with prefix."""
        wanted = prefix.strip().upper()
        return [
            state
            for state in self.get_states()
            if state.callsign_upper.startswith(wanted)
        ]

    def resolve_tailnum(self, tailnum: str) -> list[AircraftState]:
        """Resolve an FAA tail number (N-number) to live states.

        OpenSky live states carry no registration field, so this requires
        an external tail-number-to-transponder-code source. This method
        is the documented seam for plugging one in; until then it raises.
        """
        raise TailnumLookupUnavailable(
            f"Tail number lookups ({tailnum}) are not configured yet; "
            "track by flight number or callsign instead"
        )

    def _fetch_states(self) -> list[AircraftState]:
        """Fetch and parse the full states payload."""
        try:
            response = self._session.get(STATES_URL, timeout=self._timeout)
            response.raise_for_status()
            payload: Any = response.json()
        except requests.RequestException as exc:
            raise OpenSkyError(f"OpenSky request failed: {exc}") from exc
        except ValueError as exc:
            raise OpenSkyError(f"OpenSky returned non-JSON: {exc}") from exc
        raw_states: Any = payload.get("states") if isinstance(payload, dict) else None
        if not isinstance(raw_states, list):
            raise OpenSkyError("OpenSky response missing 'states' array")
        return [
            AircraftState.from_array(state)
            for state in raw_states
            if isinstance(state, list)
        ]
