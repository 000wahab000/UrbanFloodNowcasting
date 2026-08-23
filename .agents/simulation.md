# Simulation — Math, Assumptions, and Units

## IMPORTANT: This Is A Prototype

This is NOT a production-grade hydrodynamic simulation.
Do NOT claim it is. The UI must show "PROTOTYPE SIMULATION MODE" at all times.
Every approximation in this file is documented intentionally.

---

## Step 1: Rainfall Input

Unit: mm/hr
Range: 0–150 mm/hr
Source: User input (synthetic/replayed scenarios)

---

## Step 2: Runoff Calculation (Rational Method Approximation)

Formula: `Q = C × I × A`

Variables:
- `Q` = runoff (m³/hr)
- `C` = runoff coefficient (dimensionless, 0–1)
- `I` = rainfall intensity (MUST convert mm/hr → m/hr by dividing by 1000)
- `A` = catchment area per drainage node (m²)

**Runoff coefficients by surface type (approximate — not city-specific):**
| Surface | Coefficient |
|---------|------------|
| Impervious (concrete/road) | 0.85–0.95 |
| Mixed urban | 0.65–0.85 |
| Permeable (parks/soil) | 0.20–0.50 |

MVP uses `C = 0.80` for all areas (mixed urban assumption).
`# ponytail: uniform C=0.80, use land-cover GIS when available`

**Map Extent vs Simulation Domain Separation:**
- `MAP_EXTENT`: 7,333,459.2 m² (~7.33 km², GIS bounding box lat 19.050–19.082, lon 72.860–72.880) — used strictly for visual GIS map context.
- `MODEL_DOMAIN`: 750,000.0 m² (~0.75 km², Synthetic Kurla Prototype Catchment) — the actual sub-catchment hydraulically served by the 15-node drainage network.
- `NODE_COUNT` = 15 nodes.
- `CATCHMENT_AREA_M2_PER_NODE` = 750,000.0 / 15 = 50,000.0 m² per node.

"The 7.33 km² map is a geographic visualization extent. The prototype hydraulically simulates only a smaller synthetic catchment (~0.75 km²) represented by the available drainage and road network."

---

## Step 3: Flow Propagation & Drainage Capacity (P0-3 Fix)

Flow is propagated downstream along the directed acyclic pipe graph (DAG) in topological order.

For each node:
1. `total_inflow_m3_hr = direct_runoff_m3_hr + upstream_inflow_m3_hr`
2. `available_capacity_m3_hr = sum(Manning_capacity of outgoing pipe edges)`
3. If node is an `outfall`:
   - Outflow discharged from system = `min(total_inflow, outfall_design_capacity)`
   - Overflow = `max(0, total_inflow - outfall_design_capacity)`
4. Else:
   - Transferred downstream outflow = `min(total_inflow, available_capacity)`
   - `overflow_m3_hr = max(0, total_inflow - available_capacity)`
   - Transferred outflow is allocated proportionally to outgoing edges based on their Manning capacities.

---

## Step 4: Conservative Surface Overflow Allocation (P0-4 Fix)

Node overflow is allocated to the 3 nearest road midpoints using **normalized inverse-distance weighting**:
```python
w_i = 1.0 / max(distance_m_i, 1.0)
normalized_w_i = w_i / sum(w)
allocated_flow_m3_hr = node_overflow_m3_hr * normalized_w_i
```
This guarantees exact mass conservation ($\sum \text{allocated\_flow} = \text{node\_overflow}$).

---

## Step 5: Dimensional Flood Depth Calculation (P0-2 Fix)

Formula:
```python
surface_water_volume_m3 = contributing_overflow_m3_hr * SIMULATION_DURATION_HR
effective_surface_area_m2 = road_length_m * EFFECTIVE_ROAD_WIDTH_M  # Prototype width assumption = 10.0 m
base_depth_m = surface_water_volume_m3 / effective_surface_area_m2
flood_depth_m = base_depth_m * terrain_pooling_factor
flood_depth_cm = flood_depth_m * 100.0
```
Units: $\frac{\text{m}^3}{\text{m}^2} = \text{m} \rightarrow \text{cm}$. Dimensionally valid.

---

## Step 6: Risk Classification (SINGLE FUNCTION — Do Not Duplicate)

Function: `classify_risk(depth_cm: float) -> str`

```python
def classify_risk(depth_cm: float) -> str:
    if depth_cm < 5:    return "LOW"
    if depth_cm < 15:   return "MEDIUM"
    if depth_cm < 30:   return "HIGH"
    return "CRITICAL"
```

**Thresholds are configurable** — they are defined as constants at the top of `main.py`, not hardcoded inside classify_risk. Example:
```python
RISK_THRESHOLDS = {"LOW": 5, "MEDIUM": 15, "HIGH": 30}
```

---

## Step 7: Time Series (Forecast Horizon)

For a 3-hour forecast, simulate at t=0, 60, 120, 180 min with a rainfall profile:

| Hour | Rainfall (example heavy scenario) |
|------|----------------------------------|
| 0    | 40 mm/hr                         |
| 1    | 80 mm/hr (peak)                  |
| 2    | 100 mm/hr (extended peak)        |
| 3    | 60 mm/hr (tapering)              |

This is NOT a meteorological forecast. It is a predefined scenario envelope.
Label it clearly in the UI as "Simulated Rainfall Scenario."

---

## Step 8: Routing Penalty

For road graph edges:
```python
FLOOD_PENALTY = {"LOW": 0, "MEDIUM": 5, "HIGH": 20, "CRITICAL": 9999}

flood_cost = base_travel_time + FLOOD_PENALTY[risk_level]
```

CRITICAL roads are treated as effectively impassable (cost 9999).
Fastest route: Dijkstra on `base_travel_time`.
Safe route: Dijkstra on `flood_cost`.

---

## Assumptions Summary

| Assumption | Value Used | Real-World Alternative |
|-----------|-----------|----------------------|
| Runoff coefficient | 0.80 (uniform) | Land-cover GIS map |
| Catchment area per node | 10,667 m² (equal split) | Voronoi from drainage network |
| Manning's n | 0.013 | Field survey |
| Surface accumulation | Linear approximation | 2D SWMM or HEC-RAS |
| Elevation | Synthetic linear gradient | SRTM or LiDAR DEM |
| Rainfall forecast | Predefined scenarios | IMD Doppler radar nowcast |
| Road speed | 500 m/min (walking) | OSM speed limits |
