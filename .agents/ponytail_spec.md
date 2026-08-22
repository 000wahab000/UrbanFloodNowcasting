# Urban Flood Nowcasting System (Ponytail Edition)

## Ponytail Audit
- `delete:` All backend subdirectories (`api/`, `models/`, `services/`, `simulation/`, `routing/`, `gis/`). Replacement: one `main.py` until we hit 500 lines.
- `delete:` All frontend subdirectories (`components/`, `map/`, `panels/`, `services/`, `hooks/`, `utils/`). Replacement: `App.tsx` and `Map.tsx`.
- `yagni:` Abstract data providers (`TerrainProvider`, `RainfallProvider`). Replacement: hardcoded synthetic dictionaries or simple functions for the MVP.
- `shrink:` 11-step simulation pipeline. Replacement: one `simulate(rainfall_mm, horizon)` function using `networkx`.
- `shrink:` 23 development phases. Replacement: 3 phases (Scaffold, Map + Graph, API integration).

## Core Rules
1. **No boilerplate**. We aren't building a DB or login system.
2. **One deterministic math pass**. Runoff -> capacity -> overflow -> risk.
3. **No ML**. Physics and graph logic only.

## Tech Stack
- Frontend: React + Vite + Leaflet (Keep to `App.tsx`)
- Backend: FastAPI + NetworkX (Keep to `main.py`)
- *Note: If we weren't forced to use React/FastAPI, this whole thing could be a single Streamlit script.*

## Required Endpoints (in main.py)
- `GET /health`
- `GET /roads`
- `GET /drainage`
- `POST /simulate` (returns time series max depth)
- `POST /route` (shortest path vs flood penalty path)

## The Ladder to Done
1. **Scaffold**: `npm create vite@latest frontend` and `pip install fastapi uvicorn networkx pydantic`.
2. **Backend Engine**: Build the synthetic graph, the basic math, and expose the 5 endpoints.
3. **Frontend Dashboard**: One Leaflet map, a slider for rainfall, and basic UI state.
