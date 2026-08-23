# Scientific Audit Protocol

This document defines the mandatory audit for the Urban Flood Nowcasting System.

The audit must be completed BEFORE major model development.

============================================================

1. # OBJECTIVE

Determine whether the current implementation correctly represents:

rainfall
↓
runoff
↓
drainage
↓
overflow
↓
surface water
↓
flood depth
↓
risk
↓
route recommendation

The audit is READ-ONLY.

Do NOT modify code while performing the audit.

============================================================ 2. GEOMETRY AUDIT
============================================================

Verify:

- pilot bounding box
- pilot area
- catchment area
- number of nodes
- area assigned to each node
- road lengths
- coordinate units
- lat/lon distance calculations

Compare:
DOCUMENTED VALUES
vs
IMPLEMENTED VALUES

Flag any mismatch greater than 1%.

============================================================ 3. UNIT AUDIT
============================================================

Trace every calculation from rainfall to flood depth.

For each:

INPUT
EQUATION
UNIT
CONVERSION
OUTPUT UNIT

Check for invalid dimensional operations.

Explicitly audit:

mm/hr → m/hr
m³/hr → volume
volume / area → depth
depth m → cm

============================================================ 4. HYDRAULIC AUDIT
============================================================

Determine whether drainage edges actually affect water routing.

Answer:

- Does inflow propagate from node to node?
- Do edge capacities constrain downstream flow?
- Is Manning capacity actually used to determine overflow?
- Are nodes and edges hydraulically connected?
- Are outfalls represented?
- Is storage modeled?

Do not assume architecture documentation is correct.
Inspect implementation.

============================================================ 5. SURFACE WATER AUDIT
============================================================

Determine exactly how flood depth is produced.

Identify:

- overflow input
- storage area
- terrain influence
- time influence
- drainage removal
- accumulation
- unit conversions

Determine whether the output is:

PHYSICALLY INTERPRETABLE
or
HEURISTIC VISUALIZATION

If heuristic, say so explicitly.

============================================================ 6. TIME / NOWCASTING AUDIT
============================================================

Determine whether the system actually performs:

- temporal simulation
- state persistence
- timestep iteration
- changing rainfall
- accumulation over time
- drainage response over time

Do not call a static simulation a 3-hour nowcast.

============================================================ 7. DATA PROVENANCE AUDIT
============================================================

For every dataset identify:

NAME
SOURCE
TYPE
RESOLUTION
TIME
GEOGRAPHY
REAL/SYNTHETIC
DERIVED?

Audit:

rainfall
roads
drainage
terrain
population
historical scenarios

============================================================ 8. FRONTEND CLAIM AUDIT
============================================================

For every visible number/textual claim determine:

Where does it come from?

Can the backend reproduce it?

Is it hard-coded?

Is it synthetic?

Examples:

- rainfall
- affected streets
- people at risk
- flood depth
- route ETA
- risk classification
- historical event labels

============================================================ 9. ROUTING AUDIT
============================================================

Verify:

FASTEST ROUTE
= travel-time optimization

SAFE ROUTE
= flood-aware optimization

Check:

- edge costs
- risk penalties
- blocked roads
- route explanation
- deterministic behavior

Ensure the frontend shows values calculated by the backend.

============================================================ 10. VALIDATION AUDIT
============================================================

Check for:

- unit tests
- regression tests
- numerical sanity checks
- scenario reproducibility
- benchmark scripts
- historical validation

Record missing validation.

============================================================ 11. CLAIM AUDIT
============================================================

Evaluate these claims individually:

"street-level flood prediction"
"0–3 hour nowcasting"
"real Mumbai pilot"
"drainage network modeling"
"real-time"
"safe routing"
"people at risk"
"historical replay"
"scalable"
"explainable"

For every claim:

SUPPORTED
PARTIALLY SUPPORTED
UNSUPPORTED

Give code/data evidence.

============================================================ 12. OUTPUT
============================================================

Produce:

A. CRITICAL BUGS
B. SCIENTIFIC ERRORS
C. DATA PROBLEMS
D. FRONTEND/BACKEND MISMATCHES
E. UNSUPPORTED CLAIMS
F. VALIDATION GAPS
G. PERFORMANCE GAPS
H. TOP 10 FIXES IN PRIORITY ORDER

Do NOT modify code.

This document is an engineering audit, not a feature plan.
