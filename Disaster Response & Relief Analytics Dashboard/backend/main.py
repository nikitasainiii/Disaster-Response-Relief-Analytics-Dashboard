import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import SessionLocal, Event, SafeZone

load_dotenv()

# ---------------------------------------------------------------------------
# Lifespan: no automatic hydration on startup.
# Use the POST /api/hydrate endpoint (with HYDRATE_SECRET) to populate data.
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Disaster Response Analytics API",
    description="REST API powering the Disaster Response & Relief Analytics Dashboard.",
    version="1.0.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS — restrict to the configured frontend URL in production.
# Set FRONTEND_URL env var to your deployed frontend domain.
# Default falls back to the Vite dev server for local development.
# ---------------------------------------------------------------------------
_raw_origins = os.getenv("FRONTEND_URL", "http://localhost:5173")
allowed_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# DB Dependency
# ---------------------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Data endpoints
# ---------------------------------------------------------------------------
@app.get("/api/events", summary="List all seismic events")
def get_events(db: Session = Depends(get_db)):
    return db.query(Event).order_by(Event.timestamp.desc()).all()


@app.get("/api/safe-zones", summary="List all calculated safe zones")
def get_safe_zones(db: Session = Depends(get_db)):
    return db.query(SafeZone).all()


@app.get("/api/stats", summary="Aggregated severity statistics")
def get_stats(db: Session = Depends(get_db)):
    events = db.query(Event).all()
    active_alerts = len(events)

    severity = {"3.0 - 4.0": 0, "4.0 - 5.0": 0, "5.0+": 0}

    for e in events:
        if 3.0 <= e.magnitude < 4.0:
            severity["3.0 - 4.0"] += 1
        elif 4.0 <= e.magnitude < 5.0:
            severity["4.0 - 5.0"] += 1
        elif e.magnitude >= 5.0:
            severity["5.0+"] += 1

    chart_data = [{"name": k, "count": v} for k, v in severity.items()]

    return {
        "active_alerts": active_alerts,
        "severity_breakdown": chart_data,
    }


# ---------------------------------------------------------------------------
# Protected hydration endpoint
# Trigger via: POST /api/hydrate  with header  X-Hydrate-Secret: <your secret>
# ---------------------------------------------------------------------------
_HYDRATE_SECRET = os.getenv("HYDRATE_SECRET", "")


@app.post("/api/hydrate", summary="Fetch live USGS data and recalculate safe zones")
def hydrate(x_hydrate_secret: str = Header(default=""), db: Session = Depends(get_db)):
    """
    Fetches the latest earthquake data from USGS, inserts new events into the
    database, and recalculates safe zones.

    Protected by the HYDRATE_SECRET environment variable.  Set that variable
    and pass it in the `X-Hydrate-Secret` request header.
    """
    if _HYDRATE_SECRET and x_hydrate_secret != _HYDRATE_SECRET:
        raise HTTPException(status_code=401, detail="Invalid or missing hydration secret.")

    try:
        from fetch_data import fetch_and_clean_data, insert_events
        from calculate_zones import calculate_safe_zones

        events = fetch_and_clean_data()
        insert_events(events)
        calculate_safe_zones()
        return {"status": "ok", "events_fetched": len(events)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Hydration failed: {e}")


# ---------------------------------------------------------------------------
# Routing endpoint
# ---------------------------------------------------------------------------
from routing import RouteRequest, calculate_safe_route


@app.post("/api/route", summary="Calculate safe evacuation route from a given coordinate")
def get_safe_route(req: RouteRequest, db: Session = Depends(get_db)):
    route_data = calculate_safe_route(req.start_lat, req.start_lon, db)
    return route_data


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health", summary="Health check")
def health():
    return {"status": "ok"}
