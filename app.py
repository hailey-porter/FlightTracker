from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import requests
from datetime import datetime
import os

class FlightTracker:
    def __init__(self):
        self.app = Flask(__name__)
        self.app.config['CORS_HEADERS'] = 'Content-Type'
        CORS(self.app)
        
        # Initialize OpenSky client
        from flight_tracker import FlightTrackerClient
        self.client = FlightTrackerClient()
        
    def get_flights_by_airline(self, airline_code):
        """Get flights for a specific airline by tailnumber pattern"""
        try:
            response = self.client.get_flight_positions()
            flights = []
            for aircraft in response['ac']:  # aircraft
                if aircraft.get('operator') and airline_code.upper() in aircraft['operator'].upper():
                    tailnum = aircraft.get('identification', {}).get('id', '')
                    lat, lon = self._get_position(tailnum)
                    flights.append({
                        'tailnum': tailnum,
                        'lat': lat,
                        'lon': lon,
                        'operator': aircraft['operator'],
                        'type': aircraft.get('type', '')
                    })
            return flights
        except Exception as e:
            print(f"Error getting flights: {e}")
            return []
    
    def _get_position(self, tailnum):
        """Get position for specific tailnumber"""
        try:
            response = self.client.get_positions(tailnum)
            if response and len(response) > 0:
                lat = response[0].get('lat', '')
                lon = response[0].get('lon', '')
                return (lat, lon) if lat and lon else None
        except Exception as e:
            print(f"Error getting position: {e}")
        return None
    
    @app.route('/')
    def home():
        return render_template('index.html')
    
    @app.route('/flights')
    def flights_page():
        return render_template('flights.html')
    
    @app.route('/api/flights')
    def get_flights_api():
        """API endpoint to get all United flights"""
        airline_code = request.args.get('airline', 'United')
        flights = self.get_flights_by_airline(airline_code)
        return jsonify(flights)
    
    @app.route('/api/flight/<tailnum>')
    def get_flight(tailnum):
        """Get position for specific tailnumber"""
        position = self._get_position(tailnum)
        if position:
            return jsonify({'tailnum': tailnum, 'lat': position[0], 'lon': position[1]})
        return jsonify({'error': f'Flight {tailnum} not found'}), 404
    
    if __name__ == '__main__':
        tracker = FlightTracker()
        tracker.app.run(host='0.0.0.0', port=5000)
