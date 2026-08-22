export interface RoadFeature {
  type: 'Feature';
  properties: {
    id: string;
    name: string;
    length_m: number;
    elevation_avg_m: number;
    flood_depth_cm?: number;
    risk_level?: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  };
  geometry: {
    type: 'LineString';
    coordinates: [number, number][]; // [lon, lat]
  };
}

export interface DrainageNode {
  id: string;
  lat: number;
  lon: number;
  elevation_m: number;
  capacity_m3_hr: number;
  type: 'manhole' | 'inlet' | 'outfall';
  utilization_ratio?: number;
  overflow_m3_hr?: number;
  status?: 'NORMAL' | 'WARNING' | 'HIGH_UTILIZATION' | 'OVER_CAPACITY';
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
