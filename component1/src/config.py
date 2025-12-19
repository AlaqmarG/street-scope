"""Configuration constants and paths for the road condition data collector."""
from pathlib import Path

TARGET_BUNDLE_ID = "dev.condyl.capture-logger"

APP_STAGING_DIR = Path.home() / "Library" / "Application Support" / "capture_logger"
COPIED_PYTHON_APP = APP_STAGING_DIR / "Python.app"

CAPTURE_DIR = Path(__file__).resolve().parent / "captures"

ROAD_CONDITIONS = ["safe", "minor_issues", "major_problems"]

PROBLEM_TYPES = ["potholes", "cracks", "flooding", "construction", "debris"]

NMEA_HOST = "192.168.40.248"
NMEA_PORT = 11123

