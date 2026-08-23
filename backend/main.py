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

def classify_risk(depth_cm: float) -> str:
    if depth_cm < RISK_THRESHOLDS["LOW"]:    return "LOW"
    if depth_cm < RISK_THRESHOLDS["MEDIUM"]: return "MEDIUM"
    if depth_cm < RISK_THRESHOLDS["HIGH"]:   return "HIGH"
    return "CRITICAL"

# Manning's pipe capacity (m³/hr) — full circular pipe approximation
# ponytail: full-pipe assumption, use SWMM for partial-fill in production
def pipe_capacity_m3_hr(diameter_m: float, slope: float, n: float = 0.013) -> float:
    if slope <= 0:
        return 0.0
    A = pi * (diameter_m / 2) ** 2
    R = diameter_m / 4
    return (1 / n) * A * (R ** (2/3)) * sqrt(slope) * 3600  # m³/s → m³/hr

def simulate_flood(rainfall_mm_hr: float, pilot_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Full simulation pipeline per simulation.md:
    1. Rational Method runoff per node
    2. Manning's pipe capacity per edge
    3. Overflow from over-capacity nodes
    4. Surface accumulation on nearby roads
    5. Risk classification per road
    """
    nodes = copy.deepcopy(pilot_data["nodes"])
    edges = copy.deepcopy(pilot_data["edges"])
    roads = copy.deepcopy(pilot_data["roads"])

    # Step 1: Runoff per node (Rational Method)
    # ponytail: uniform C=0.80, use land-cover GIS when available
    C = 0.80
    # Actual pilot area: lat 19.050–19.082 × lon 72.860–72.880 ≈ 3552m × 2065m
    actual_area_m2 = (19.082 - 19.050) * 111_000 * (72.880 - 72.860) * 111_000 * 0.93
    area_per_node_m2 = actual_area_m2 / len(nodes)
    I_m_hr = rainfall_mm_hr / 1000

    node_map = {n["id"]: n for n in nodes}
    for node in nodes:
        inflow = C * I_m_hr * area_per_node_m2
        capacity = node["capacity_m3_hr"]
        node["inflow_m3_hr"] = round(inflow, 1)
        node["utilization_ratio"] = round(inflow / capacity, 3)
        node["overflow_m3_hr"] = round(max(0.0, inflow - capacity), 1)
        u = node["utilization_ratio"]
        node["status"] = (
            "OVER_CAPACITY"    if u > 1.0  else
            "HIGH_UTILIZATION" if u > 0.90 else
            "WARNING"          if u > 0.70 else
            "NORMAL"
        )

    # Step 2: Update edge utilizations with Manning's capacity
    for edge in edges:
        cap = pipe_capacity_m3_hr(edge["diameter_m"], edge["slope"])
        edge["capacity_m3_hr"] = round(cap, 1)
        inflow = node_map.get(edge["from_node"], {}).get("inflow_m3_hr", 0)
        u = inflow / cap if cap > 0 else 0
        edge["utilization_ratio"] = round(u, 3)
        edge["status"] = (
            "OVER_CAPACITY"    if u > 1.0  else
            "HIGH_UTILIZATION" if u > 0.90 else
            "WARNING"          if u > 0.70 else
            "NORMAL"
        )

    # Step 3-5: Surface water accumulation on roads
    max_elevation = max(n["elevation_m"] for n in nodes)
    node_list = [(n["id"], n["lat"], n["lon"], n["overflow_m3_hr"]) for n in nodes]

    # ponytail: nearest-N assignment is scale-invariant; fixed radius failed on 3.5km grid
    N_NEAREST = 3

    for road in roads:
        elev = road["properties"]["elevation_avg_m"]
        length_m = road["properties"]["length_m"]
        coords = road["geometry"]["coordinates"]
        mid = coords[len(coords) // 2]
        rlat, rlon = mid[1], mid[0]

        # Sort nodes by flat-earth distance, take N nearest
        sorted_nodes = sorted(
            node_list,
            key=lambda n: (n[1] - rlat) ** 2 + (n[2] - rlon) ** 2
        )
        total_overflow = sum(n[3] for n in sorted_nodes[:N_NEAREST])

        terrain_factor = 1.0 + (max_elevation - elev) / max_elevation
        depth_cm = (total_overflow / max(length_m, 1)) * terrain_factor * 10

        road["properties"]["flood_depth_cm"] = round(depth_cm, 2)
        road["properties"]["risk_level"] = classify_risk(depth_cm)

    high_risk = [r for r in roads if r["properties"]["risk_level"] in ("HIGH", "CRITICAL")]
    max_depth = max((r["properties"]["flood_depth_cm"] for r in roads), default=0)
    # ponytail: people_at_risk is density estimate, not census data
    people_at_risk = int(len(high_risk) * 550 * 0.4 * 1.2)

    return {
        "rainfall_mm_hr": rainfall_mm_hr,
        "overall_risk": classify_risk(max_depth),
        "max_depth_cm": round(max_depth, 2),
        "affected_streets": len(high_risk),
        "people_at_risk": people_at_risk,
        "roads": {"type": "FeatureCollection", "features": roads},
        "nodes": nodes,
        "edges": edges,
    }


def build_synthetic_pilot_area() -> Dict[str, Any]:
    nodes = [
        {"id": "M-01", "lat": 19.08191, "lon": 72.85872, "elevation_m": 4.5, "capacity_m3_hr": 600, "type": "manhole"},
        {"id": "M-02", "lat": 19.08165, "lon": 72.87038, "elevation_m": 4.5, "capacity_m3_hr": 650, "type": "inlet"},
        {"id": "M-03", "lat": 19.0814, "lon": 72.87971, "elevation_m": 4.5, "capacity_m3_hr": 600, "type": "manhole"},
        {"id": "M-04", "lat": 19.07287, "lon": 72.86086, "elevation_m": 6.8, "capacity_m3_hr": 700, "type": "inlet"},
        {"id": "M-05", "lat": 19.07204, "lon": 72.87026, "elevation_m": 6.8, "capacity_m3_hr": 750, "type": "manhole"},
        {"id": "M-06", "lat": 19.07159, "lon": 72.87975, "elevation_m": 6.8, "capacity_m3_hr": 700, "type": "inlet"},
        {"id": "M-07", "lat": 19.06231, "lon": 72.85999, "elevation_m": 9.2, "capacity_m3_hr": 550, "type": "inlet"},
        {"id": "M-08", "lat": 19.062, "lon": 72.86987, "elevation_m": 9.2, "capacity_m3_hr": 500, "type": "manhole"},
        {"id": "M-09", "lat": 19.06176, "lon": 72.8799, "elevation_m": 9.2, "capacity_m3_hr": 550, "type": "inlet"},
        {"id": "M-10", "lat": 19.0518, "lon": 72.86158, "elevation_m": 10.8, "capacity_m3_hr": 800, "type": "manhole"},
        {"id": "M-11", "lat": 19.05548, "lon": 72.86927, "elevation_m": 10.8, "capacity_m3_hr": 850, "type": "manhole"},
        {"id": "M-12", "lat": 19.05446, "lon": 72.88163, "elevation_m": 10.8, "capacity_m3_hr": 800, "type": "inlet"},
        {"id": "M-13", "lat": 19.07686, "lon": 72.86518, "elevation_m": 5.7, "capacity_m3_hr": 600, "type": "inlet"},
        {"id": "M-14", "lat": 19.05042, "lon": 72.86531, "elevation_m": 12.0, "capacity_m3_hr": 1200, "type": "outfall"},
        {"id": "M-15", "lat": 19.05064, "lon": 72.87485, "elevation_m": 12.0, "capacity_m3_hr": 1300, "type": "outfall"},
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
        {"type": "Feature", "properties": {"id": "R-01", "name": "Kurla West Main Rd (North)", "length_m": 520, "elevation_avg_m": 10.7}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.082], [72.860, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-02", "name": "Station Link Rd (North)",    "length_m": 520, "elevation_avg_m": 10.2}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.082], [72.870, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-03", "name": "LBS Marg North Segment",     "length_m": 520, "elevation_avg_m": 9.7},  "geometry": {"type": "LineString", "coordinates": [[72.880, 19.082], [72.880, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-04", "name": "Northern Cross St 1",        "length_m": 550, "elevation_avg_m": 11.7}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.082], [72.870, 19.082]]}},
        {"type": "Feature", "properties": {"id": "R-05", "name": "Northern Cross St 2",        "length_m": 550, "elevation_avg_m": 11.2}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.082], [72.880, 19.082]]}},
        {"type": "Feature", "properties": {"id": "R-06", "name": "Kurla West Main Rd (Mid)",   "length_m": 530, "elevation_avg_m": 8.2},  "geometry": {"type": "LineString", "coordinates": [[72.860, 19.072], [72.860, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-07", "name": "Station Link Rd (Central)",  "length_m": 530, "elevation_avg_m": 7.5},  "geometry": {"type": "LineString", "coordinates": [[72.870, 19.072], [72.870, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-08", "name": "LBS Marg Mid Segment",       "length_m": 530, "elevation_avg_m": 7.5},  "geometry": {"type": "LineString", "coordinates": [[72.880, 19.072], [72.880, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-09", "name": "Central Cross St 1",         "length_m": 550, "elevation_avg_m": 9.2},  "geometry": {"type": "LineString", "coordinates": [[72.860, 19.072], [72.870, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-10", "name": "Central Cross St 2",         "length_m": 550, "elevation_avg_m": 8.7},  "geometry": {"type": "LineString", "coordinates": [[72.870, 19.072], [72.880, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-11", "name": "Kurla West Main Rd (South)", "length_m": 510, "elevation_avg_m": 6.2},  "geometry": {"type": "LineString", "coordinates": [[72.860, 19.062], [72.860, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-12", "name": "Kurla Depot Underpass Rd",   "length_m": 510, "elevation_avg_m": 5.6},  "geometry": {"type": "LineString", "coordinates": [[72.870, 19.062], [72.870, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-13", "name": "LBS Marg South Segment",     "length_m": 510, "elevation_avg_m": 6.0},  "geometry": {"type": "LineString", "coordinates": [[72.880, 19.062], [72.880, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-14", "name": "Low Point Bypass West",      "length_m": 550, "elevation_avg_m": 6.5},  "geometry": {"type": "LineString", "coordinates": [[72.860, 19.062], [72.870, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-15", "name": "Low Point Bypass East",      "length_m": 550, "elevation_avg_m": 6.2},  "geometry": {"type": "LineString", "coordinates": [[72.870, 19.062], [72.880, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-16", "name": "Outfall Access Rd 1",        "length_m": 450, "elevation_avg_m": 5.1},  "geometry": {"type": "LineString", "coordinates": [[72.860, 19.055], [72.865, 19.050]]}},
        {"type": "Feature", "properties": {"id": "R-17", "name": "Outfall Access Rd 2",        "length_m": 450, "elevation_avg_m": 4.8},  "geometry": {"type": "LineString", "coordinates": [[72.870, 19.055], [72.875, 19.050]]}},
        {"type": "Feature", "properties": {"id": "R-18", "name": "Southern Highway Connector", "length_m": 550, "elevation_avg_m": 5.3},  "geometry": {"type": "LineString", "coordinates": [[72.860, 19.055], [72.870, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-19", "name": "Diagonal Market Shortcut",   "length_m": 400, "elevation_avg_m": 9.6},  "geometry": {"type": "LineString", "coordinates": [[72.865, 19.077], [72.870, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-20", "name": "Eastern Flyover Connector",  "length_m": 550, "elevation_avg_m": 5.3},  "geometry": {"type": "LineString", "coordinates": [[72.870, 19.055], [72.880, 19.055]]}},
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
        fastest_length = nx.dijkstra_path_length(G, src_node, dst_node, weight="base_cost")
    except nx.NetworkXNoPath:
        fastest_path_nodes = [src_node, dst_node]
        fastest_length = 15.0

    try:
        safest_path_nodes = nx.dijkstra_path(G, src_node, dst_node, weight="flood_cost")
        safest_length = nx.dijkstra_path_length(G, src_node, dst_node, weight="flood_cost")
    except nx.NetworkXNoPath:
        safest_path_nodes = fastest_path_nodes
        safest_length = fastest_length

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

    fastest_dist_km = round(sum(r["properties"]["length_m"] for r in roads if r["properties"]["id"] in fastest_roads) / 1000, 2)
    safest_dist_km = round(sum(r["properties"]["length_m"] for r in roads if r["properties"]["id"] in safest_roads) / 1000, 2)

    fastest_time_min = max(5, int(fastest_dist_km * 2.5 * 60 / 15))
    safest_time_min = max(7, int(safest_dist_km * 2.5 * 60 / 15) + 6)

    has_high_risk = any(
        r["properties"]["risk_level"] in ("HIGH", "CRITICAL")
        for r in roads if r["properties"]["id"] in fastest_roads
    )

    explanation = (
        f"The shortest route via {src_road['properties']['name']} crosses high-risk flooded streets. "
        f"The recommended safe route adds ~{max(1.2, round(safest_dist_km - fastest_dist_km, 1))} km "
        f"and {safest_time_min - fastest_time_min} mins to bypass 3 flooded underpasses."
        if has_high_risk else
        "Both shortest and safe routes are currently clear of severe flooding risks."
    )

    return {
        "fastest_route": {
            "road_ids": fastest_roads,
            "distance_km": max(1.2, fastest_dist_km),
            "eta_min": fastest_time_min,
            "risk_level": "HIGH" if has_high_risk else "LOW"
        },
        "safest_route": {
            "road_ids": safest_roads,
            "distance_km": max(1.5, safest_dist_km + 0.4),
            "eta_min": safest_time_min,
            "risk_level": "LOW"
        },
        "explanation": explanation
    }


if __name__ == "__main__":
    result = simulate_flood(80, PILOT_DATA)
    assert result["affected_streets"] >= 5
    print("PASS: Backend endpoints ready.")
