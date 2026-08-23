# Demo Flow — SIH 2026 Presentation Script

## MANDATORY: Before the Demo

- Both servers must be running: `uvicorn main:app --reload` and `npm run dev`
- Open `http://localhost:5173` in Chrome/Edge (fullscreen)
- Map must load centered on Mumbai Kurla synthetic area
- "PROTOTYPE SIMULATION MODE" badge must be visible in the top bar

---

## The 11-Step Demo Sequence

This sequence must work WITHOUT any code changes. Test it before the presentation.

### STEP 1 — Open the dashboard

Show: Dark GIS dashboard. Map loaded. Drainage nodes and roads visible. No flood overlay yet.
Say: "This is our Urban Flood Nowcasting dashboard. The map shows our pilot area in Mumbai Kurla with road network and underground drainage infrastructure."

### STEP 2 — Point to the drainage network

Click on a drainage node (blue circle).
Show: Node popup — ID, type (manhole/inlet), capacity (m³/hr), current status: NORMAL.
Say: "These are drainage manholes and inlets. Right now, with no rainfall, all nodes are at normal capacity."

### STEP 3 — Set rainfall input

Action: Move slider to 80 mm/hr OR click "HEAVY RAIN" preset button.
Show: Slider at 80. Forecast horizon at 1 hour.
Say: "We're simulating 80 mm/hr — equivalent to a heavy monsoon event — over a 1-hour window."

### STEP 4 — Run simulation

Action: Click "RUN SIMULATION".
Show: "Simulating..." loading state for ~1 second. Then results appear.
Say: "Our physics-based simulation runs the full pipeline: rainfall → runoff → drainage loading → overflow → street flooding."

### STEP 5 — Show drainage status

Show: Several drainage nodes turn orange (HIGH UTILIZATION) or red (OVER CAPACITY).
Show: Right panel — "Overloaded nodes: 4" stat.
Say: "The drainage network is now over capacity in multiple locations. This overflow becomes surface water."

### STEP 6 — Show flood overlay

Show: Roads colored: green (LOW), yellow (MEDIUM), orange (HIGH), red (CRITICAL).
Show: "Max predicted depth: 34 cm" in the right panel.
Say: "Our model translates that overflow into predicted flood depths on every road segment."

### STEP 7 — Click a HIGH-risk road

Action: Click a red/orange road near the low-elevation zone.
Show: Road popup —

- Road: Pilot Road 12
- Flood Depth: 34 cm
- Risk: HIGH
- Time to Peak: 72 min
- Nearest Node: M-08
- Drainage: OVER CAPACITY
- Action: AVOID during forecast window
  Say: "This road has a predicted 34 cm flood depth, reaching peak in 72 minutes. The nearest drainage node is running at 130% capacity."

### STEP 8 — Open routing panel

Show: Bottom panel with source/destination dropdowns.
Action: Select source = "Pilot Road 03" (north, low risk), destination = "Pilot Road 18" (south, near flood zone).
Say: "Now let's say an emergency vehicle needs to get from here to here."

### STEP 9 — Find safe route

Action: Click "FIND FLOOD-SAFE ROUTE".
Show: Two routes appear on map. Blue = fastest. Green = safe.
Show: Route comparison table appears.

### STEP 10 — Show route comparison

Show:

```
FASTEST ROUTE:   3.2 km  |  12 min  |  ⚠ HIGH flood risk
SAFE ROUTE:      3.8 km  |  15 min  |  ✓ LOW flood risk
```

Say: "The fastest route is 3.2 km and 12 minutes, but it crosses 2 high-risk flood segments. The system recommends the alternative."

### STEP 11 — Show the explanation

Show: Text below the table —
"Safe route selected because the fastest route intersects predicted high-risk flood segments (max depth 34 cm). The alternative is 0.6 km longer but remains below 5 cm predicted depth throughout the forecast window."
Say: "The system explains WHY it chose the safer route. Full transparency — no black box."

---

## If Asked Difficult Questions

**"Is this real data?"**
"This is a prototype using synthetic data based on realistic Mumbai Kurla geography and physics-based approximations. We are not claiming live sensor integration yet — that's the production path we've designed for."

**"Is this AI?"**
"The core simulation is physics-inspired and deterministic — explainable by design. We deliberately avoided injecting ML where it would be a black box. The architecture has clear extension points for a GNN-based predictor once training data is available."

**"How accurate is the flood depth?"**
"The depth model uses Manning's pipe flow approximation and simplified surface accumulation. It produces spatially consistent, deterministic results — not validated against real flood surveys. Real-world calibration is the next step."

**"Can it scale to the whole city?"**
"The provider interfaces in the backend are designed to swap in real OSM roads, real DEM elevation, and live IMD rainfall. The core graph and simulation logic don't change — only the data sources."

---

## Fallback: If a Step Breaks During Presentation

- Drag the rainfall slider instead of typing
- Use a preset button (LIGHT / HEAVY / EXTREME RAIN) instead of the slider
- If the backend is down: restart with `cd backend && uvicorn main:app --reload`
- If the map is blank: refresh the browser — CORS is pre-configured
