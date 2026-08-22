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

**Catchment area:** Each drainage node owns a Voronoi-like service area.
For MVP, assume each of 15 nodes serves equal share of total pilot area (~400m × 400m = 160,000 m²).
Area per node = 160,000 / 15 ≈ 10,667 m².

**Example calculation (80 mm/hr):**
```
I = 80 mm/hr ÷ 1000 = 0.08 m/hr
Q_per_node = 0.80 × 0.08 × 10667 = 682.7 m³/hr
```

---

## Step 3: Drainage Capacity (Manning's Approximation)

Manning's pipe flow formula (approximate, for circular pipe flowing full):

`Q_capacity = (1/n) × A_pipe × R^(2/3) × S^(1/2)`

Variables:
- `n` = roughness coefficient (0.013 for concrete, 0.015 for brick)
- `A_pipe` = cross-sectional area = π × (D/2)² (m²)
- `R` = hydraulic radius ≈ D/4 for full circular pipe (m)
- `S` = slope (m/m)

MVP synthetic values per edge:
- `diameter_m`: 0.3–0.8 m
- `slope`: 0.001–0.005
- `n`: 0.013

`# ponytail: Manning's is an approximation for full-pipe conditions. Real drainage is partially full. Use SWMM for production.`

**Utilization ratio:**
```
utilization_ratio = inflow_m3_hr / capacity_m3_hr
```

Status thresholds:
- `< 0.70` → NORMAL
- `0.70–0.90` → WARNING
- `0.90–1.00` → HIGH_UTILIZATION
- `> 1.00` → OVER_CAPACITY

---

## Step 4: Overflow Calculation

```python
if inflow <= capacity:
    overflow = 0
else:
    overflow = inflow - capacity  # m³/hr
```

No negative overflow. Overflow is surface water that the pipe cannot absorb.

---

## Step 5: Surface Water Accumulation

`# ponytail: no 2D Navier-Stokes. Linear accumulation from nearby overflow.`

For each road segment:
1. Find all drainage nodes within 100m.
2. Sum their `overflow_m3_hr`.
3. Apply terrain factor: lower elevation = higher accumulation.
   - `terrain_factor = 1.0 + (max_elevation - road_elevation) / max_elevation`
4. `flood_depth_cm = (total_overflow / road_length_m) × terrain_factor × 10`

This is a gross simplification. It produces spatially varying depths without a 2D solver.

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
