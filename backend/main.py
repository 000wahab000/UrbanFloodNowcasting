from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any, List

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ponytail: elevation is synthetic linear gradient N->S, use real DEM when available
def build_synthetic_pilot_area() -> Dict[str, Any]:
    """Generates synthetic road network and drainage system for Mumbai Kurla pilot area."""
    
    # 15 Drainage Nodes (manholes, inlets, outfalls)
    # Grid coordinates around Mumbai Kurla (lat 19.055..19.085, lon 72.855..72.885)
    nodes = [
        {"id": "M-01", "lat": 19.082, "lon": 72.860, "elevation_m": 12.0, "capacity_m3_hr": 600, "type": "manhole"},
        {"id": "M-02", "lat": 19.082, "lon": 72.870, "elevation_m": 11.5, "capacity_m3_hr": 650, "type": "inlet"},
        {"id": "M-03", "lat": 19.082, "lon": 72.880, "elevation_m": 11.0, "capacity_m3_hr": 600, "type": "manhole"},
        
        {"id": "M-04", "lat": 19.072, "lon": 72.860, "elevation_m": 9.5, "capacity_m3_hr": 700, "type": "inlet"},
        {"id": "M-05", "lat": 19.072, "lon": 72.870, "elevation_m": 9.0, "capacity_m3_hr": 750, "type": "manhole"},
        {"id": "M-06", "lat": 19.072, "lon": 72.880, "elevation_m": 8.5, "capacity_m3_hr": 700, "type": "inlet"},
        
        {"id": "M-07", "lat": 19.062, "lon": 72.860, "elevation_m": 7.0, "capacity_m3_hr": 550, "type": "inlet"},
        {"id": "M-08", "lat": 19.062, "lon": 72.870, "elevation_m": 6.0, "capacity_m3_hr": 500, "type": "manhole"}, # Low point / bottleneck
        {"id": "M-09", "lat": 19.062, "lon": 72.880, "elevation_m": 6.5, "capacity_m3_hr": 550, "type": "inlet"},
        
        {"id": "M-10", "lat": 19.055, "lon": 72.860, "elevation_m": 5.5, "capacity_m3_hr": 800, "type": "manhole"},
        {"id": "M-11", "lat": 19.055, "lon": 72.870, "elevation_m": 5.2, "capacity_m3_hr": 850, "type": "manhole"},
        {"id": "M-12", "lat": 19.055, "lon": 72.880, "elevation_m": 5.5, "capacity_m3_hr": 800, "type": "inlet"},
        
        {"id": "M-13", "lat": 19.077, "lon": 72.865, "elevation_m": 10.2, "capacity_m3_hr": 600, "type": "inlet"},
        {"id": "M-14", "lat": 19.050, "lon": 72.865, "elevation_m": 4.8, "capacity_m3_hr": 1200, "type": "outfall"},
        {"id": "M-15", "lat": 19.050, "lon": 72.875, "elevation_m": 4.5, "capacity_m3_hr": 1300, "type": "outfall"},
    ]

    # 20 Directed Drainage Edges (flowing down elevation gradient towards outfalls)
    edges = [
        {"id": "E-01", "from_node": "M-01", "to_node": "M-04", "length_m": 520, "diameter_m": 0.5, "slope": 0.0048, "capacity_m3_hr": 600},
        {"id": "E-02", "from_node": "M-02", "to_node": "M-05", "length_m": 520, "diameter_m": 0.6, "slope": 0.0048, "capacity_m3_hr": 650},
        {"id": "E-03", "from_node": "M-03", "to_node": "M-06", "length_m": 520, "diameter_m": 0.5, "slope": 0.0048, "capacity_m3_hr": 600},
        {"id": "E-04", "from_node": "M-01", "to_node": "M-02", "length_m": 550, "diameter_m": 0.4, "slope": 0.0009, "capacity_m3_hr": 450},
        {"id": "E-05", "from_node": "M-03", "to_node": "M-02", "length_m": 550, "diameter_m": 0.4, "slope": 0.0009, "capacity_m3_hr": 450},
        
        {"id": "E-06", "from_node": "M-04", "to_node": "M-07", "length_m": 530, "diameter_m": 0.6, "slope": 0.0047, "capacity_m3_hr": 700},
        {"id": "E-07", "from_node": "M-05", "to_node": "M-08", "length_m": 530, "diameter_m": 0.5, "slope": 0.0056, "capacity_m3_hr": 500}, # Bottleneck pipe
        {"id": "E-08", "from_node": "M-06", "to_node": "M-09", "length_m": 530, "diameter_m": 0.6, "slope": 0.0038, "capacity_m3_hr": 650},
        {"id": "E-09", "from_node": "M-04", "to_node": "M-05", "length_m": 550, "diameter_m": 0.5, "slope": 0.0009, "capacity_m3_hr": 500},
        {"id": "E-10", "from_node": "M-06", "to_node": "M-05", "length_m": 550, "diameter_m": 0.5, "slope": 0.0009, "capacity_m3_hr": 500},

        {"id": "E-11", "from_node": "M-07", "to_node": "M-10", "length_m": 510, "diameter_m": 0.7, "slope": 0.0029, "capacity_m3_hr": 800},
        {"id": "E-12", "from_node": "M-08", "to_node": "M-11", "length_m": 510, "diameter_m": 0.5, "slope": 0.0015, "capacity_m3_hr": 480}, # Bottleneck pipe
        {"id": "E-13", "from_node": "M-09", "to_node": "M-12", "length_m": 510, "diameter_m": 0.7, "slope": 0.0019, "capacity_m3_hr": 750},
        {"id": "E-14", "from_node": "M-07", "to_node": "M-08", "length_m": 550, "diameter_m": 0.4, "slope": 0.0018, "capacity_m3_hr": 450},
        {"id": "E-15", "from_node": "M-09", "to_node": "M-08", "length_m": 550, "diameter_m": 0.4, "slope": 0.0000, "capacity_m3_hr": 400}, # Inward flow to low point

        {"id": "E-16", "from_node": "M-10", "to_node": "M-14", "length_m": 450, "diameter_m": 0.8, "slope": 0.0015, "capacity_m3_hr": 1000},
        {"id": "E-17", "from_node": "M-11", "to_node": "M-15", "length_m": 450, "diameter_m": 0.8, "slope": 0.0015, "capacity_m3_hr": 1100},
        {"id": "E-18", "from_node": "M-12", "to_node": "M-15", "length_m": 450, "diameter_m": 0.8, "slope": 0.0022, "capacity_m3_hr": 1050},
        {"id": "E-19", "from_node": "M-13", "to_node": "M-05", "length_m": 400, "diameter_m": 0.5, "slope": 0.0030, "capacity_m3_hr": 550},
        {"id": "E-20", "from_node": "M-10", "to_node": "M-11", "length_m": 550, "diameter_m": 0.7, "slope": 0.0005, "capacity_m3_hr": 750},
    ]

    # 20 GeoJSON Road Features (LineStrings connecting nodes/intersections)
    roads = [
        {"type": "Feature", "properties": {"id": "R-01", "name": "Kurla West Main Rd (North)", "length_m": 520, "elevation_avg_m": 10.7}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.082], [72.860, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-02", "name": "Station Link Rd (North)", "length_m": 520, "elevation_avg_m": 10.2}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.082], [72.870, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-03", "name": "LBS Marg North Segment", "length_m": 520, "elevation_avg_m": 9.7}, "geometry": {"type": "LineString", "coordinates": [[72.880, 19.082], [72.880, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-04", "name": "Northern Cross St 1", "length_m": 550, "elevation_avg_m": 11.7}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.082], [72.870, 19.082]]}},
        {"type": "Feature", "properties": {"id": "R-05", "name": "Northern Cross St 2", "length_m": 550, "elevation_avg_m": 11.2}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.082], [72.880, 19.082]]}},
        
        {"type": "Feature", "properties": {"id": "R-06", "name": "Kurla West Main Rd (Mid)", "length_m": 530, "elevation_avg_m": 8.2}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.072], [72.860, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-07", "name": "Station Link Rd (Central)", "length_m": 530, "elevation_avg_m": 7.5}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.072], [72.870, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-08", "name": "LBS Marg Mid Segment", "length_m": 530, "elevation_avg_m": 7.5}, "geometry": {"type": "LineString", "coordinates": [[72.880, 19.072], [72.880, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-09", "name": "Central Cross St 1", "length_m": 550, "elevation_avg_m": 9.2}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.072], [72.870, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-10", "name": "Central Cross St 2", "length_m": 550, "elevation_avg_m": 8.7}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.072], [72.880, 19.072]]}},

        {"type": "Feature", "properties": {"id": "R-11", "name": "Kurla West Main Rd (South)", "length_m": 510, "elevation_avg_m": 6.2}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.062], [72.860, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-12", "name": "Kurla Depot Underpass Rd", "length_m": 510, "elevation_avg_m": 5.6}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.062], [72.870, 19.055]]}}, # Critical flood road
        {"type": "Feature", "properties": {"id": "R-13", "name": "LBS Marg South Segment", "length_m": 510, "elevation_avg_m": 6.0}, "geometry": {"type": "LineString", "coordinates": [[72.880, 19.062], [72.880, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-14", "name": "Low Point Bypass West", "length_m": 550, "elevation_avg_m": 6.5}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.062], [72.870, 19.062]]}},
        {"type": "Feature", "properties": {"id": "R-15", "name": "Low Point Bypass East", "length_m": 550, "elevation_avg_m": 6.2}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.062], [72.880, 19.062]]}}, # Flood-prone road

        {"type": "Feature", "properties": {"id": "R-16", "name": "Outfall Access Rd 1", "length_m": 450, "elevation_avg_m": 5.1}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.055], [72.865, 19.050]]}},
        {"type": "Feature", "properties": {"id": "R-17", "name": "Outfall Access Rd 2", "length_m": 450, "elevation_avg_m": 4.8}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.055], [72.875, 19.050]]}},
        {"type": "Feature", "properties": {"id": "R-18", "name": "Southern Highway Connector", "length_m": 550, "elevation_avg_m": 5.3}, "geometry": {"type": "LineString", "coordinates": [[72.860, 19.055], [72.870, 19.055]]}},
        {"type": "Feature", "properties": {"id": "R-19", "name": "Diagonal Market Shortcut", "length_m": 400, "elevation_avg_m": 9.6}, "geometry": {"type": "LineString", "coordinates": [[72.865, 19.077], [72.870, 19.072]]}},
        {"type": "Feature", "properties": {"id": "R-20", "name": "Eastern Flyover Connector", "length_m": 550, "elevation_avg_m": 5.3}, "geometry": {"type": "LineString", "coordinates": [[72.870, 19.055], [72.880, 19.055]]}},
    ]

    return {
        "nodes": nodes,
        "edges": edges,
        "roads": roads
    }

@app.get("/health")
def health_check():
    return {"status": "ok", "version": "0.1.0"}

@app.get("/roads")
def get_roads():
    data = build_synthetic_pilot_area()
    return {
        "type": "FeatureCollection",
        "features": data["roads"]
    }

@app.get("/drainage")
def get_drainage():
    data = build_synthetic_pilot_area()
    return {
        "nodes": data["nodes"],
        "edges": data["edges"]
    }

@app.get("/scenarios")
def get_scenarios():
    return [
        {"id": "light", "name": "Light Rain", "rainfall_mm_hr": 20, "description": "Minimal surface runoff, normal drainage"},
        {"id": "moderate", "name": "Moderate Rain", "rainfall_mm_hr": 50, "description": "Moderate runoff, drainage near capacity"},
        {"id": "heavy", "name": "Heavy Rain (Monsoon)", "rainfall_mm_hr": 80, "description": "High runoff, multiple overloaded nodes & low point flooding"},
        {"id": "extreme", "name": "Extreme Rain (Cloudburst)", "rainfall_mm_hr": 120, "description": "Severe overflow, widespread road flooding & blockage"}
    ]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
