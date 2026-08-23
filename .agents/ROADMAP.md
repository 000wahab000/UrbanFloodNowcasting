# ROADMAP.md — Urban Flood Nowcasting Build Order
# This file is the single source of truth for what to build and in what order.
# A lower-intelligence model MUST read this before touching any code.
# Mark tasks [x] when done. Do NOT skip ahead.

---

## HOW TO USE THIS FILE

1. Find the first Phase that has unchecked tasks `[ ]`.
2. Read the referenced doc for that phase before starting.
3. Complete tasks IN ORDER — each task unblocks the next.
4. After EACH task: run the verification step listed.
5. Only move to the next Phase when ALL tasks in current Phase are `[x]`.

---

## PHASE 1 — Scaffold (Target: Both servers run, map loads)

**Goal:** Empty shell that proves the stack works end to end.
**Read first:** `AGENTS.md` (already done if you're here)

### Backend
- [x] **1.1** Create `backend/requirements.txt` with: `fastapi uvicorn[standard] pydantic networkx numpy shapely geopandas`
- [x] **1.2** Create `backend/main.py` with FastAPI app, CORS enabled for `http://localhost:5173`, and `GET /health` returning `{"status": "ok", "version": "0.1.0"}`
- [x] **1.3** Run `uvicorn main:app --reload` from `backend/`. Verify `http://localhost:8000/health` returns 200.

### Frontend
- [x] **1.4** Run `npm create vite@latest frontend -- --template react-ts` from the repo root.
- [x] **1.5** `cd frontend && npm install`
- [x] **1.6** Install map + styling deps: `npm install leaflet react-leaflet @types/leaflet tailwindcss autoprefixer postcss`
- [x] **1.7** Init Tailwind: `npx tailwindcss init -p`. Update `tailwind.config.js` content to `["./src/**/*.{ts,tsx}"]`.
- [x] **1.8** Add `@tailwind base/components/utilities` to `src/index.css`.
- [x] **1.9** Replace `src/App.tsx` with a dark sidebar + map placeholder layout (no Leaflet yet, just a div with a gray background and the title "Urban Flood Nowcasting").
- [x] **1.10** Run `npm run dev`. Verify the dashboard shell loads at `http://localhost:5173`.

**Phase 1 complete when:** Both servers run simultaneously with no errors.


---

## PHASE 2 — Synthetic Data + Map (Target: Roads and drainage visible on map)

**Goal:** Leaflet map shows synthetic roads and drainage nodes/edges.
**Read first:** `.agents/architecture.md`

### Synthetic Data
- [x] **2.1** In `backend/main.py`, add a function `build_synthetic_pilot_area()` that returns a Python dict with:
  - `roads`: list of 20 road features (GeoJSON LineString with properties: `id`, `name`, `length_m`, `elevation_avg_m`)
  - `drainage_nodes`: list of 15 nodes (`id`, `lat`, `lon`, `elevation_m`, `capacity_m3_hr`, `type`: `manhole|inlet|outfall`)
  - `drainage_edges`: list of 20 directed edges (`id`, `from_node`, `to_node`, `length_m`, `diameter_m`, `slope`, `capacity_m3_hr`)
  - Area centered on Mumbai Kurla: approx lat 19.07, lon 72.87
  - Use a grid-like road pattern with a few diagonal shortcuts
  - Place drainage nodes at road intersections and low-elevation points
  - `# ponytail: elevation is synthetic linear gradient N→S, use real DEM when available`
- [x] **2.2** Add `GET /roads` endpoint returning `build_synthetic_pilot_area()["roads"]` as GeoJSON FeatureCollection.
- [x] **2.3** Add `GET /drainage` endpoint returning both `drainage_nodes` and `drainage_edges`.
- [x] **2.4** Verify both endpoints return valid JSON with `curl http://localhost:8000/roads` and `curl http://localhost:8000/drainage`.

### Leaflet Map
- [x] **2.5** Create `frontend/src/Map.tsx` with a React-Leaflet `MapContainer` centered on (19.07, 72.87), zoom 15, using OpenStreetMap tiles.
- [x] **2.6** Fetch `/roads` from backend on mount. Render each road as a `Polyline` with color based on risk level (default gray for no-risk).
- [x] **2.7** Fetch `/drainage` from backend on mount. Render drainage nodes as `CircleMarker` (blue = normal, red = overloaded). Render drainage edges as thin dashed `Polyline`.
- [x] **2.8** Add a `GET /scenarios` endpoint in `backend/main.py` returning the 4 preset scenarios: `light (20 mm/hr)`, `moderate (50 mm/hr)`, `heavy (80 mm/hr)`, `extreme (120 mm/hr)`.
- [x] **2.9** Verify map loads with roads and drainage visible.

**Phase 2 complete when:** Map shows roads (gray lines), drainage nodes (circles), and drainage edges (dashed lines).


---

## PHASE 3 — Flood Simulation Engine (Target: POST /simulate returns flood depths)

- [x] **3.1** Rational Method runoff model in `backend/main.py`.
- [x] **3.2** Drainage graph representation.
- [x] **3.3** Manning's capacity & pipe utilization.
- [x] **3.4** Surface water accumulation per road.
- [x] **3.5** Centralized `classify_risk` function.
- [x] **3.6** - **3.9** `POST /simulate` endpoint returning deterministic flood depths and risks.

---

## PHASE 4 — Flood Visualization (Target: Risk overlay visible on map)

- [x] **4.1** Rainfall slider & quick presets in `App.tsx`.
- [x] **4.2** Interactive simulation trigger.
- [x] **4.3** Color-coded risk polylines (Green/Yellow/Orange/Red).
- [x] **4.4** Depth callout markers (e.g. `0.45 m`).
- [x] **4.5** Risk legend overlay.

---

## PHASE 5 — Road Inspector (Target: Click a road → see flood details)

- [x] **5.1** `GET /roads/{road_id}` endpoint.
- [x] **5.2** Interactive road & node popups/tooltips.

---

## PHASE 6 — Routing Engine (Target: Fastest vs flood-safe route comparison)

- [x] **6.1** `POST /route` Dijkstra routing endpoint.
- [x] **6.2** Safe route planner panel & comparison table.
- [x] **6.3** Route polyline map overlays.

---

## PHASE 7 — Demo Mode + Polish (Target: One-click demo works)

- [x] **7.1** Presets (20, 50, 80, 120 mm/hr).
- [x] **7.2** Full dashboard matching vision layout.


---

## COMPLETION CHECKLIST (from the original spec)

Copy this into your progress tracking:

```
[ ] Frontend launches
[ ] Backend launches
[ ] Map loads
[ ] Roads display
[ ] Drainage nodes display
[ ] Drainage edges display
[ ] Rainfall can be configured
[ ] Simulation executes
[ ] Runoff is calculated
[ ] Drainage capacity is calculated
[ ] Overloaded nodes are identified
[ ] Overflow is calculated
[ ] Street/road flood depth is generated
[ ] Flood risk is classified
[ ] Risk is visualized on the map
[ ] Clicking a road shows its flood details
[ ] Forecast horizon up to 3 hours is supported
[ ] Road graph exists
[ ] Fastest route works
[ ] Flood-aware route works
[ ] Route comparison works
[ ] Safe route explanation is displayed
[ ] Different rainfall scenarios produce different results
[ ] Same inputs produce deterministic results
[ ] Backend unit tests pass
[ ] README exists
[ ] Simulation assumptions are documented
[ ] Synthetic/mock data is clearly labeled
```
