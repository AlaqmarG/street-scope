"""Utility functions for heading and bearing calculations."""
import math


def format_heading(heading_degrees):
    """Convert heading in degrees to cardinal direction."""
    if heading_degrees is None:
        return None

    directions = [
        "N",
        "NNE",
        "NE",
        "ENE",
        "E",
        "ESE",
        "SE",
        "SSE",
        "S",
        "SSW",
        "SW",
        "WSW",
        "W",
        "WNW",
        "NW",
        "NNW",
    ]
    idx = int((heading_degrees + 11.25) // 22.5) % 16
    return directions[idx]


def bearing_between(coord_a, coord_b):
    """Return bearing in degrees from coord_a to coord_b."""
    if coord_a is None or coord_b is None:
        return None

    lat1 = math.radians(coord_a.latitude)
    lat2 = math.radians(coord_b.latitude)
    diff_long = math.radians(coord_b.longitude - coord_a.longitude)

    if abs(diff_long) < 1e-12 and abs(lat2 - lat1) < 1e-12:
        return None

    x = math.sin(diff_long) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(diff_long)
    bearing = math.degrees(math.atan2(x, y))
    return (bearing + 360.0) % 360.0


def distance_between(coord_a, coord_b):
    """Calculate distance in meters between two coordinates using Haversine formula."""
    if coord_a is None or coord_b is None:
        return None

    # Earth's radius in meters
    R = 6371000

    lat1 = math.radians(coord_a.latitude)
    lat2 = math.radians(coord_b.latitude)
    delta_lat = math.radians(coord_b.latitude - coord_a.latitude)
    delta_lon = math.radians(coord_b.longitude - coord_a.longitude)

    a = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    distance = R * c
    return distance

