# DisasterOps — Disaster Response & Relief Analytics Dashboard

A full-stack web application with a **command-centre aesthetic** for visualising live earthquake data, calculating optimal safe zones, and routing users along disaster-avoiding evacuation paths.

## Features

- **Live Data Ingestion** — Python pipeline fetches real-time earthquake data from the USGS API.
- **Data Cleaning** — Filters minor seismic activity (magnitude < 3.0) and normalises timestamps.
- **Safe Zone Calculation** — Generates localised shelters (within 1–2 km) around active events using geometric offsets.
- **Relational Storage** — SQLite (dev) or PostgreSQL (production) via SQLAlchemy.
- **REST API** — High-performance FastAPI backend with automatic OpenAPI docs.
- **Interactive Dashboard** — React (Vite) frontend with a dark-themed `react-leaflet` map, severity charts powered by Recharts, and click-to-route evacuation paths.
- **Protected Hydration Endpoint** — `POST /api/hydrate` lets you refresh data on demand without tying it to server startup.

## Architecture

| Layer | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, SQLAlchemy |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Frontend | React 19, Vite, Tailwind CSS |
| Maps | Leaflet.js via react-leaflet |
| Charts | Recharts |
| Routing | OSRM (demo / self-hosted) |

---

## Local Development Setup

### Prerequisites

- Python 3.11+
- Node.js 18+

### 1. Backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate    # macOS / Linux

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment variables
cp .env.example .env
# Edit .env — leave DATABASE_URL blank to use local SQLite

# Populate the database with live USGS data
python fetch_data.py
python calculate_zones.py

# Start the API server
uvicorn main:app --reload
```

API available at <http://localhost:8000> · Swagger docs at <http://localhost:8000/docs>

### 2. Frontend

```bash
cd frontend

# Install dependencies
npm install

# Copy environment template (no changes needed for local dev)
cp .env.example .env

# Start the dev server
npm run dev
```

Open <http://localhost:5173> in your browser.

> **Note:** The Vite dev server proxies all `/api` requests to `http://localhost:8000` automatically, so you do not need to configure `VITE_API_URL` locally.

---

## Production Deployment

### Environment Variables

#### Backend (`backend/.env`)

| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection string | SQLite (local file) |
| `FRONTEND_URL` | Comma-separated allowed CORS origins | `http://localhost:5173` |
| `HYDRATE_SECRET` | Secret token for `POST /api/hydrate` | *(none — endpoint is unprotected)* |

#### Frontend (`frontend/.env`)

| Variable | Description |
|---|---|
| `VITE_API_URL` | Base URL of the deployed FastAPI backend |

### Deploying the Backend (Render / Railway / Heroku)

1. Set the environment variables listed above in your hosting dashboard.
2. Set the **Start Command** to:
   ```
   uvicorn main:app --host 0.0.0.0 --port $PORT
   ```
   (The `Procfile` handles this automatically for Heroku/Render.)
3. After deployment, trigger the first data fetch by calling:
   ```bash
   curl -X POST https://your-backend.onrender.com/api/hydrate \
        -H "X-Hydrate-Secret: <your HYDRATE_SECRET>"
   ```
4. Set up a **cron job** (e.g. Render Cron, GitHub Actions scheduled workflow, or EasyCron) to call `/api/hydrate` periodically to keep data fresh.

### Deploying the Frontend (Vercel / Netlify)

1. Set `VITE_API_URL` to your backend URL.
2. Set the **Build Command** to `npm run build` and **Publish Directory** to `dist`.

### ⚠️ Routing in Production

The evacuation routing feature uses the **public OSRM demo server** (`router.project-osrm.org`), which is intended for **development and testing only**. For production:

- [Host your own OSRM instance](https://hub.docker.com/r/osrm/osrm-backend) (recommended), or
- Integrate a commercial routing API such as [Mapbox Directions](https://docs.mapbox.com/api/navigation/directions/) or [Google Routes](https://developers.google.com/maps/documentation/routes).

---

## Usage

- Red circle markers represent earthquakes; radius is proportional to magnitude. Click for details.
- Green markers and polygons represent calculated safe zones.
- **Click anywhere on the map** to calculate a safe evacuation route to the nearest shelter.
- The sidebar displays live alert counts and a severity breakdown chart.

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/events` | List all seismic events |
| `GET` | `/api/safe-zones` | List all calculated safe zones |
| `GET` | `/api/stats` | Aggregated severity statistics |
| `POST` | `/api/route` | Calculate evacuation route from a lat/lon |
| `POST` | `/api/hydrate` | Fetch live USGS data (requires `X-Hydrate-Secret` header) |
| `GET` | `/health` | Health check |
