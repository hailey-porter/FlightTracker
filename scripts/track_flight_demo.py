"""Quick manual-testing helper: open the dashboard in a browser.

Run the server first (python app.py), then use this script to open the
live flights page.

Usage:
    python scripts/track_flight_demo.py
"""

from __future__ import annotations

import webbrowser

BASE_URL = "http://127.0.0.1:5000"


def main() -> int:
    """Open the dashboard in the default browser."""
    webbrowser.open(BASE_URL)
    print(f"Opened {BASE_URL} (server must already be running)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
