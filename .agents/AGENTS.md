# ============================================================

# 12. SCIENTIFIC / SIH NON-NEGOTIABLE RULES

# ============================================================

This project is a flood-modeling prototype.

Software correctness alone is not sufficient.
A visually convincing result is NOT evidence of physical correctness.

The priority order is:

TRUTH > PHYSICAL CORRECTNESS > VALIDATION > REPRODUCIBILITY > PERFORMANCE > FEATURES

## 12.1 NO FABRICATED REAL-WORLD DATA

NEVER represent synthetic, estimated, placeholder, interpolated, or generated data as real observed data.

Every important dataset/value must have a source classification:

- OBSERVED
- FORECAST
- REMOTE_SENSING
- OPEN_DATA
- OSM
- DERIVED
- SYNTHETIC
- ESTIMATED
- PLACEHOLDER

Synthetic drainage capacity is synthetic.
Synthetic elevation is synthetic.
Synthetic rainfall is synthetic.
Estimated population exposure is estimated.

The UI, API, documentation, comments, and presentation materials
must NEVER imply otherwise.

If a value is not backed by a real source, say so explicitly.

## 12.2 NO FAKE PRECISION

Do not display a highly precise number unless the calculation supports that precision.

Bad:
"5,280 people at risk"

when the value is only a rough heuristic.

Prefer:
"Estimated exposure: ~5.3k"

or:
"High-risk road segments: 20"

Every displayed number must be traceable to an actual calculation.

## 12.3 EVERY IMPORTANT VALUE NEEDS PROVENANCE

For rainfall, flood depth, risk, drainage capacity, population exposure,
route time, route distance, elevation, and similar outputs, the system
must be able to answer:

1. Where did this value come from?
2. What unit is it in?
3. What calculation produced it?
4. Is it observed, derived, synthetic, or estimated?

Prefer structured metadata:

{
"value": ...,
"unit": "...",
"source_type": "...",
"source": "...",
"method": "...",
"timestamp": ...
}

Do not necessarily expose all metadata in the UI,
but it must exist in the backend/data model where practical.

## 12.4 DIMENSIONAL ANALYSIS IS MANDATORY

Every physical equation must document:

- input units
- output units
- conversion steps

Internal hydraulic calculations must use SI units consistently:

rainfall: mm/hr
rainfall internally: m/hr
area: m²
flow: m³/s or m³/hr
volume: m³
depth: m
diameter: m
slope: m/m
time: seconds or minutes, explicitly stated

Never rely on implicit unit conversion.

Before changing any physical calculation, manually verify
dimensional consistency.

## 12.5 NO MAGIC CONSTANTS

Every physically meaningful constant must have one of:

- literature/source justification
- engineering assumption explicitly documented
- scenario-specific justification
- dataset-derived origin

Do not silently introduce constants.

Examples requiring justification:

- runoff coefficient
- Manning roughness
- storage coefficients
- terrain multipliers
- population density
- routing penalties
- flood thresholds
- rainfall multipliers

## 12.6 NO AI COSPLAY

Do not call the system:

- AI
- ML
- deep learning
- intelligent prediction
- machine learning model

unless an actual trained/inference model exists in the repository.

A deterministic physics model is valid.

Do not add ML purely to make the project sound more impressive.

## 12.7 NO FALSE HISTORICAL CLAIMS

A scenario may be called "Historical" only if the input data is actually
from a documented historical event.

Otherwise use:

- Synthetic scenario
- Stress test
- Historical-inspired scenario
- Replay-ready placeholder

Never label arbitrary rainfall numbers as historical.

## 12.8 FRONTEND MUST NOT INVENT BACKEND OUTPUTS

The frontend must never hard-code values that the backend claims to calculate.

Examples:

- rainfall
- affected streets
- flood depth
- overall risk
- people exposed
- route time
- route distance
- drainage utilization
- forecast values

If the backend owns the calculation, the frontend displays backend output.

## 12.9 ONE SOURCE OF TRUTH

Each major value must have one authoritative calculation location.

Examples:

