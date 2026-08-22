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

**Goal:** The core physics-inspired simulation pipeline runs server-side.
**Read first:** `.agents/simulation.md`

### Runoff Model (backend/main.py)
- [ ] **3.1** Add function `calculate_runoff(rainfall_mm_hr: float, area_m2: float, runoff_coeff: float = 0.80) -> float` that returns runoff in m³/hr.
  - Formula: `Q = C × I × A` where I is converted from mm/hr to m/hr
  - Add `assert` self-check: `assert abs(calculate_runoff(80, 10000, 0.80) - 640.0) < 1.0`
- [ ] **3.2** Add function `build_drainage_graph(drainage_nodes, drainage_edges) -> nx.DiGraph` using NetworkX.
  - Each edge gets `capacity_m3_hr` attribute
  - Each node gets `elevation_m`, `capacity_m3_hr`, `inflow_m3_hr=0`, `overflow_m3_hr=0` attributes
- [ ] **3.3** Add function `simulate_drainage(graph, total_inflow_m3_hr) -> dict` that:
  - Distributes inflow to nodes proportional to their catchment area (use proximity to roads as proxy)
  - Calculates `utilization_ratio = inflow / capacity` for each node and edge
  - Sets `overflow_m3_hr = max(0, inflow - capacity)` for each node
  - Returns updated node states
- [ ] **3.4** Add function `calculate_flood_depth(road, nearby_nodes, terrain_factor) -> float` that returns `flood_depth_cm`:
  - Sum overflow from drainage nodes within 100m of road
  - Apply terrain factor (lower elevation = more accumulation)
  - `# ponytail: linear accumulation model, use 2D surface routing when real DEM available`
  - Formula: `depth_cm = (total_overflow_m3_hr / road_length_m) * terrain_factor * 10`
- [ ] **3.5** Add function `classify_risk(depth_cm: float) -> str` — single centralized function:
  - `< 5 cm` → `"LOW"`
  - `5–15 cm` → `"MEDIUM"`
  - `15–30 cm` → `"HIGH"`
  - `> 30 cm` → `"CRITICAL"`
  - Add `assert` self-check at module level

### Simulate Endpoint
- [ ] **3.6** Add `POST /simulate` with Pydantic request model `SimulateRequest(rainfall_mm_hr: float, duration_hours: float, forecast_horizon_hours: float)`.
- [ ] **3.7** The endpoint runs the full pipeline: runoff → drainage → overflow → flood depth → risk per road.
- [ ] **3.8** Response includes: `scenario`, `roads` (with `flood_depth_cm` and `risk_level` per road), `drainage_nodes` (with `utilization_ratio`, `overflow_m3_hr`, `status`), `drainage_edges`, `summary` (max depth, flooded road count, overloaded nodes, affected area estimate), `time_series` (list of `{minute, rainfall_mm_hr, max_depth_cm}` at 0, 60, 120, 180 min).
- [ ] **3.9** Verify determinism: same inputs = same outputs. Run: `curl -X POST http://localhost:8000/simulate -H "Content-Type: application/json" -d '{"rainfall_mm_hr":80,"duration_hours":1,"forecast_horizon_hours":1}'` twice. Results must be identical.
- [ ] **3.10** Write `backend/tests/test_simulation.py` with plain assert tests for:
  - `calculate_runoff` at 20, 50, 80, 120 mm/hr
  - `classify_risk` at 0, 5, 15, 30, 50 cm
  - Monotonicity: 120 mm/hr produces higher max depth than 20 mm/hr

**Phase 3 complete when:** `POST /simulate` returns deterministic flood depths and risks for all 4 scenarios.

---

## PHASE 4 — Flood Visualization (Target: Risk overlay visible on map)

**Goal:** Map updates after simulation to show flood risk by road color.
**Read first:** Nothing new — just code.

