import unittest
import copy
import sys
from pathlib import Path

# Ensure backend root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import simulate_flood, find_route, PILOT_DATA, RouteRequest

class TestPhysicsRegression(unittest.TestCase):
    def setUp(self):
        self.pilot = copy.deepcopy(PILOT_DATA)

    def test_01_zero_rainfall_zero_runoff(self):
        result = simulate_flood(0.0, self.pilot)
        self.assertEqual(result["mass_balance"]["generated_runoff_m3_hr"], 0.0)

    def test_02_zero_rainfall_zero_surface_water(self):
        result = simulate_flood(0.0, self.pilot)
        self.assertEqual(result["max_depth_cm"], 0.0)
        for road in result["roads"]["features"]:
            self.assertEqual(road["properties"]["flood_depth_cm"], 0.0)

    def test_03_increasing_rainfall_cannot_decrease_runoff(self):
        res40 = simulate_flood(40.0, self.pilot)
        res80 = simulate_flood(80.0, self.pilot)
        self.assertGreaterEqual(
            res80["mass_balance"]["generated_runoff_m3_hr"],
            res40["mass_balance"]["generated_runoff_m3_hr"]
        )

    def test_04_increasing_rainfall_cannot_decrease_peak_depth(self):
        res40 = simulate_flood(40.0, self.pilot)
        res80 = simulate_flood(80.0, self.pilot)
        self.assertGreaterEqual(res80["max_depth_cm"], res40["max_depth_cm"])

    def test_05_increasing_drainage_capacity_cannot_increase_overflow(self):
        low_cap_pilot = copy.deepcopy(self.pilot)
        high_cap_pilot = copy.deepcopy(self.pilot)

        for n in low_cap_pilot["nodes"]:
            n["capacity_m3_hr"] = 100.0
        for e in low_cap_pilot["edges"]:
            e["diameter_m"] = 0.3

        for n in high_cap_pilot["nodes"]:
            n["capacity_m3_hr"] = 10000.0
        for e in high_cap_pilot["edges"]:
            e["diameter_m"] = 2.0

        res_low = simulate_flood(80.0, low_cap_pilot)
        res_high = simulate_flood(80.0, high_cap_pilot)

        self.assertLessEqual(
            res_high["mass_balance"]["surface_overflow_m3_hr"],
            res_low["mass_balance"]["surface_overflow_m3_hr"]
        )

    def test_06_zero_capacity_produces_overflow(self):
        zero_cap_pilot = copy.deepcopy(self.pilot)
        for n in zero_cap_pilot["nodes"]:
            n["capacity_m3_hr"] = 0.0
        for e in zero_cap_pilot["edges"]:
            e["diameter_m"] = 0.01

        res = simulate_flood(50.0, zero_cap_pilot)
        self.assertGreater(res["mass_balance"]["surface_overflow_m3_hr"], 0.0)

    def test_07_depth_is_non_negative(self):
        res = simulate_flood(80.0, self.pilot)
        for road in res["roads"]["features"]:
            self.assertGreaterEqual(road["properties"]["flood_depth_cm"], 0.0)

    def test_08_volume_is_non_negative(self):
        res = simulate_flood(80.0, self.pilot)
        for road in res["roads"]["features"]:
            self.assertGreaterEqual(road["properties"]["surface_water_volume_m3"], 0.0)
        for node in res["nodes"]:
            self.assertGreaterEqual(node["inflow_m3_hr"], 0.0)
            self.assertGreaterEqual(node["outflow_m3_hr"], 0.0)

    def test_09_mass_balance_conservation(self):
        res = simulate_flood(80.0, self.pilot)
        mb = res["mass_balance"]
        self.assertLessEqual(abs(mb["unaccounted_m3_hr"]), 1e-4)

    def test_10_overflow_allocation_sums_to_total_overflow(self):
        res = simulate_flood(80.0, self.pilot)
        total_node_overflow = res["mass_balance"]["surface_overflow_m3_hr"]
        total_road_contributing_overflow = sum(
            r["properties"]["contributing_overflow_m3_hr"]
            for r in res["roads"]["features"]
        )
        self.assertAlmostEqual(total_node_overflow, total_road_contributing_overflow, places=1)

    def test_11_downstream_flow_never_exceeds_pipe_capacity(self):
        res = simulate_flood(80.0, self.pilot)
        for edge in res["edges"]:
            self.assertLessEqual(edge["outflow_m3_hr"], edge["capacity_m3_hr"] + 1e-2)

    def test_12_outfall_discharge_is_non_negative(self):
        res = simulate_flood(80.0, self.pilot)
        self.assertGreaterEqual(res["mass_balance"]["drainage_outflow_m3_hr"], 0.0)

    def test_13_deterministic_simulation(self):
        res1 = simulate_flood(80.0, self.pilot)
        res2 = simulate_flood(80.0, self.pilot)
        self.assertEqual(res1, res2)

    def test_14_deterministic_routing(self):
        req = RouteRequest(source_road_id="R-04", destination_road_id="R-12", rainfall_mm_hr=80.0)
        r1 = find_route(req)
        r2 = find_route(req)
        self.assertEqual(r1, r2)

    def test_15_model_domain_not_equal_to_map_extent(self):
        from main import MAP_EXTENT_AREA_M2, MODEL_DOMAIN_AREA_M2, DRAINAGE_SERVICE_AREA_M2, CATCHMENT_AREA_M2_PER_NODE, NODE_COUNT
        self.assertNotEqual(MAP_EXTENT_AREA_M2, MODEL_DOMAIN_AREA_M2)
        self.assertEqual(MODEL_DOMAIN_AREA_M2, 750000.0)
        self.assertEqual(DRAINAGE_SERVICE_AREA_M2, MODEL_DOMAIN_AREA_M2)
        self.assertAlmostEqual(CATCHMENT_AREA_M2_PER_NODE * NODE_COUNT, MODEL_DOMAIN_AREA_M2, places=2)

    def test_16_no_global_storage_multiplier_and_explicit_cells(self):
        import main
        self.assertFalse(hasattr(main, 'URBAN_STORAGE_BUFFER_RATIO'))
        self.assertTrue(hasattr(main, 'SYNTHETIC_STORAGE_CELLS'))
        for cell in main.SYNTHETIC_STORAGE_CELLS:
            self.assertGreater(cell["area_m2"], 0.0)
            self.assertEqual(cell["source_type"], "SYNTHETIC")

    def test_17_route_explanation_mathematically_consistent(self):
        req = RouteRequest(source_road_id="R-04", destination_road_id="R-12", rainfall_mm_hr=80.0)
        res = find_route(req)
        fastest_d = res["fastest_route"]["distance_km"]
        safest_d = res["safest_route"]["distance_km"]
        detour_d = round(max(0.0, safest_d - fastest_d), 2)
        detour_t = round(max(0.0, res["safest_route"]["eta_min"] - res["fastest_route"]["eta_min"]), 1)
        
        self.assertIn(f"adds ~{detour_d} km", res["explanation"])
        self.assertIn(f"{detour_t} mins", res["explanation"])

    def test_18_exposure_not_presented_as_observed_population(self):
        res = simulate_flood(80.0, self.pilot)
        self.assertEqual(res["exposure_method"], "synthetic_road_density_heuristic")
        self.assertIn("flooded_surface_area_m2", res)

    def test_19_increasing_rainfall_increases_generated_runoff(self):
        r40 = simulate_flood(40.0, self.pilot)["mass_balance"]["generated_runoff_m3_hr"]
        r80 = simulate_flood(80.0, self.pilot)["mass_balance"]["generated_runoff_m3_hr"]
        r120 = simulate_flood(120.0, self.pilot)["mass_balance"]["generated_runoff_m3_hr"]
        self.assertGreater(r80, r40)
        self.assertGreater(r120, r80)

    def test_20_simulation_domain_metadata_present(self):
        res = simulate_flood(80.0, self.pilot)
        self.assertIn("simulation_domain", res)
        domain = res["simulation_domain"]
        self.assertEqual(domain["domain_name"], "Synthetic Kurla Prototype Catchment")
        self.assertEqual(domain["model_domain_area_m2"], 750000.0)

    def test_21_node_road_snapping_tolerance(self):
        from main import PILOT_DATA
        nodes = PILOT_DATA["nodes"]
        roads = PILOT_DATA["roads"]

        # Collect all road coordinates
        road_vertices = set()
        for r in roads:
            for coords in r["geometry"]["coordinates"]:
                road_vertices.add((coords[1], coords[0]))  # (lat, lon)

        for node in nodes:
            # Check if node lat/lon is exactly on a road vertex
            node_pt = (node["lat"], node["lon"])
            self.assertIn(node_pt, road_vertices, f"Node {node['id']} is not snapped to a road vertex!")

    def test_22_edge_node_topology_consistency(self):
        from main import PILOT_DATA
        node_coords = {n["id"]: (n["lat"], n["lon"]) for n in PILOT_DATA["nodes"]}
        for edge in PILOT_DATA["edges"]:
            self.assertIn(edge["from_node"], node_coords)
            self.assertIn(edge["to_node"], node_coords)

    def test_23_node_graph_connectivity(self):
        from main import PILOT_DATA
        edges = PILOT_DATA["edges"]
        connected_nodes = set()
        for e in edges:
            connected_nodes.add(e["from_node"])
            connected_nodes.add(e["to_node"])

        for node in PILOT_DATA["nodes"]:
            self.assertIn(node["id"], connected_nodes, f"Node {node['id']} is disconnected!")

    def test_24_all_features_inside_simulation_domain(self):
        from main import PILOT_DATA, MODEL_DOMAIN_BOUNDS
        b = MODEL_DOMAIN_BOUNDS
        for node in PILOT_DATA["nodes"]:
            self.assertTrue(b["lat_min"] <= node["lat"] <= b["lat_max"])
            self.assertTrue(b["lon_min"] <= node["lon"] <= b["lon_max"])

        for road in PILOT_DATA["roads"]:
            for coords in road["geometry"]["coordinates"]:
                lon, lat = coords[0], coords[1]
                self.assertTrue(b["lat_min"] <= lat <= b["lat_max"])
                self.assertTrue(b["lon_min"] <= lon <= b["lon_max"])

if __name__ == "__main__":
    unittest.main()
