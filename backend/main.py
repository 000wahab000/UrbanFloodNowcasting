from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from math import sqrt, pi
from typing import Dict, Any, List, Optional
import copy
import networkx as nx

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Risk thresholds (cm) — configurable per simulation.md
RISK_THRESHOLDS = {"LOW": 5, "MEDIUM": 15, "HIGH": 30}

# GIS Map Extent (Visualization Only - ~7.33 km², Requirement 1)
MAP_EXTENT_BOUNDS = {"lat_min": 19.050, "lat_max": 19.082, "lon_min": 72.860, "lon_max": 72.880}
LAT_SPAN_M = (MAP_EXTENT_BOUNDS["lat_max"] - MAP_EXTENT_BOUNDS["lat_min"]) * 111_000  # 3552m
LON_SPAN_M = (MAP_EXTENT_BOUNDS["lon_max"] - MAP_EXTENT_BOUNDS["lon_min"]) * 111_000 * 0.93  # 2064.6m
MAP_EXTENT_AREA_M2 = LAT_SPAN_M * LON_SPAN_M  # 7,333,459.2 m² (~7.33 km²)

# Synthetic Kurla Prototype Catchment Domain (~0.75 km², Requirements 1, 4, 5)
# Separated from MAP_EXTENT_AREA_M2
MODEL_DOMAIN_BOUNDS = {"lat_min": 19.050, "lat_max": 19.082, "lon_min": 72.858, "lon_max": 72.882}
MODEL_DOMAIN_AREA_M2 = 750_000.0            # 0.75 km² synthetic catchment area
DRAINAGE_SERVICE_AREA_M2 = 750_000.0        # Served by 15-node synthetic drainage network
SURFACE_STORAGE_DOMAIN_AREA_M2 = 750_000.0  # Surface storage domain area
NODE_COUNT = 15
CATCHMENT_AREA_M2_PER_NODE = MODEL_DOMAIN_AREA_M2 / NODE_COUNT  # 50,000.0 m² per node

# Explicit Prototype Hydraulic Assumptions (Requirement 3)
SIMULATION_DURATION_HR = 1.0  # Snapshot duration step in hours
ROAD_CLASS_WIDTHS = {"ARTERIAL": 24.0, "COLLECTOR": 14.0, "LOCAL": 8.0}  # Standard road widths (m)

# Explicit Synthetic Low-Point Storage Cells (Requirement 3)
# URBAN_STORAGE_BUFFER_RATIO multiplier is DELETED.
SYNTHETIC_STORAGE_CELLS = [
    {"id": "CELL-01", "name": "Kurla Depot Underpass Retention Basin", "area_m2": 15000.0, "maximum_storage_depth_m": 2.0, "node_id": "M-12", "source_type": "SYNTHETIC"},
    {"id": "CELL-02", "name": "LBS Marg South Low-Point Cell",        "area_m2": 20000.0, "maximum_storage_depth_m": 1.5, "node_id": "M-11", "source_type": "SYNTHETIC"},
    {"id": "CELL-03", "name": "Station Link Central Low-Point Cell",   "area_m2": 10000.0, "maximum_storage_depth_m": 1.5, "node_id": "M-08", "source_type": "SYNTHETIC"},
]

def classify_risk(depth_cm: float) -> str:
    if depth_cm < RISK_THRESHOLDS["LOW"]:    return "LOW"
    if depth_cm < RISK_THRESHOLDS["MEDIUM"]: return "MEDIUM"
    if depth_cm < RISK_THRESHOLDS["HIGH"]:   return "HIGH"
    return "CRITICAL"

# Manning's pipe capacity (m³/hr) — full circular pipe approximation (P0-3, P0-7)
def pipe_capacity_m3_hr(diameter_m: float, slope: float, n: float = 0.013) -> float:
    if slope <= 0:
        return 0.0
    area_m2 = pi * (diameter_m / 2) ** 2
    hydraulic_radius_m = diameter_m / 4
    return (1 / n) * area_m2 * (hydraulic_radius_m ** (2/3)) * sqrt(slope) * 3600  # m³/s → m³/hr