- [ ] **4.1** Add a "Run Simulation" button and rainfall slider (0–150 mm/hr) to the left sidebar in `App.tsx`.
- [ ] **4.2** Add quick preset buttons: 20 / 50 / 80 / 120 mm/hr.
- [ ] **4.3** On button click, POST to `/simulate` and store the response in React state.
- [ ] **4.4** Update `Map.tsx` to color roads based on `risk_level`: green=LOW, yellow=MEDIUM, orange=HIGH, red=CRITICAL.
- [ ] **4.5** Update drainage node markers: gray=NORMAL, yellow=WARNING, orange=HIGH, red=OVER_CAPACITY.
- [ ] **4.6** Add a right info panel in `App.tsx` showing simulation summary stats (max depth, flooded roads, overloaded nodes).
- [ ] **4.7** Add a risk legend to the map (fixed position, bottom right).
- [ ] **4.8** Add "Simulating..." loading state while fetch is in progress.

**Phase 4 complete when:** Clicking "Run Simulation" at 80 mm/hr shows red roads and orange/red drainage nodes on the map.

---

## PHASE 5 — Road Inspector (Target: Click a road → see flood details)

- [ ] **5.1** Add `GET /roads/{road_id}` endpoint returning full road detail: name, flood_depth_cm, risk_level, time_to_peak_min, nearest_drainage_node_id, drainage_status, recommended_action.
- [ ] **5.2** In `Map.tsx`, add click handler on road Polylines.
- [ ] **5.3** On road click, fetch `/roads/{road_id}` and display the result in a popup or side panel.
- [ ] **5.4** Display: Road ID, Flood Depth, Risk Level, Time to Peak, Nearest Drainage Node, Drainage Condition, Recommended Action.
- [ ] **5.5** Add click handler on drainage nodes. Display: Node ID, Type, Capacity, Current Inflow, Utilization %, Status.

**Phase 5 complete when:** Clicking any road shows its flood details. Clicking any drainage node shows its state.

---

## PHASE 6 — Routing Engine (Target: Fastest vs flood-safe route comparison)

**Goal:** User picks source + destination, system finds two routes.
**Read first:** Nothing new — use the NetworkX graph already built.

- [ ] **6.1** Add `POST /route` with Pydantic model `RouteRequest(source_road_id: str, destination_road_id: str, flood_penalty_weight: float = 10.0)`.
- [ ] **6.2** Build a road graph in `main.py` using NetworkX with road segments as edges:
  - `base_cost = travel_time_min` (distance_m / 500 m/min walking speed as floor)
  - `flood_cost = base_cost + (penalty_weight × depth_factor)` where `depth_factor` scales 0→1 with risk level
  - CRITICAL roads: effectively blocked (cost = 9999)
- [ ] **6.3** Fastest route: Dijkstra on `base_cost`.
- [ ] **6.4** Safe route: Dijkstra on `flood_cost`.
- [ ] **6.5** Response: `fastest_route` (road_ids, distance_m, eta_min, max_risk), `safest_route` (same), `comparison` (difference in distance and time), `explanation` (a plain English string: "The fastest route crosses N HIGH-risk segments with depths of X–Y cm. The safe route is Z km longer but stays below 5 cm.").
- [ ] **6.6** Add source/destination pickers to the bottom panel in `App.tsx` (use road ID dropdowns for MVP).
- [ ] **6.7** Render both routes on the map simultaneously (fastest = blue, safe = green).
- [ ] **6.8** Display the route comparison table and explanation string below the map.

**Phase 6 complete when:** User picks two roads, sees two routes on map, sees the explanation.

---

## PHASE 7 — Demo Mode + Polish (Target: One-click demo works)

- [ ] **7.1** Add "Demo Mode" buttons: LIGHT RAIN / HEAVY RAIN / EXTREME RAIN. Each auto-fills inputs and runs simulation.
- [ ] **7.2** Add forecast horizon selector (0 / 1 / 2 / 3 hours) to left panel.
- [ ] **7.3** Wire time_series data to a small timeline bar below the map showing max depth over time.
- [ ] **7.4** Add "PROTOTYPE SIMULATION MODE" badge in the top bar.
- [ ] **7.5** Add error state: if backend is unreachable, show "Backend offline — start uvicorn" message.
- [ ] **7.6** Run all backend tests: `python -m pytest backend/tests/ -v`. All must pass.
- [ ] **7.7** Do a full dry run of `docs/demo.md` sequence. Every step must work without code changes.

**Phase 7 complete when:** The SIH demo sequence in `demo.md` works end to end without manual intervention.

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
