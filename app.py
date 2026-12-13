"""Main Flask application serving the FlightTracker dashboard and JSON API."""

from __future__ import annotations

from typing import Any

from flask import (
    Flask,
    Response,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_cors import CORS
from werkzeug import Response as WerkzeugResponse

import config
from flight_tracker import (
    AircraftState,
    OpenSkyClient,
    OpenSkyError,
    TailnumLookupUnavailable,
)

app: Flask = Flask(__name__)
app.secret_key = config.SECRET_KEY
CORS(app)

client: OpenSkyClient = OpenSkyClient()

# Common airline names -> ICAO callsign prefixes seen in OpenSky states
AIRLINE_CALLSIGN_PREFIXES: dict[str, str] = {
    "united": "UAL",
    "american": "AAL",
    "delta": "DAL",
    "southwest": "WN",
    "jetblue": "JBU",
    "alaska": "ASA",
}


def _state_to_dict(state: AircraftState) -> dict[str, Any]:
    """Convert an AircraftState to a JSON-friendly dict."""
    return {
        "callsign": state.callsign,
        "icao24": state.icao24,
        "origin_country": state.origin_country,
        "lat": state.latitude,
        "lon": state.longitude,
        "altitude_m": state.baro_altitude,
        "velocity_ms": state.velocity,
        "true_track": state.true_track,
        "on_ground": state.on_ground,
        "last_contact": state.last_contact,
    }


def get_flights_by_airline(airline: str) -> list[dict[str, Any]]:
    """Return live aircraft summaries for an airline.

    Args:
        airline: Airline name (e.g. "United") or raw callsign prefix.

    Returns:
        JSON-friendly flight summaries; empty when nothing matches.

    Raises:
        OpenSkyError: when the API cannot be reached.
    """
    key = airline.strip().lower()
    prefix = AIRLINE_CALLSIGN_PREFIXES.get(key) or airline.strip().upper()
    return [_state_to_dict(state) for state in client.find_by_callsign_prefix(prefix)]


@app.get("/")
def home() -> str:
    """Render the landing page."""
    return render_template("index.html")


@app.get("/track/<identifier>")
def track_redirect(identifier: str) -> WerkzeugResponse:
    """Redirect a deep link onto the dashboard with the track parameter."""
    return redirect(url_for("home", track=identifier))


@app.get("/api/flights")
def get_flights_api() -> Response | tuple[Response, int]:
    """Return live aircraft for the requested airline."""
    airline: str = request.args.get("airline", "United")
    try:
        return jsonify(get_flights_by_airline(airline))
    except OpenSkyError as exc:
        app.logger.warning("OpenSky lookup failed: %s", exc)
        return jsonify({"error": "flight data unavailable"}), 502


@app.get("/api/flight/<identifier>")
def get_flight(identifier: str) -> Response | tuple[Response, int]:
    """Track one aircraft by flight number, callsign, or tail number."""
    try:
        matches = client.find_by_identifier(identifier)
    except TailnumLookupUnavailable as exc:
        return jsonify({"error": str(exc)}), 400
    except OpenSkyError as exc:
        app.logger.warning("OpenSky lookup failed: %s", exc)
        return jsonify({"error": "flight data unavailable"}), 502
    if not matches:
        return jsonify({"error": f"No live aircraft found for '{identifier}'"}), 404
    return jsonify(
        {"identifier": identifier, "matches": [_state_to_dict(m) for m in matches]}
    )


if __name__ == "__main__":
    app.run(host=config.FLASK_HOST, port=config.FLASK_PORT, debug=config.DEBUG)
