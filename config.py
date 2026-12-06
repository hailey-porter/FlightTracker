import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Configuration
OPENSKY_API_KEY = os.getenv('OPENSKY_API_KEY')
FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
FLASK_PORT = int(os.getenv('FLASK_PORT', 5000))
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

# Application settings
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')