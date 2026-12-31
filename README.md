# Flight Tracker

A single-page live flight tracking dashboard: search a flight by its flight
number (e.g. `UA1234`) and watch it on an interactive Leaflet map, with a
sidebar list of all matching aircraft. Built on free, anonymous
[OpenSky Network](https://opensky-network.org/) live data — no API key
required.

## How searching works

OpenSky broadcasts aircraft *callsigns* (e.g. `UAL1234` for a United flight),
not flight numbers or tail numbers. The app normalizes your input and matches
it against live broadcast callsigns:

| You type      | Matches            | How                                  |
|---------------|--------------------|----------------------------------------|
| `UA1234`     | `UAL1234`          | airline shorthand → ICAO prefix        |
| `UAL1234`    | `UAL1234`          | exact callsign                        |
| `ual 1234`   | `UAL1234`          | case/separator-insensitive             |
| `UAL12`      | `UAL1234`          | prefix match (may return candidates)   |

Prefix searches can over-match (e.g. `UA852` also matches `UAL1852`), so the
sidebar lists every candidate and lets you pick the right aircraft.

**Tail numbers (N-numbers like N36471):** not currently supported — OpenSky
live states carry no registration field, and per project direction, searching
by flight number covers the use case. The `resolve_tailnum()` method in
`flight_tracker.py` is a documented seam if that ever changes; research notes
live in the project's issue tracker.

## Quick start

### Run directly (no Docker required)

Requires Python 3.10+ (Raspberry Pi OS Bookworm ships 3.11 — fine as-is).
All dependencies are pure Python, so this works on ARM without compilation.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # optional; sane defaults work without it
python app.py
```

The dashboard is at http://127.0.0.1:5000.

### Raspberry Pi — 24/7 kiosk deployment

To run the dashboard permanently on a Pi with an attached screen (auto-start
on boot, restart on crash, fullscreen browser):

```bash
git clone https://github.com/hailey-porter/FlightTracker.git
cd FlightTracker
bash deploy/setup_pi.sh
```

The script installs the venv and dependencies, sets up a **systemd service**
(`flighttracker.service` — starts on boot, restarts on failure), and configures
**Chromium kiosk mode** (autologin + fullscreen dashboard on the attached
screen). Reboot to verify. Useful commands afterwards:

```bash
systemctl status flighttracker      # service health
journalctl -u flighttracker -f      # live app logs
```

Notes:
- The service binds `127.0.0.1` (screen-local). To also view the dashboard
  from other devices on the LAN, set `FLASK_HOST=0.0.0.0` in
  `/etc/systemd/system/flighttracker.service` and `sudo systemctl restart flighttracker`.
- The app needs internet access for live OpenSky data; if the API is
  unreachable the dashboard keeps polling and recovers automatically.

### Docker (optional — dev/CI only)

Docker is **not required** to run FlightTracker; it's optional tooling for
development and the quality gates.

```bash
docker compose up flighttracker          # run the app in a container
docker compose run --rm lint             # quality gates
docker compose run --rm test
```

The dashboard is at http://localhost:5000. Code changes on the host are
picked up with `docker compose restart flighttracker` (the repo is
volume-mounted into the container).

## Configuration

Environment variables (optionally via `.env`):

| Variable          | Default                  | Purpose                                    |
|-------------------|--------------------------|---------------------------------------------|
| `FLASK_HOST`     | `127.0.0.1`             | `0.0.0.0` only when LAN access is wanted    |
| `FLASK_PORT`     | `5000`                   | HTTP port                                    |
| `DEBUG`           | `False`                  | Flask debug mode (off in production)         |
| `SECRET_KEY`      | dev placeholder           | Change for anything non-local                  |
| `OPENSKY_API_KEY` | *(empty)*               | Reserved for a future authenticated tier      |

## HTTP API

- `GET /api/flight/<identifier>` — track one aircraft by flight number or
  callsign; returns matching live states (404 when nothing is airborne)
- `GET /api/flights?airline=united` — all live aircraft for an airline
  (accepts airline names like `united` or raw callsign prefixes like `UAL`)
- `GET /track/<identifier>` — shareable deep link onto the dashboard
- `GET /?track=UA1234,UAL5678` — comma-separated seeds for the sidebar list
  (tracked flights persist in browser localStorage)

## Quality gates (optional Docker tooling)

Everything runs in the Docker test image — no local tooling needed:

```bash
docker compose run --rm lint    # ruff check + ruff format --check + mypy (strict)
docker compose run --rm test    # pytest
```

## Project structure

```
├── app.py                  # Flask app: dashboard page + JSON API
├── config.py               # Environment-driven configuration
├── flight_tracker.py       # OpenSky client (states cache, identifier matching)
├── static/
│   ├── css/style.css       # Dashboard styling
│   └── js/tracking.js      # Dashboard logic (map, sidebar, polling)
├── templates/index.html    # Single-page dashboard shell
├── deploy/                 # Raspberry Pi deployment (systemd unit + setup script)
├── scripts/                # Utility scripts (demo launcher, client demo)
├── tests/                  # pytest suite (30 tests)
├── Dockerfile              # python:3.12-slim + ruff/mypy/pytest
└── docker-compose.yml      # flighttracker app + lint/test helpers
```

## Roadmap / ideas

- **Future (scheduled) flights**: OpenSky's anonymous feed only carries
  aircraft currently airborne, so the sidebar shows live flights only.
  Scheduled flights would need a different data source (e.g. an aviation
  scheduling API).
- **Tail-number lookup**: possible via free public sources (research done —
  see issue tracker), pending project direction.

## Security notes

- OpenSky callsigns come from aircraft transponder data and are treated as
  untrusted input — the frontend builds all data-derived DOM with
  `createElement` + `textContent`, never raw HTML interpolation.
- Never commit `.env`; keep `DEBUG=False` outside local development.

## License

MIT License — see [LICENSE](LICENSE) for details.