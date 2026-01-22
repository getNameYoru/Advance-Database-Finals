"""
Grocery Inventory System
Main application entry point for the Flask web application.

This file initializes the Flask application, loads configuration,
and imports routes to handle HTTP requests.
"""

from flask import Flask
from config import Config

# Initialize Flask application
app = Flask(__name__)

# Load configuration from Config class
app.config.from_object(Config)

# Initialize app-specific settings
Config.init_app(app)

# Import routes at the end to avoid circular import errors
# This is important because routes.py imports 'app' from this module
from routes import *

# Main entry point
if __name__ == '__main__':
    """
    Run the Flask development server.
    Debug mode is enabled for development with hot-reloading.
    For production, use a WSGI server like Gunicorn or uWSGI.
    """
    print("\n" + "="*60)
    print("🚀 Grocery Inventory System Starting...")
    print("="*60)
    print(f"📍 Server running at: http://localhost:5000")
    print(f"🔐 Login page: http://localhost:5000/login")
    print(f"📊 Dashboard: http://localhost:5000/dashboard")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
