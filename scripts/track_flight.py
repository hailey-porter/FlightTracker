"""
Script to track multiple flights simultaneously.

Usage:
    python track_flight.py UA1234
    python track_flight.py UA5678 UA9012

This script queries the OpenSky API for each tail number and returns their positions.
"""

import sys
from flight_tracker import get_flight_data

def main():
    if len(sys.argv) < 2:
        print("Usage: python track_flight.py TAILNUM [TAILNUM] [...]")
        return
    
    tailnums = [tail.upper().replace('-', '').replace(' ', '') for tail in sys.argv[1:]]
    
    for tailnum in tailnums:
        flight_data = get_flight_data(tailnum)
        if flight_data.get('success'):
            print(f"\nFlight {flight_data['tailnum']} ({flight_data['callsign']}):")
            print(f"  Status: {flight_data['status']}")
            print(f"  Position: {flight_data['position']['lat']}, {flight_data['position']['lon']}")
            print(f"  Altitude: {flight_data['position']['alt']} ft")
        else:
            print(f"\nFlight {tailnum}: {flight_data.get('message', 'Unknown error')}")

if __name__ == '__main__':
    main()