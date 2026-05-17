import math
import random
from sqlalchemy.orm import Session
from database import SessionLocal, Event, SafeZone
import datetime

def calculate_safe_zones():
    print("Generating localized safe shelters (within 1-2km) for each active event...")
    db: Session = SessionLocal()
    try:
        # Get all active events
        events = db.query(Event).all()
        if not events:
            print("No events to generate shelters for.")
            return

        # Clear existing safe zones
        db.query(SafeZone).delete()
        
        # We want to generate 3 local shelters within ~1-2km radius for each event.
        # ~1.11 km is approximately 0.01 degrees of latitude.
        # So a 1-2 km radius translates to an offset between 0.009 and 0.018 degrees.
        random.seed(42) # Seed for consistent generation during tests

        for event in events:
            for i in range(3):
                # Generate random offset in a circular pattern around the event
                angle = random.uniform(0, 2 * math.pi)
                dist_deg = random.uniform(0.009, 0.018) # ~1.0km to 2.0km
                
                offset_lat = dist_deg * math.sin(angle)
                # Adjust longitude offset based on latitude to maintain consistent km distance
                cos_lat = math.cos(math.radians(event.latitude))
                offset_lon = dist_deg * math.cos(angle) / (cos_lat if cos_lat > 0.1 else 0.1)
                
                safe_zone = SafeZone(
                    latitude=event.latitude + offset_lat,
                    longitude=event.longitude + offset_lon,
                    calculated_at=datetime.datetime.utcnow()
                )
                db.add(safe_zone)
        
        db.commit()
        print(f"Generated {len(events) * 3} localized safe shelters across all active events.")
        
    except Exception as e:
        db.rollback()
        print(f"Error calculating safe zones: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    calculate_safe_zones()
