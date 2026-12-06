"""
Demo script for tracking a single flight.
Runs the Flask app with a pre-configured tail number.

Usage:
    python track_flight_demo.py

This will launch the Flask application and open the browser to track UA1234.
"""

from flask import Flask, redirect, url_for
import webbrowser

app = Flask(__name__)

@app.route('/')
def index():
    return redirect(url_for('track_flight'))

if __name__ == '__main__':
    # Open browser to track flight
    webbrowser.open('http://localhost:3000')
    app.run(debug=True, port=3000)
