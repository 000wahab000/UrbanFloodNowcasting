# Architecture — Urban Flood Nowcasting System

## System Overview

This is a two-process application: a Python FastAPI backend and a React frontend.
They communicate over HTTP. No database. No auth. No cloud services.

```
Browser (React + Leaflet)
        ↕ HTTP (localhost:8000)
FastAPI Backend (main.py)
        ↕ in-process
NetworkX Graph + NumPy math
```

## The Causal Chain (This Is The Whole Point)

```
User Input: rainfall_mm_hr, forecast_horizon_hours
        ↓
Model Domain Filtering      → Synthetic Kurla Catchment (~0.75 km², 15 nodes)
        ↓
calculate_runoff()          → Q = C × I × A_domain  (m³/hr)
```

> **Note on Model Domain Scope**:
> "The 7.33 km² map is a geographic visualization extent. The prototype hydraulically simulates only a smaller synthetic catchment (~0.75 km²) represented by the available drainage and road network."
        ↓
build_drainage_graph()      → NetworkX DiGraph of nodes + edges
        ↓
simulate_drainage()         → inflow vs capacity per node
        ↓
overflow = inflow - capacity (if inflow > capacity, else 0)
        ↓
calculate_flood_depth()     → depth_cm per road segment
        ↓
classify_risk()             → LOW / MEDIUM / HIGH / CRITICAL
        ↓
POST /route                 → fastest path vs flood-penalized path
        ↓
Frontend renders map overlay + route comparison
```

## Backend: main.py Structure

All backend logic lives in `backend/main.py` until it earns being split.
Order of functions within the file:

1. Imports + app setup + CORS
2. Pydantic request/response models
3. Synthetic pilot area data (`build_synthetic_pilot_area()`)
4. Math functions (`calculate_runoff`, `calculate_flood_depth`, `classify_risk`)
5. Graph functions (`build_drainage_graph`, `simulate_drainage`)
6. Routing functions (`build_road_graph`, `find_routes`)
7. API endpoints (`/health`, `/roads`, `/drainage`, `/scenarios`, `/simulate`, `/route`, `/roads/{id}`, `/drainage/nodes/{id}`)
8. Self-checks (`if __name__ == "__main__"`)

## Frontend: App.tsx Structure

All frontend logic lives in `frontend/src/App.tsx` and `Map.tsx` until it earns being split.

`App.tsx` owns:
- Global state (simulation results, selected road, routes, loading)
- Left sidebar: rainfall slider, presets, scenario picker, Run button
- Right panel: system stats, selected road info
- Bottom panel: route picker, route comparison table
- API calls (`fetch` from useEffect or event handlers)

`Map.tsx` owns:
- Leaflet MapContainer
- Road Polylines (colored by risk)
- Drainage node CircleMarkers
- Drainage edge Polylines
- Route Polylines (fastest=blue, safe=green)
- Click handlers → calls parent callbacks

## Data Flow

```
App.tsx state:
  rainfallMmHr: number
  forecastHours: number
  simResult: SimulationResult | null
  selectedRoad: RoadDetail | null
  routes: RouteResult | null
  loading: boolean

Map.tsx props:
  roads: RoadFeature[]
  drainageNodes: DrainageNode[]
  drainageEdges: DrainageEdge[]
  simResult: SimulationResult | null
  routes: RouteResult | null
  onRoadClick: (roadId: string) => void
  onNodeClick: (nodeId: string) => void
```

## Synthetic Pilot Area

- Location: Mumbai Kurla district (lat 19.05–19.09, lon 72.85–72.89)
- Roads: 20 segments in a grid pattern (~500m each)
- Drainage nodes: 15 (manholes at intersections, inlets along roads, 2 outfalls at south edge)
- Drainage edges: 20 directed (flow generally south toward outfalls)
- Elevation: synthetic linear gradient, north=12m, south=5m
- High-risk zone: low-elevation intersection at lat 19.06, lon 72.87 (nodes M-08, M-09)

## Port Assignments

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`

## Environment

No `.env` file needed for MVP. No secrets. No API keys.
If adding a real rainfall data source later, use a `.env` file and `python-dotenv`.
