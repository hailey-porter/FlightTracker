"""Track one or more flights by flight number, callsign, or tail number.

Usage:
    python scripts/track_flight.py UA1234
    python scripts/track_flight.py UA5678 N36471

All identifiers share a single OpenSky fetch per polling window (the
client caches states for a few seconds), so tracking many flights at
once stays well inside the anonymous rate limits.
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from flight_tracker import (  # noqa: E402
    AircraftState,
    OpenSkyClient,
    OpenSkyError,
    TailnumLookupUnavailable,
)

_M_PER_FT = 1.0 / 3.28084
_MPS_TO_KT = 1.94384


def _describe(state: AircraftState) -> str:
    """Format one aircraft state for terminal display."""
    callsign = state.callsign or "(no callsign)"
    if state.latitude is None or state.longitude is None:
        return f"{callsign}: no position data"
    parts = [f"{state.latitude:.4f}, {state.longitude:.4f}"]
    if state.baro_altitude is not None:
        parts.append(f"{state.baro_altitude * _M_PER_FT:,.0f} ft")
    if state.velocity is not None:
        parts.append(f"{state.velocity * _MPS_TO_KT:.0f} kt")
    return f"{callsign}: " + ", ".join(parts)


def main(argv: list[str]) -> int:
    """Track each identifier given on the command line."""
    if not argv:
        print("Usage: python scripts/track_flight.py IDENTIFIER [IDENTIFIER ...]")
        return 1
    client = OpenSkyClient()
    failures = 0
    for identifier in argv:
        try:
            matches = client.find_by_identifier(identifier)
        except TailnumLookupUnavailable as exc:
            print(f"{identifier}: {exc}")
            failures += 1
            continue
        except OpenSkyError as exc:
            print(f"{identifier}: error - {exc}")
            failures += 1
            continue
        if not matches:
            print(f"{identifier}: no live aircraft found")
            continue
        for state in matches:
            print(_describe(state))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
