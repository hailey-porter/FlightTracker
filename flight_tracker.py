import requests
from datetime import datetime
import json

class FlightTrackerClient:
    """OpenSky API Client for flight tracking"""
    
    def __init__(self, api_key=None):
        if api_key:
            self.base_url = "https://opensky-network.org/api/states"
            self.header = {
                'accept': 'application/json',
                'Accept-Encoding': 'gzip',
                'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36'
            }
        else:
            self.base_url = "https://opensky-network.org/api/states/all"  # Free tier
            self.header = {}
    
    def get_flight_positions(self, limit=None):
        """Get all aircraft positions from OpenSky"""
        params = {'limit': limit} if limit else {}
        try:
            response = requests.get(
                self.base_url,
                headers=self.header,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching flight data: {e}")
            return []
    
    def get_positions(self, tailnum):
        """Get position for specific aircraft by tailnumber"""
        try:
            response = requests.get(
                f"https://opensky-network.org/api/states/all",
                headers=self.header,
                timeout=30
            )
            if response.status_code == 200:
                states = response.json()
                for state in states:
                    for ac in state.get('ac', []):
                        tid = ac.get('callsign')
                        # Extract tailnum from callsign (e.g., "UA123" -> "123")
                        if 'UA' in tid.upper():  # United Airlines
                            return [ac]
            return None
        except Exception as e:
            print(f"Error fetching position: {e}")
            return []
    
    def get_airport_info(self, airport_code):
        """Get airport information"""
        try:
            # Using FlightAware API for airport info
            response = requests.get(
                f"https://flightaware.com/media/python/airport_data/{airport_code}.json",
                timeout=30
            )
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Error fetching airport info: {e}")
        return None
    
    def get_latest_release(self, owner='hailey-porter', repo='FlightTracker'):
        """Get latest release from GitHub"""
        try:
            response = requests.get(
                f"https://api.github.com/repos/{owner}/{repo}/releases/latest",
                timeout=30
            )
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Error fetching release info: {e}")
        return None
    
    def get_commit_info(self, owner='hailey-porter', repo='FlightTracker', sha=None):
        """Get commit information"""
        try:
            if sha:
                url = f"https://api.github.com/repos/{owner}/{repo}/commits/{sha}"
            else:
                url = f"https://api.github.com/repos/{owner}/{repo}/commits?per_page=1"
            response = requests.get(url, timeout=30)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Error fetching commit info: {e}")
        return None
