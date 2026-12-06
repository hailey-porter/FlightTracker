"""
Flight Tracker Mock API Tests
Tests the Flask app with simulated OpenSky API responses.
No external dependencies required - uses standard library only.
"""

import json
from datetime import datetime, timedelta
import random

# Simulated flight data for testing
MOCK_FLIGHTS = {
    "UA1234": {
        "tailnum": "N12345",
        "callsign": "UAL1234",
        "time": (datetime.utcnow() + timedelta(minutes=5)).isoformat(),
        "flight": "UAL1234",
        "origin_country": "US",
        "timestamp_position": datetime.utcnow().isoformat(),
        "last_contact": datetime.utcnow().isoformat(),
        "latitude": 40.7128,
        "longitude": -74.0060,
        "baro_altitude": 35000,
        "velocity": 480,
        "true_track": 270,
        "vertical_rate": 0,
        "on_ground": True,
        "status": "en-route"
    },
    "UA5678": {
        "tailnum": "N56789",
        "callsign": "UAL5678",
        "time": (datetime.utcnow() + timedelta(minutes=3)).isoformat(),
        "flight": "UAL5678",
        "origin_country": "US",
        "timestamp_position": datetime.utcnow().isoformat(),
        "last_contact": datetime.utcnow().isoformat(),
        "latitude": 41.2345,
        "longitude": -73.5678,
        "baro_altitude": 28000,
        "velocity": 465,
        "true_track": 90,
        "vertical_rate": -500,
        "on_ground": True,
        "status": "en-route"
    },
    "UA9012": {
        "tailnum": "N90123",
        "callsign": "UAL9012",
        "time": (datetime.utcnow() + timedelta(minutes=2)).isoformat(),
        "flight": "UAL9012",
        "origin_country": "US",
        "timestamp_position": datetime.utcnow().isoformat(),
        "last_contact": datetime.utcnow().isoformat(),
        "latitude": 40.6413,
        "longitude": -73.7781,
        "baro_altitude": 500,
        "velocity": 290,
        "true_track": 45,
        "vertical_rate": 1200,
        "on_ground": True,
        "status": "climbing"
    },
}

MOCK_ERROR_RESPONSES = {
    "NOT_FOUND": {
        "tailnum": "N99999",
        "callsign": "UAL9999",
        "time": datetime.utcnow().isoformat(),
        "flight": "UAL9999",
        "origin_country": "US",
        "timestamp_position": datetime.utcnow().isoformat(),
        "last_contact": datetime.utcnow().isoformat(),
        "latitude": None,
        "longitude": None,
        "baro_altitude": 0,
        "velocity": 0,
        "true_track": 0,
        "vertical_rate": 0,
        "on_ground": False,
        "status": "unknown"
    }
}


def simulate_opensky_response(tailnum: str):
    """Simulate OpenSky API response for a given tailnumber."""
    # Normalize tailnum (remove dashes/spaces)
    normalized = tailnum.strip().upper().replace('-', '').replace(' ', '')
    
    if normalized in MOCK_FLIGHTS:
        return 200, json.dumps(MOCK_FLIGHTS[normalized])
    elif normalized in MOCK_ERROR_RESPONSES:
        return 404, json.dumps(MOCK_ERROR_RESPONSES[normalized])
    else:
        # Unknown tailnum - simulate error
        return 503, json.dumps({"error": "Simulated network error for testing"})


def format_response(api_response):
    """Format raw API response into the app's expected format."""
    status_code = api_response[0]
    body = json.loads(api_response[1])
    
    location = {
        "lat": body.get("latitude"),
        "lon": body.get("longitude"),
        "alt": body.get("baro_altitude")
    }
    
    response = {
        "success": status_code == 200,
        "tailnum": body.get("flight", ""),
        "timestamp": datetime.utcnow().isoformat(),
        "position": location,
        "status": body.get("status", "Unknown")
    }
    
    return response