rainfall -> scenario/data layer
runoff -> simulation engine
drainage capacity -> hydraulic engine
flood depth -> surface accumulation engine
risk classification -> centralized risk function
route cost -> routing engine
population exposure -> exposure model

Do not duplicate the same calculation in React and Python.

## 12.10 SYNTHETIC PILOT AREA MUST BE HONEST

The current Kurla pilot contains synthetic modeling assumptions.

Real OpenStreetMap geometry does NOT make synthetic drainage capacities real.

Synthetic:

- pipe capacities
- pipe diameters
- synthetic elevation
- synthetic rainfall scenarios
- estimated exposure

must remain clearly identified.

Do not describe synthetic drainage as BMC infrastructure.

## 12.11 MODEL CLAIMS MUST MATCH IMPLEMENTATION

Documentation must describe what the code actually does.

Do not claim:

- 3-hour nowcasting if only a single rainfall state is simulated
- hydraulic network propagation if edges do not influence downstream flow
- real flood depth if depth is generated through an unvalidated heuristic
- real population exposure without a population dataset
- scalability without a benchmark
- real-time operation without measured latency and data update capability

If a feature is planned but not implemented, label it:
PLANNED / FUTURE / NOT YET IMPLEMENTED.

## 12.12 VALIDATION BEFORE OPTIMIZATION

Order of work:

1. correctness
2. physical validity
3. tests
4. reproducibility
5. validation
6. benchmarking
7. optimization
8. polish

Never optimize a calculation whose correctness is unknown.

## 12.13 MODEL CHANGES REQUIRE REGRESSION TESTS

Any change to:

- runoff
- hydraulic capacity
- overflow
- surface storage
- depth
- risk
- routing

must add or update tests.

At minimum test physical monotonicity:

rainfall ↑ -> runoff should not decrease
area ↑ -> runoff should not decrease
capacity ↑ -> overflow should not increase
overflow ↑ -> surface water should not decrease
surface area ↑ -> depth should not increase for equal volume

Impossible states must fail:

rainfall < 0
depth < 0
volume < 0
capacity < 0

## 12.14 REPRODUCIBLE DEMOS

Every demo scenario must be reproducible from a named scenario/config.

A developer should be able to run the same scenario twice
and obtain the same results.

No hidden frontend-only state.
No random values without a fixed seed.
No "demo magic".

## 12.15 CLAIM AUDIT BEFORE SIH DEMO

Before any SIH-facing milestone, perform a claim audit.

For every major claim:

CLAIM
IMPLEMENTATION EVIDENCE
DATA SOURCE
ASSUMPTIONS
LIMITATIONS
VALIDATION STATUS

If evidence does not exist, weaken the claim.

Honest limitations are preferable to unsupported claims.

## 12.16 JUDGE-ATTACK MODE

Assume the reviewer is technically competent in:

- hydrology
- hydraulics
- GIS
- disaster management
- software architecture
- data science

The agent must proactively ask:

"How would a technical judge disprove this?"

Do not hide weaknesses.
Document them and fix the highest-risk ones first.

## 12.17 DO NOT ADD FEATURES TO HIDE MODEL WEAKNESSES

Do NOT respond to a model weakness by adding:

- more cards
- more charts
- more animations
- more AI labels
- more dashboards
- unnecessary infrastructure

Fix the underlying model/data first.

## 12.18 SCIENTIFIC LIMITATIONS MUST REMAIN VISIBLE

This is a prototype.

Current limitations may include:

- synthetic drainage data
- simplified rainfall scenarios
- simplified surface accumulation
- approximate Manning flow
- lack of calibrated historical observations
- lack of real-time sensor assimilation
- synthetic/approximate elevation

Do not remove limitations merely because they make the demo look less impressive.

# ============================================================

# 13. REQUIRED DEVELOPMENT GATE

# ============================================================

Before implementing any substantial model change:

1. Explain the existing implementation.
2. Identify the physical assumption being changed.
3. Identify all affected units.
4. State the expected physical behavior.
5. Define tests.
6. Implement the smallest correct change.
7. Run tests.
8. Report remaining limitations.

If any of these are unknown:
STOP and investigate before coding.