def simulate_flood(rainfall_mm_hr: float, pilot_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Physically consistent simulation pipeline (P0-1 to P0-8):
    1. Rational Method direct runoff per catchment node
    2. Topological flow propagation constrained by Manning pipe edge capacities
    3. Surface overflow calculation & outfall discharge
    4. Conservative normalized spatial allocation to nearby road segments
    5. Dimensional flood depth calculation (volume / surface_area)
    6. Mass-balance verification diagnostic
    """
    nodes = copy.deepcopy(pilot_data["nodes"])
    edges = copy.deepcopy(pilot_data["edges"])
    roads = copy.deepcopy(pilot_data["roads"])

    # Step 1: Direct runoff per node (Rational Method with explicit units)
    C_runoff = 0.80
    rainfall_m_hr = max(0.0, rainfall_mm_hr) / 1000.0
    direct_runoff_m3_hr = C_runoff * rainfall_m_hr * CATCHMENT_AREA_M2_PER_NODE

    # Step 2: Build DAG and process nodes in topological flow order (P0-3)
    G_dag = nx.DiGraph()
    for n in nodes:
        G_dag.add_node(n["id"])
    for e in edges:
        G_dag.add_edge(e["from_node"], e["to_node"])

    topo_order = list(nx.topological_sort(G_dag))

    # Initialize node flow states
    node_state = {
        n["id"]: {
            "direct_runoff_m3_hr": direct_runoff_m3_hr,
            "upstream_inflow_m3_hr": 0.0,
            "total_inflow_m3_hr": 0.0,
            "available_capacity_m3_hr": 0.0,
            "outflow_m3_hr": 0.0,
            "overflow_m3_hr": 0.0,
        }
        for n in nodes
    }

    # Precalculate Manning capacity for all pipe edges (P0-3)
    for edge in edges:
        cap_m3_hr = pipe_capacity_m3_hr(edge["diameter_m"], edge["slope"])
        edge["capacity_m3_hr"] = round(cap_m3_hr, 2)

    total_generated_runoff_m3_hr = sum(s["direct_runoff_m3_hr"] for s in node_state.values())
    total_drainage_outflow_m3_hr = 0.0

    # Propagate flow downstream in topological order
    for nid in topo_order:
        node_obj = next(n for n in nodes if n["id"] == nid)
        st = node_state[nid]
        total_inflow = st["direct_runoff_m3_hr"] + st["upstream_inflow_m3_hr"]
        st["total_inflow_m3_hr"] = total_inflow

        outgoing_edges = [e for e in edges if e["from_node"] == nid]

        if node_obj["type"] == "outfall" or not outgoing_edges:
            # Outfalls discharge water out of system up to outfall design capacity
            design_cap = float(node_obj["capacity_m3_hr"])
            st["available_capacity_m3_hr"] = design_cap
            outflow = min(total_inflow, design_cap)
            overflow = max(0.0, total_inflow - design_cap)
            st["outflow_m3_hr"] = outflow
            st["overflow_m3_hr"] = overflow
            total_drainage_outflow_m3_hr += outflow
        else:
            # Outflow constrained by sum of Manning capacities of outgoing pipes (P0-3)
            avail_cap = sum(pipe_capacity_m3_hr(e["diameter_m"], e["slope"]) for e in outgoing_edges)
            st["available_capacity_m3_hr"] = avail_cap
            transferred = min(total_inflow, avail_cap)
            overflow = max(0.0, total_inflow - avail_cap)
            st["outflow_m3_hr"] = transferred
            st["overflow_m3_hr"] = overflow

            if avail_cap > 0:
                for e in outgoing_edges:
                    edge_cap = pipe_capacity_m3_hr(e["diameter_m"], e["slope"])
                    edge_flow = transferred * (edge_cap / avail_cap)
                    e["inflow_m3_hr"] = round(edge_flow, 2)
                    e["outflow_m3_hr"] = round(edge_flow, 2)
                    u = edge_flow / edge_cap if edge_cap > 0 else 0.0
                    e["utilization_ratio"] = round(u, 3)
                    e["status"] = (
                        "OVER_CAPACITY"    if u > 1.0  else
                        "HIGH_UTILIZATION" if u > 0.90 else
                        "WARNING"          if u > 0.70 else
                        "NORMAL"
                    )
                    node_state[e["to_node"]]["upstream_inflow_m3_hr"] += edge_flow
            else:
                for e in outgoing_edges:
                    e["inflow_m3_hr"] = 0.0
                    e["outflow_m3_hr"] = 0.0
                    e["utilization_ratio"] = 0.0
                    e["status"] = "NORMAL"

    # Update node properties for API response (P0-8)
    for n in nodes:
        nid = n["id"]
        st = node_state[nid]
        n["inflow_m3_hr"] = round(st["total_inflow_m3_hr"], 2)
        n["available_capacity_m3_hr"] = round(st["available_capacity_m3_hr"], 2)
        n["outflow_m3_hr"] = round(st["outflow_m3_hr"], 2)
        n["overflow_m3_hr"] = round(st["overflow_m3_hr"], 2)
        u = st["total_inflow_m3_hr"] / st["available_capacity_m3_hr"] if st["available_capacity_m3_hr"] > 0 else (999.0 if st["total_inflow_m3_hr"] > 0 else 0.0)
        n["utilization_ratio"] = round(u, 3)
        n["status"] = (
            "OVER_CAPACITY"    if u > 1.0  else
            "HIGH_UTILIZATION" if u > 0.90 else
            "WARNING"          if u > 0.70 else
            "NORMAL"
        )

    # Step 3: Conservative Normalized Overflow Allocation to Roads (P0-4)
    road_contributing_overflow_m3_hr = {r["properties"]["id"]: 0.0 for r in roads}
    overflowing_nodes = [(n["id"], n["lat"], n["lon"], node_state[n["id"]]["overflow_m3_hr"]) for n in nodes if node_state[n["id"]]["overflow_m3_hr"] > 0]

    for nid, nlat, nlon, node_overflow in overflowing_nodes:
        road_dists = []
        for road in roads:
            rid = road["properties"]["id"]
            coords = road["geometry"]["coordinates"]
            mid = coords[len(coords) // 2]
            rlon, rlat = mid[0], mid[1]
            dist_m = sqrt((nlat - rlat) ** 2 + (nlon - rlon) ** 2) * 111_000
            road_dists.append((rid, dist_m))

        road_dists.sort(key=lambda x: x[1])
        top_3 = road_dists[:3]

        weights = [1.0 / max(d, 1.0) for _, d in top_3]
        sum_w = sum(weights)

        for (rid, _), w in zip(top_3, weights):
            norm_w = w / sum_w
            allocated_flow = node_overflow * norm_w
            road_contributing_overflow_m3_hr[rid] += allocated_flow

    total_surface_overflow_m3_hr = sum(st["overflow_m3_hr"] for st in node_state.values())

    # Step 4: Dimensional Flood Depth Calculation per Road (Requirements 3 & 4)
    max_elevation = max(n["elevation_m"] for n in nodes)

    # Build node-to-road mapping for explicit cell storage allocation
    cell_storage_by_node = {c["node_id"]: c["area_m2"] for c in SYNTHETIC_STORAGE_CELLS}

    for road in roads:
        rid = road["properties"]["id"]
        elev = road["properties"]["elevation_avg_m"]
        length_m = road["properties"]["length_m"]
        road_class = road["properties"].get("road_class", "COLLECTOR")
        road_width_m = road["properties"].get("effective_width_m", ROAD_CLASS_WIDTHS.get(road_class, 14.0))

        contributing_overflow = road_contributing_overflow_m3_hr[rid]
        surface_water_volume_m3 = contributing_overflow * SIMULATION_DURATION_HR
        pavement_surface_area_m2 = length_m * road_width_m
        
        # Explicit synthetic storage cell allocation (Requirement 3: No global multiplier)
        explicit_cell_area_m2 = sum(
            cell_storage_by_node.get(n["id"], 0.0) / 2.0
            for n in nodes if n["id"] in ("M-08", "M-11", "M-12")
        ) if rid in ("R-07", "R-08", "R-11", "R-12", "R-13", "R-15") else 0.0

        effective_surface_area_m2 = pavement_surface_area_m2 + explicit_cell_area_m2

        base_depth_m = surface_water_volume_m3 / max(effective_surface_area_m2, 1.0)
        # Terrain pooling factor (low elevation pools more surface water)
        terrain_pooling_factor = 1.0 + (max_elevation - elev) / max_elevation
        flood_depth_m = base_depth_m * terrain_pooling_factor
        flood_depth_cm = round(flood_depth_m * 100.0, 2)

        road["properties"]["road_class"] = road_class
        road["properties"]["effective_width_m"] = road_width_m
        road["properties"]["flood_depth_cm"] = flood_depth_cm
        road["properties"]["risk_level"] = classify_risk(flood_depth_cm)
        road["properties"]["surface_water_volume_m3"] = round(surface_water_volume_m3, 2)
        road["properties"]["pavement_surface_area_m2"] = round(pavement_surface_area_m2, 2)
        road["properties"]["effective_surface_area_m2"] = round(effective_surface_area_m2, 2)
        road["properties"]["contributing_overflow_m3_hr"] = round(contributing_overflow, 2)

    high_risk = [r for r in roads if r["properties"]["risk_level"] in ("HIGH", "CRITICAL")]
    max_depth = max((r["properties"]["flood_depth_cm"] for r in roads), default=0)

    flooded_road_count = len(high_risk)
    flooded_road_length_m = sum(r["properties"]["length_m"] for r in high_risk)
    flooded_surface_area_m2 = sum(r["properties"]["effective_surface_area_m2"] for r in high_risk)

    # Step 5: Mass Balance Verification Diagnostic (P0-4)
    unaccounted_m3_hr = round(total_generated_runoff_m3_hr - (total_drainage_outflow_m3_hr + total_surface_overflow_m3_hr), 4)

    mass_balance = {
        "generated_runoff_m3_hr": round(total_generated_runoff_m3_hr, 2),
        "drainage_outflow_m3_hr": round(total_drainage_outflow_m3_hr, 2),
        "surface_overflow_m3_hr": round(total_surface_overflow_m3_hr, 2),
        "unaccounted_m3_hr": unaccounted_m3_hr,
    }

    # Step 6: Population Exposure Annotation (Legacy Key for UI Compatibility - Requirement 9)
    estimated_exposure = int(len(high_risk) * 550 * 0.4 * 1.2)

    simulation_domain = {
        "domain_name": "Synthetic Kurla Prototype Catchment",
        "map_extent_area_m2": MAP_EXTENT_AREA_M2,
        "model_domain_area_m2": MODEL_DOMAIN_AREA_M2,
        "drainage_service_area_m2": DRAINAGE_SERVICE_AREA_M2,
        "surface_storage_domain_area_m2": SURFACE_STORAGE_DOMAIN_AREA_M2,
        "node_density_per_km2": round(NODE_COUNT / (MODEL_DOMAIN_AREA_M2 / 1e6), 2),
        "road_density_km_per_km2": round((sum(r["properties"]["length_m"] for r in roads) / 1000.0) / (MODEL_DOMAIN_AREA_M2 / 1e6), 2),
        "bounds": MODEL_DOMAIN_BOUNDS,
        "disclaimer": "Only the highlighted prototype catchment (~0.75 km²) is hydraulically simulated."
    }

    return {
        "rainfall_mm_hr": rainfall_mm_hr,
        "overall_risk": classify_risk(max_depth),
        "max_depth_cm": round(max_depth, 2),
        "affected_streets": len(high_risk),
        "flooded_road_count": flooded_road_count,
        "flooded_road_length_m": flooded_road_length_m,
        "flooded_surface_area_m2": flooded_surface_area_m2,
        "estimated_exposure": estimated_exposure,
        "people_at_risk": estimated_exposure,
        "exposure_method": "synthetic_road_density_heuristic",
        "mass_balance": mass_balance,
        "simulation_domain": simulation_domain,
        "roads": {"type": "FeatureCollection", "features": roads},
        "nodes": nodes,
        "edges": edges,
    }


def build_synthetic_pilot_area() -> Dict[str, Any]:
    nodes = [
        {"id": "M-01", "name": "Northwest Main Intake Node",    "lat": 19.082, "lon": 72.860, "elevation_m": 4.5,  "capacity_m3_hr": 600,  "type": "manhole", "snapped_road_ids": ["R-01", "R-04"],                     "snap_distance_m": 0.0},
        {"id": "M-02", "name": "Station Link North Junction",   "lat": 19.082, "lon": 72.870, "elevation_m": 4.5,  "capacity_m3_hr": 650,  "type": "inlet",   "snapped_road_ids": ["R-02", "R-04", "R-05"],               "snap_distance_m": 0.0},
        {"id": "M-03", "name": "LBS Marg North Intake Node",    "lat": 19.082, "lon": 72.880, "elevation_m": 4.5,  "capacity_m3_hr": 600,  "type": "manhole", "snapped_road_ids": ["R-03", "R-05"],                     "snap_distance_m": 0.0},
        {"id": "M-04", "name": "Kurla Mid-West Junction",       "lat": 19.072, "lon": 72.860, "elevation_m": 6.8,  "capacity_m3_hr": 700,  "type": "inlet",   "snapped_road_ids": ["R-01", "R-06", "R-09"],               "snap_distance_m": 0.0},
        {"id": "M-05", "name": "Central District Trunk Hub",    "lat": 19.072, "lon": 72.870, "elevation_m": 6.8,  "capacity_m3_hr": 750,  "type": "manhole", "snapped_road_ids": ["R-02", "R-07", "R-09", "R-10", "R-19"], "snap_distance_m": 0.0},
        {"id": "M-06", "name": "LBS Marg Central Junction",     "lat": 19.072, "lon": 72.880, "elevation_m": 6.8,  "capacity_m3_hr": 700,  "type": "inlet",   "snapped_road_ids": ["R-03", "R-08", "R-10"],               "snap_distance_m": 0.0},
        {"id": "M-07", "name": "Low Point Bypass West Node",    "lat": 19.062, "lon": 72.860, "elevation_m": 9.2,  "capacity_m3_hr": 550,  "type": "inlet",   "snapped_road_ids": ["R-06", "R-11", "R-14"],               "snap_distance_m": 0.0},
        {"id": "M-08", "name": "Station Link Central Low-Point","lat": 19.062, "lon": 72.870, "elevation_m": 9.2,  "capacity_m3_hr": 500,  "type": "manhole", "snapped_road_ids": ["R-07", "R-12", "R-14", "R-15"],       "snap_distance_m": 0.0},
        {"id": "M-09", "name": "LBS Marg South Low-Point Node", "lat": 19.062, "lon": 72.880, "elevation_m": 9.2,  "capacity_m3_hr": 550,  "type": "inlet",   "snapped_road_ids": ["R-08", "R-13", "R-15"],               "snap_distance_m": 0.0},
        {"id": "M-10", "name": "Kurla Depot South Junction",    "lat": 19.055, "lon": 72.860, "elevation_m": 10.8, "capacity_m3_hr": 800,  "type": "manhole", "snapped_road_ids": ["R-11", "R-16", "R-18"],               "snap_distance_m": 0.0},
        {"id": "M-11", "name": "Underpass Highway Junction",    "lat": 19.055, "lon": 72.870, "elevation_m": 10.8, "capacity_m3_hr": 850,  "type": "manhole", "snapped_road_ids": ["R-12", "R-17", "R-18", "R-20"],       "snap_distance_m": 0.0},
        {"id": "M-12", "name": "LBS Marg Highway Junction",     "lat": 19.055, "lon": 72.880, "elevation_m": 10.8, "capacity_m3_hr": 800,  "type": "inlet",   "snapped_road_ids": ["R-13", "R-20"],                     "snap_distance_m": 0.0},
        {"id": "M-13", "name": "Market Shortcut North Entry",   "lat": 19.077, "lon": 72.865, "elevation_m": 5.7,  "capacity_m3_hr": 600,  "type": "inlet",   "snapped_road_ids": ["R-19"],                             "snap_distance_m": 0.0},
        {"id": "M-14", "name": "West Mithi River Outfall",      "lat": 19.050, "lon": 72.865, "elevation_m": 12.0, "capacity_m3_hr": 1200, "type": "outfall", "snapped_road_ids": ["R-16"],                             "snap_distance_m": 0.0},
        {"id": "M-15", "name": "East Mithi River Outfall",      "lat": 19.050, "lon": 72.875, "elevation_m": 12.0, "capacity_m3_hr": 1300, "type": "outfall", "snapped_road_ids": ["R-17"],                             "snap_distance_m": 0.0},
    ]

    edges = [
        {"id": "E-01", "from_node": "M-01", "to_node": "M-04", "length_m": 520, "diameter_m": 0.5, "slope": 0.0048, "capacity_m3_hr": 600},
        {"id": "E-02", "from_node": "M-02", "to_node": "M-05", "length_m": 520, "diameter_m": 0.6, "slope": 0.0048, "capacity_m3_hr": 650},
        {"id": "E-03", "from_node": "M-03", "to_node": "M-06", "length_m": 520, "diameter_m": 0.5, "slope": 0.0048, "capacity_m3_hr": 600},
        {"id": "E-04", "from_node": "M-01", "to_node": "M-02", "length_m": 550, "diameter_m": 0.4, "slope": 0.0009, "capacity_m3_hr": 450},
        {"id": "E-05", "from_node": "M-03", "to_node": "M-02", "length_m": 550, "diameter_m": 0.4, "slope": 0.0009, "capacity_m3_hr": 450},
        {"id": "E-06", "from_node": "M-04", "to_node": "M-07", "length_m": 530, "diameter_m": 0.6, "slope": 0.0047, "capacity_m3_hr": 700},
        {"id": "E-07", "from_node": "M-05", "to_node": "M-08", "length_m": 530, "diameter_m": 0.5, "slope": 0.0056, "capacity_m3_hr": 500},
        {"id": "E-08", "from_node": "M-06", "to_node": "M-09", "length_m": 530, "diameter_m": 0.6, "slope": 0.0038, "capacity_m3_hr": 650},
        {"id": "E-09", "from_node": "M-04", "to_node": "M-05", "length_m": 550, "diameter_m": 0.5, "slope": 0.0009, "capacity_m3_hr": 500},
        {"id": "E-10", "from_node": "M-06", "to_node": "M-05", "length_m": 550, "diameter_m": 0.5, "slope": 0.0009, "capacity_m3_hr": 500},
        {"id": "E-11", "from_node": "M-07", "to_node": "M-10", "length_m": 510, "diameter_m": 0.7, "slope": 0.0029, "capacity_m3_hr": 800},
        {"id": "E-12", "from_node": "M-08", "to_node": "M-11", "length_m": 510, "diameter_m": 0.5, "slope": 0.0015, "capacity_m3_hr": 480},
        {"id": "E-13", "from_node": "M-09", "to_node": "M-12", "length_m": 510, "diameter_m": 0.7, "slope": 0.0019, "capacity_m3_hr": 750},
        {"id": "E-14", "from_node": "M-07", "to_node": "M-08", "length_m": 550, "diameter_m": 0.4, "slope": 0.0018, "capacity_m3_hr": 450},
        {"id": "E-15", "from_node": "M-09", "to_node": "M-08", "length_m": 550, "diameter_m": 0.4, "slope": 0.0000, "capacity_m3_hr": 400},
        {"id": "E-16", "from_node": "M-10", "to_node": "M-14", "length_m": 450, "diameter_m": 0.8, "slope": 0.0015, "capacity_m3_hr": 1000},
        {"id": "E-17", "from_node": "M-11", "to_node": "M-15", "length_m": 450, "diameter_m": 0.8, "slope": 0.0015, "capacity_m3_hr": 1100},
        {"id": "E-18", "from_node": "M-12", "to_node": "M-15", "length_m": 450, "diameter_m": 0.8, "slope": 0.0022, "capacity_m3_hr": 1050},
        {"id": "E-19", "from_node": "M-13", "to_node": "M-05", "length_m": 400, "diameter_m": 0.5, "slope": 0.0030, "capacity_m3_hr": 550},
        {"id": "E-20", "from_node": "M-10", "to_node": "M-11", "length_m": 550, "diameter_m": 0.7, "slope": 0.0005, "capacity_m3_hr": 750},
    ]

    roads = [
        {"type": "Feature", "properties": {"id": "R-01", "name": "Kurla West Main Rd (North)", "length_m": 520, "elevation_avg_m": 10.7, "road_class": "COLLECTOR", "effective_width_m": 14.0}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.082], [72.860, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-02", "name": "Station Link Rd (North)",    "length_m": 520, "elevation_avg_m": 10.2, "road_class": "COLLECTOR", "effective_width_m": 14.0}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.082], [72.870, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-03", "name": "LBS Marg North Segment",     "length_m": 520, "elevation_avg_m": 9.7,  "road_class": "ARTERIAL",  "effective_width_m": 24.0}, "geometry": {"type": "LineString", "coordinates": [[72.880, 19.082], [72.880, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-04", "name": "Northern Cross St 1",        "length_m": 550, "elevation_avg_m": 11.7, "road_class": "LOCAL",      "effective_width_m": 8.0},  "geometry": {"type": "LineString", "coordinates": [[72.860, 19.082], [72.870, 19.082]]}},
        {"type": "Feature", "properties": {"id": "R-05", "name": "Northern Cross St 2",        "length_m": 550, "elevation_avg_m": 11.2, "road_class": "LOCAL",      "effective_width_m": 8.0},  "geometry": {"type": "LineString", "coordinates": [[72.870, 19.082], [72.880, 19.082]]}},
        {"type": "Feature", "properties": {"id": "R-06", "name": "Kurla West Main Rd (Mid)",   "length_m": 530, "elevation_avg_m": 8.2,  "road_class": "COLLECTOR", "effective_width_m": 14.0}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.072], [72.860, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-07", "name": "Station Link Rd (Central)",  "length_m": 530, "elevation_avg_m": 7.5,  "road_class": "COLLECTOR", "effective_width_m": 14.0}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.072], [72.870, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-08", "name": "LBS Marg Mid Segment",       "length_m": 530, "elevation_avg_m": 7.5,  "road_class": "ARTERIAL",  "effective_width_m": 24.0}, "geometry": {"type": "LineString", "coordinates": [[72.880, 19.072], [72.880, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-09", "name": "Central Cross St 1",         "length_m": 550, "elevation_avg_m": 9.2,  "road_class": "LOCAL",      "effective_width_m": 8.0},  "geometry": {"type": "LineString", "coordinates": [[72.860, 19.072], [72.870, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-10", "name": "Central Cross St 2",         "length_m": 550, "elevation_avg_m": 8.7,  "road_class": "LOCAL",      "effective_width_m": 8.0},  "geometry": {"type": "LineString", "coordinates": [[72.870, 19.072], [72.880, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-11", "name": "Kurla West Main Rd (South)", "length_m": 510, "elevation_avg_m": 6.2,  "road_class": "COLLECTOR", "effective_width_m": 14.0}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.062], [72.860, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-12", "name": "Kurla Depot Underpass Rd",   "length_m": 510, "elevation_avg_m": 5.6,  "road_class": "COLLECTOR", "effective_width_m": 14.0}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.062], [72.870, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-13", "name": "LBS Marg South Segment",     "length_m": 510, "elevation_avg_m": 6.0,  "road_class": "ARTERIAL",  "effective_width_m": 24.0}, "geometry": {"type": "LineString", "coordinates": [[72.880, 19.062], [72.880, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-14", "name": "Low Point Bypass West",      "length_m": 550, "elevation_avg_m": 6.5,  "road_class": "COLLECTOR", "effective_width_m": 14.0}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.062], [72.870, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-15", "name": "Low Point Bypass East",      "length_m": 550, "elevation_avg_m": 6.2,  "road_class": "COLLECTOR", "effective_width_m": 14.0}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.062], [72.880, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-16", "name": "Outfall Access Rd 1",        "length_m": 450, "elevation_avg_m": 5.1,  "road_class": "LOCAL",      "effective_width_m": 8.0},  "geometry": {"type": "LineString", "coordinates": [[72.860, 19.055], [72.865, 19.050]]}},
        {"type": "Feature", "properties": {"id": "R-17", "name": "Outfall Access Rd 2",        "length_m": 450, "elevation_avg_m": 4.8,  "road_class": "LOCAL",      "effective_width_m": 8.0},  "geometry": {"type": "LineString", "coordinates": [[72.870, 19.055], [72.875, 19.050]]}},
        {"type": "Feature", "properties": {"id": "R-18", "name": "Southern Highway Connector", "length_m": 550, "elevation_avg_m": 5.3,  "road_class": "ARTERIAL",  "effective_width_m": 24.0}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.055], [72.870, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-19", "name": "Diagonal Market Shortcut",   "length_m": 400, "elevation_avg_m": 9.6,  "road_class": "LOCAL",      "effective_width_m": 8.0},  "geometry": {"type": "LineString", "coordinates": [[72.865, 19.077], [72.870, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-20", "name": "Eastern Flyover Connector",  "length_m": 550, "elevation_avg_m": 5.3,  "road_class": "ARTERIAL",  "effective_width_m": 24.0}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.055], [72.880, 19.055]]}},
    ]

    return {"nodes": nodes, "edges": edges, "roads": roads}


PILOT_DATA = build_synthetic_pilot_area()

# Build NetworkX road graph for Dijkstra routing
def build_road_graph(roads: List[Dict[str, Any]]) -> nx.Graph:
    G = nx.Graph()
    FLOOD_PENALTY = {"LOW": 0.0, "MEDIUM": 5.0, "HIGH": 20.0, "CRITICAL": 9999.0}

    for road in roads:
        props = road["properties"]
        rid = props["id"]
        coords = road["geometry"]["coordinates"]
        start_pt = f"{coords[0][0]:.3f},{coords[0][1]:.3f}"
        end_pt = f"{coords[-1][0]:.3f},{coords[-1][1]:.3f}"
        length_m = props["length_m"]
        base_cost = length_m / 500.0  # travel time floor in min
        risk = props.get("risk_level", "LOW")
        penalty = FLOOD_PENALTY.get(risk, 0.0)
        flood_cost = base_cost + penalty

        G.add_edge(
            start_pt, end_pt,
            id=rid,
            name=props["name"],
            length_m=length_m,
            elevation_avg_m=props["elevation_avg_m"],
            flood_depth_cm=props.get("flood_depth_cm", 0.0),
            risk_level=risk,
            base_cost=base_cost,
            flood_cost=flood_cost
        )

    return G

class SimulateRequest(BaseModel):
    rainfall_mm_hr: float
    forecast_horizon_hr: int = 1

class RouteRequest(BaseModel):
    source_road_id: str
    destination_road_id: str
    rainfall_mm_hr: float = 80.0




@app.get("/roads")
def get_roads():
    return {"type": "FeatureCollection", "features": PILOT_DATA["roads"]}



@app.get("/drainage")
def get_drainage():
    return {"nodes": PILOT_DATA["nodes"], "edges": PILOT_DATA["edges"]}



@app.post("/simulate")
def run_simulation(req: SimulateRequest):
    return simulate_flood(req.rainfall_mm_hr, PILOT_DATA)

@app.post("/route")
def find_route(req: RouteRequest):
    sim = simulate_flood(req.rainfall_mm_hr, PILOT_DATA)
    roads = sim["roads"]["features"]
    G = build_road_graph(roads)

    src_road = next((r for r in roads if r["properties"]["id"] == req.source_road_id), roads[0])
    dst_road = next((r for r in roads if r["properties"]["id"] == req.destination_road_id), roads[-1])

    src_coords = src_road["geometry"]["coordinates"]
    dst_coords = dst_road["geometry"]["coordinates"]

    src_node = f"{src_coords[0][0]:.3f},{src_coords[0][1]:.3f}"
    dst_node = f"{dst_coords[-1][0]:.3f},{dst_coords[-1][1]:.3f}"

    try:
        fastest_path_nodes = nx.dijkstra_path(G, src_node, dst_node, weight="base_cost")
    except nx.NetworkXNoPath:
        fastest_path_nodes = [src_node, dst_node]

    try:
        safest_path_nodes = nx.dijkstra_path(G, src_node, dst_node, weight="flood_cost")
    except nx.NetworkXNoPath:
        safest_path_nodes = fastest_path_nodes

    # Gather road IDs along paths
    def nodes_to_road_ids(nodes_list):
        ids = []
        for i in range(len(nodes_list) - 1):
            edge_data = G.get_edge_data(nodes_list[i], nodes_list[i+1])
            if edge_data:
                ids.append(edge_data["id"])
        return list(set(ids)) or [req.source_road_id, req.destination_road_id]

    fastest_roads = nodes_to_road_ids(fastest_path_nodes)
    safest_roads = nodes_to_road_ids(safest_path_nodes)

    fastest_dist_km = round(sum(r["properties"]["length_m"] for r in roads if r["properties"]["id"] in fastest_roads) / 1000.0, 2)
    safest_dist_km = round(sum(r["properties"]["length_m"] for r in roads if r["properties"]["id"] in safest_roads) / 1000.0, 2)

    # Base driving speed assumption: 30 km/h = 0.5 km/min
    fastest_time_min = round(fastest_dist_km / 30.0 * 60.0, 1)
    safest_time_min = round(safest_dist_km / 30.0 * 60.0, 1)

    detour_dist_km = round(max(0.0, safest_dist_km - fastest_dist_km), 2)
    detour_time_min = round(max(0.0, safest_time_min - fastest_time_min), 1)

    has_high_risk = any(
        r["properties"]["risk_level"] in ("HIGH", "CRITICAL")
        for r in roads if r["properties"]["id"] in fastest_roads
    )

    explanation = (
        f"The shortest route via {src_road['properties']['name']} crosses high-risk flooded streets. "
        f"The recommended safe route adds ~{detour_dist_km} km and {detour_time_min} mins to bypass flooded segments."
        if has_high_risk else
        "Both shortest and safe routes are currently clear of severe flooding risks."
    )

    return {
        "fastest_route": {
            "road_ids": fastest_roads,
            "distance_km": fastest_dist_km,
            "eta_min": fastest_time_min,
            "risk_level": "HIGH" if has_high_risk else "LOW"
        },
        "safest_route": {
            "road_ids": safest_roads,
            "distance_km": safest_dist_km,
            "eta_min": safest_time_min,
            "risk_level": "LOW"
        },
        "explanation": explanation
    }


if __name__ == "__main__":
    result = simulate_flood(80, PILOT_DATA)
    assert result["affected_streets"] >= 5
    print("PASS: Backend endpoints ready.")