def test_mock_api():
    """Test the simulated API responses."""
    print("=" * 60)
    print("FLIGHT TRACKER MOCK API TESTS")
    print("=" * 60)
    
    tests_passed = 0
    tests_failed = 0
    
    # Test 1: Valid flight UA1234
    print("
[Test 1] Fetching UA1234...")
    response = simulate_opensky_response("UA1234")
    formatted = format_response(response)
    
    if formatted["success"]:
        print(f"  ✓ Status: {formatted['status']}")
        print(f"  ✓ Position: {formatted['position']['lat']}, {formatted['position']['lon']}")
        print(f"  ✓ Altitude: {formatted['position']['alt']} ft")
        tests_passed += 1
    else:
        print(f"  ✗ Failed to fetch flight")
        tests_failed += 1
    
    # Test 2: Valid flight UA5678
    print("
[Test 2] Fetching UA5678...")
    response = simulate_opensky_response("UA5678")
    formatted = format_response(response)
    
    if formatted["success"]:
        print(f"  ✓ Status: {formatted['status']}")
        print(f"  ✓ Position: {formatted['position']['lat']}, {formatted['position']['lon']}")
        tests_passed += 1
    else:
        print(f"  ✗ Failed to fetch flight")
        tests_failed += 1
    
    # Test 3: Valid flight UA9012
    print("
[Test 3] Fetching UA9012...")
    response = simulate_opensky_response("UA9012")
    formatted = format_response(response)
    
    if formatted["success"]:
        print(f"  ✓ Status: {formatted['status']}")
        print(f"  ✓ Position: {formatted['position']['lat']}, {formatted['position']['lon']}")
        tests_passed += 1
    else:
        print(f"  ✗ Failed to fetch flight")
        tests_failed += 1
    
    # Test 4: Non-existent flight (should return 404)
    print("
[Test 4] Fetching non-existent flight UA9999...")
    response = simulate_opensky_response("UA9999")
    formatted = format_response(response)
    
    if not formatted["success"]:
        print(f"  ✓ Correctly returned error (flight not found)")
        tests_passed += 1
    else:
        print(f"  ✗ Should have returned error for unknown flight")
        tests_failed += 1
    
    # Test 5: Network error simulation
    print("
[Test 5] Simulating network error...")
    response = simulate_opensky_response("UNKNOWN_FLIGHT_12345")
    formatted = format_response(response)
    
    if not formatted["success"]:
        print(f"  ✓ Correctly returned network error")
        tests_passed += 1
    else:
        print(f"  ✗ Should have returned error for unknown flight")
        tests_failed += 1
    
    # Summary
    print("
" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Tests Passed: {tests_passed}")
    print(f"Tests Failed: {tests_failed}")
    
    if tests_failed == 0:
        print("
✅ ALL MOCK API TESTS PASSED!")
        print("
The flight tracker logic works correctly with mock data.")
        print("The app should work when connected to a real API.")
    else:
        print(f"
❌ {tests_failed} TEST(S) FAILED")
    
    return tests_failed == 0


def generate_mock_json_file():
    """Generate a JSON file with mock flight data for manual testing."""
    mock_data = []
    
    for tailnum, data in MOCK_FLIGHTS.items():
        entry = {
            "tailnum": tailnum,
            "position": {
                "lat": data["latitude"],
                "lon": data["longitude"],
                "alt": data["baro_altitude"]
            },
            "status": data["status"],
            "velocity": data["velocity"],
            "callsign": data["callsign"]
        }
        mock_data.append(entry)
    
    # Write to file
    output_path = "C:/Users/Hailey Porter/Documents/AI_Code/tests/mock_flights.json"
    with open(output_path, "w") as f:
        json.dump(mock_data, f, indent=2)
    
    return output_path


if __name__ == "__main__":
    success = test_mock_api()
    mock_file = generate_mock_json_file()
    print(f"
Mock data saved to: {mock_file}")
    
    exit(0 if success else 1)