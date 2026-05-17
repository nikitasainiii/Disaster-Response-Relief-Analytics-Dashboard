import requests
import math
from database import SafeZone, Event
from pydantic import BaseModel
from typing import List, Tuple

OSRM_BASE_URL = "http://router.project-osrm.org/route/v1/driving"

class RouteRequest(BaseModel):
    start_lat: float
    start_lon: float

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two coordinates in km"""
    R = 6371.0
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def distance_point_to_segment(p_lat, p_lon, s1_lat, s1_lon, s2_lat, s2_lon):
    """
    Approximate the shortest distance from a point to a line segment in km.
    Uses equirectangular projection for local approximations.
    """
    # Convert lat/lon to approximate km grid relative to s1
    km_per_deg_lat = 111.32
    km_per_deg_lon = 40075.0 * math.cos(math.radians(p_lat)) / 360.0
    
    px = (p_lon - s1_lon) * km_per_deg_lon
    py = (p_lat - s1_lat) * km_per_deg_lat
    
    sx = (s2_lon - s1_lon) * km_per_deg_lon
    sy = (s2_lat - s1_lat) * km_per_deg_lat
    
    segment_length_squared = sx**2 + sy**2
    
    if segment_length_squared == 0:
        return math.sqrt(px**2 + py**2)
        
    # Project point onto segment, clamping to [0, 1]
    t = max(0, min(1, (px * sx + py * sy) / segment_length_squared))
    
    # Find closest point on segment
    proj_x = t * sx
    proj_y = t * sy
    
    # Return distance from point to closest point
    return math.sqrt((px - proj_x)**2 + (py - proj_y)**2)

def get_nearest_safe_zone(start_lat, start_lon, db_session) -> SafeZone:
    zones = db_session.query(SafeZone).all()
    if not zones:
        return None
        
    nearest = min(zones, key=lambda z: haversine_distance(start_lat, start_lon, z.latitude, z.longitude))
    return nearest

def fetch_osrm_route(start_lat, start_lon, end_lat, end_lon, waypoints=None):
    """Fetches route from OSRM. Returns GeoJSON LineString geometry, duration (s), and distance (m).

    NOTE: This uses the public OSRM demo server which is intended for development
    and testing only. For production use, host your own OSRM instance or switch
    to a commercial routing provider (e.g. Mapbox Directions API).
    """
    # OSRM expects format: lon,lat;lon,lat
    coords = f"{start_lon},{start_lat}"
    if waypoints:
        for w_lat, w_lon in waypoints:
            coords += f";{w_lon},{w_lat}"
    coords += f";{end_lon},{end_lat}"

    url = f"{OSRM_BASE_URL}/{coords}?geometries=geojson&overview=full"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.exceptions.Timeout:
        print("OSRM request timed out.")
        return None, None, None
    except requests.exceptions.RequestException as e:
        print(f"OSRM request failed: {e}")
        return None, None, None

    data = response.json()
    if data.get("code") != "Ok" or not data.get("routes"):
        return None, None, None

    route = data["routes"][0]
    return route["geometry"], route["duration"], route["distance"]

def check_route_intersection(route_geometry, events: List[Event]) -> Event:
    """Checks if the route line string intersects with any event's severity radius. Returns the first intersecting event or None."""
    coordinates = route_geometry["coordinates"] # List of [lon, lat]
    
    # Route is a series of line segments
    for i in range(len(coordinates) - 1):
        s1_lon, s1_lat = coordinates[i]
        s2_lon, s2_lat = coordinates[i+1]
        
        for event in events:
            dist = distance_point_to_segment(event.latitude, event.longitude, s1_lat, s1_lon, s2_lat, s2_lon)
            if dist < event.severity_radius:
                return event # Intersection found
                
    return None

def calculate_safe_route(start_lat, start_lon, db_session):
    nearest_zone = get_nearest_safe_zone(start_lat, start_lon, db_session)
    if not nearest_zone:
        return {"error": "No safe zones available."}
        
    end_lat, end_lon = nearest_zone.latitude, nearest_zone.longitude
    
    # 1. Calculate direct route
    geometry, duration, distance = fetch_osrm_route(start_lat, start_lon, end_lat, end_lon)
    if not geometry:
        return {"error": "Routing failed."}
        
    # 2. Check for intersections with disaster zones
    active_events = db_session.query(Event).all()
    intersecting_event = check_route_intersection(geometry, active_events)
    
    # 3. Avoidance Logic
    if intersecting_event:
        print(f"Route intersected with disaster {intersecting_event.id}. Recalculating avoidance...")
        # Calculate a waypoint perpendicular to the disaster epicentre to bypass the radius (using a localized 0.5km buffer)
        avoid_lat = intersecting_event.latitude + ((intersecting_event.severity_radius + 0.5) / 111.32)
        avoid_lon = intersecting_event.longitude + ((intersecting_event.severity_radius + 0.5) / (111.32 * math.cos(math.radians(intersecting_event.latitude))))
        
        geometry, duration, distance = fetch_osrm_route(start_lat, start_lon, end_lat, end_lon, waypoints=[(avoid_lat, avoid_lon)])
        is_safe = check_route_intersection(geometry, active_events) is None
    else:
        is_safe = True

    # Convert distance to kilometers and round
    distance_km = round(distance / 1000.0, 1) if distance is not None else 0.0
    duration_minutes = round(duration / 60.0, 1) if duration is not None else 0.0

    return {
        "start": {"lat": start_lat, "lon": start_lon},
        "end": {"lat": end_lat, "lon": end_lon},
        "geometry": geometry,
        "is_safe": is_safe,
        "duration_minutes": duration_minutes,
        "distance_km": distance_km,
        "intersected": intersecting_event is not None
    }
