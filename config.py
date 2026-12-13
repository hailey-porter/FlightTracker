"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

# API configuration
# Reserved for a future OpenSky authenticated tier; the client currently
# uses anonymous access, which is sufficient for this project.
OPENSKY_API_KEY: str | None = os.getenv("OPENSKY_API_KEY") or None

# Flask server settings
FLASK_HOST: str = os.getenv("FLASK_HOST") or "127.0.0.1"
FLASK_PORT: int = int(os.getenv("FLASK_PORT") or "5000")
DEBUG: bool = (os.getenv("DEBUG") or "False").lower() == "true"

# Application settings
SECRET_KEY: str = os.getenv("SECRET_KEY") or "dev-secret-key-change-in-production"
