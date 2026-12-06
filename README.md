# Flight Tracking Dashboard - United Fleet Monitor (OpenSky API)

## Overview
A web-based dashboard displaying real-time United Airlines flight positions using **OpenSky API**, running on a Raspberry Pi.

**Goal:** Display all United airline flights in real-time on an interactive Leaflet.js map. Manual input for testing, with optional calendar integration planned for Phase 3.

## Quick Start

### Prerequisites
- Python 3.7+ installed
- No API key needed for OpenSky free tier (basic flight tracking)
- Git initialized and connected to GitHub

### Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Run the application:**
   ```bash
   python app.py
   ```
   
   The dashboard will be available at http://localhost:5000

## Features

- **Flight Tracking**: Real-time position data from OpenSky API (tailnum-based)
- **Interactive Map**: Leaflet.js map showing United flight positions across US
- **Manual Input**: Add any United flight for tracking via web interface by tailnumber
- **OpenSky Integration**: Uses tailnum format (e.g., "UA-1234" for United flights)

## Configuration

Copy `.env.example` to `.env` and update the Raspberry Pi configuration if deploying:
```bash
cp .env.example .env
# Edit .env with your Pi's IP address if deploying to Raspberry Pi
```

## Project Structure

```
project/
├── app.py                  # Main Flask application with OpenSky routes
├── config.py               # Configuration and credentials
├── flight_tracker.py       # OpenSky API client (tailnum-based tracking)
├── dashboard/              # Frontend files
├── templates/             # HTML templates
├── scripts/               # Utility scripts
├── test_data/             # Test data files
├── tests/                 # Test files
├── .env                   # Environment variables (DO NOT COMMIT)
├── .gitignore            # Git ignore rules
└── README.md              # This file
```

## GitHub Connectivity

### Branch Management
- Main branch: Production code
- Feature branches: `feature/<name>` for new features
- Bug fixes: `fix/<issue-number>/<description>`

### Pull Request Process
1. Create feature branch from main
2. Make changes and test thoroughly
3. Submit pull request with clear description
4. Review and merge to main

## Deployment

### Raspberry Pi Deployment
1. Set up SSH access to Pi
2. Upload code via Git or SCP
3. Configure systemd service for auto-start
4. Update `.env` with Pi-specific settings

## Security Notes

- **NEVER commit `.env` file** - contains credentials
- Use environment variables for sensitive data
- Keep API keys secure and rotate periodically

## License

MIT License - See LICENSE file for details.