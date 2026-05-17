import requests
import datetime
from sqlalchemy.orm import Session
from database import SessionLocal, Event, Base, engine

# Create tables if not exist (handled in database.py already, but safe to call)
Base.metadata.create_all(bind=engine)

USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"

def fetch_and_clean_data():
    print("Fetching live data from USGS...")
    response = requests.get(USGS_URL)
    response.raise_for_status()
    data = response.json()
    
    features = data.get("features", [])
    print(f"Fetched {len(features)} total events.")
    
    cleaned_events = []
    
    for feature in features:
        props = feature.get("properties", {})
        geom = feature.get("geometry", {})
        
        magnitude = props.get("mag")
        # Filter logic: only process events with magnitude >= 3.0
        if magnitude is None or magnitude < 3.0:
            continue
        
        coords = geom.get("coordinates", [])
        if len(coords) < 2:
            continue
            
        lon, lat = coords[0], coords[1]
        timestamp_ms = props.get("time")
        
        if timestamp_ms is None:
            continue
            
        # Normalize timestamp
        event_time = datetime.datetime.fromtimestamp(timestamp_ms / 1000.0)
        
        # Calculate severity radius (heuristic: mag * 0.5 km) for realistic neighborhood-scale routing
        severity_radius = magnitude * 0.5
        
        event = Event(
            id=feature.get("id"),
            type=props.get("type", "earthquake"),
            magnitude=magnitude,
            severity_radius=severity_radius,
            latitude=lat,
            longitude=lon,
            timestamp=event_time,
            location_description=props.get("place", "")
        )
        cleaned_events.append(event)
        
    print(f"Cleaned data: {len(cleaned_events)} events with magnitude >= 3.0.")
    return cleaned_events

def insert_events(events: list[Event]):
    db: Session = SessionLocal()
    try:
        inserted_count = 0
        for event in events:
            # Check if exists
            existing = db.query(Event).filter(Event.id == event.id).first()
            if not existing:
                db.add(event)
                inserted_count += 1
        db.commit()
        print(f"Inserted {inserted_count} new events into the database.")
    except Exception as e:
        db.rollback()
        print(f"Database error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    events = fetch_and_clean_data()
    insert_events(events)
