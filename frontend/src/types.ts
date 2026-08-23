export interface RoadFeature {
  type: 'Feature';
  properties: {
    id: string;
    name: string;
    length_m: number;
    elevation_avg_m: number;
    flood_depth_cm?: number;
    risk_level?: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
    /** Road classification (SYNTHETIC — engineering assumption, not surveyed BMC data) */
    road_class?: string;
    /** Effective carriageway width in metres (SYNTHETIC — engineering assumption) */
    effective_width_m?: number;
  };
  geometry: {
    type: 'LineString';
    coordinates: [number, number][]; // [lon, lat]
  };
}

export interface DrainageNode {
  id: string;
  name?: string;
  lat: number;
  lon: number;
  elevation_m: number;
  capacity_m3_hr: number;
  type: 'manhole' | 'inlet' | 'outfall';
  inflow_m3_hr?: number;
  outflow_m3_hr?: number;
  overflow_m3_hr?: number;
  utilization_ratio?: number;
  status?: 'NORMAL' | 'WARNING' | 'HIGH_UTILIZATION' | 'OVER_CAPACITY';
  snapped_road_ids?: string[];
  snap_distance_m?: number;
  catchment_area_m2?: number;
}

export interface DrainageEdge {
  id: string;
  from_node: string;
  to_node: string;
  length_m: number;
  diameter_m: number;
  slope: number;
  capacity_m3_hr: number;
  utilization_ratio?: number;
  status?: 'NORMAL' | 'WARNING' | 'HIGH_UTILIZATION' | 'OVER_CAPACITY';
}

export interface Scenario {
  id: string;
  name: string;
  rainfall_mm_hr: number;
  description: string;
}

export interface HealthStatus {
  status: string;
  version: string;
}

export interface SimulationResult {
  rainfall_mm_hr: number;
  overall_risk: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  max_depth_cm: number;
  affected_streets: number;
  flooded_road_count?: number;
  flooded_road_length_m?: number;
  flooded_surface_area_m2?: number;
  people_at_risk?: number;
  estimated_exposure?: number;
  exposure_method?: string;
  mass_balance?: {
    generated_runoff_m3_hr: number;
    drainage_outflow_m3_hr: number;
    surface_overflow_m3_hr: number;
    unaccounted_m3_hr: number;
  };
  simulation_domain?: {
    domain_name: string;
    map_extent_area_m2: number;
    model_domain_area_m2: number;
    drainage_service_area_m2: number;
    surface_storage_domain_area_m2: number;
    node_density_per_km2: number;
    road_density_km_per_km2: number;
    disclaimer: string;
  };
  roads: {
    type: 'FeatureCollection';
    features: RoadFeature[];
  };
  nodes: DrainageNode[];
  edges: DrainageEdge[];
}

export interface RouteResponse {
  fastest_route: {
    road_ids: string[];
    distance_km: number;
    eta_min: number;
    risk_level: string;
  };
  safest_route: {
    road_ids: string[];
    distance_km: number;
    eta_min: number;
    risk_level: string;
  };
  explanation: string;
}

export interface AlertItem {
  id: string;
  title: string;
  location: string;
  time: string;
  message: string;
  level: 'HIGH' | 'MEDIUM' | 'LOW';
}

export interface MapLayerState {
  roadNetwork: boolean;
  drainageNetwork: boolean;
  floodRisk: boolean;
  waterDepth: boolean;
  satelliteView: boolean;
}
