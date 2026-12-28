# Neernetra — Urban Flood Nowcasting System (SIH 2026 Prototype)

**Live Demo:** https://000wahab000.github.io/UrbanFloodNowcasting/  
Static GitHub Pages demo. The dashboard replays cached Kurla simulation snapshots instead of a live FastAPI hydraulic run.

## Model Domain Disclaimer
> **The 7.33 km² map is a geographic visualization extent. The prototype hydraulically simulates only a smaller synthetic catchment (~0.75 km²) represented by the available drainage and road network.**

---

## Dataset Classification (Rule 12.1 Compliance)
- **Map Extent**: `OPEN_DATA` (OpenStreetMap background tiling)
- **Drainage Pipe Network**: `SYNTHETIC` (15 nodes, 20 Manning circular pipe edges)
- **Road Network Geometry**: `SYNTHETIC` (20 road segments categorized into Arterial, Collector, Local)
- **Surface Elevation**: `SYNTHETIC` (Synthetic terrain elevation profile 4.5m – 12.0m)
- **Rainfall Inputs**: `SYNTHETIC` / Scenario Presets (10–120 mm/hr)
- **Surface Storage**: `SYNTHETIC` (Explicit road pavement dimensions + synthetic low-point storage cells)
- **Population Exposure**: `ESTIMATED` / Heuristic

---

## Core Hydraulic Mechanics
1. **Rational Method Direct Runoff**: $Q = C \times I \times A_{\text{domain}}$, where $A_{\text{domain}} = 0.75\text{ km}^2$ ($750,000\text{ m}^2$).
2. **Topological Flow Propagation**: DAG topological sort constrained downstream by Manning pipe capacities.
3. **Mass Balance Conservation**: Zero unaccounted mass ($\Delta = 0.0000\text{ m}^3/\text{hr}$).
4. **Deterministic Dijkstra Routing**: Risk-penalized shortest path calculation.

---

## Running Locally

### Backend (Python FastAPI)
```bash
cd backend
python -m uvicorn main:app --reload
```

### Frontend (React + Vite)
```bash
cd frontend
npm run dev
```

### Physical Regression Test Suite
```bash
python -m unittest backend/tests/test_physics.py
```