export type BuildingCategory =
  | "Academic"
  | "Research"
  | "Commons"
  | "Residential"
  | "Utility";

export type ViewTab = "twin" | "dashboard" | "simulator" | "wayfinder" | "manager";

export type OverlayMode = "architectural" | "energy" | "occupancy" | "air_quality";

export interface Room {
  id: string;
  floor_id: string;
  building_id: string;
  code: string;
  name: string;
  room_type: string;
  capacity: number;
  occupancy: number;
  temperature_c: number;
  co2_ppm: number;
  energy_kw: number;
  hvac_mode: string;
  lighting_pct: number;
  grid_x: number;
  grid_y: number;
  grid_w: number;
  grid_h: number;
}

export interface Floor {
  id: string;
  building_id: string;
  level: number;
  name: string;
  area_sqm: number;
  rooms: Room[];
}

export interface CampusAsset {
  id: string;
  building_id: string | null;
  name: string;
  asset_type: string;
  status: string;
  power_kw: number;
  efficiency_pct: number;
  location_label: string;
}

export interface Building {
  id: string;
  code: string;
  name: string;
  category: string;
  description: string;
  floors_count: number;
  pos_x: number;
  pos_z: number;
  width: number;
  depth: number;
  height: number;
  color: string;
  has_solar: boolean;
  solar_capacity_kw: number;
  base_energy_kwh: number;
  max_occupancy: number;
  entrance_node_id: string | null;
  live_energy_kw: number;
  live_occupancy: number;
  avg_temperature_c: number;
  avg_co2_ppm: number;
  is_simulated_demo: boolean;
}

export interface BuildingDetail extends Building {
  floors: Floor[];
  assets: CampusAsset[];
}

export interface PathNode {
  id: string;
  name: string;
  node_type: string;
  building_id: string | null;
  pos_x: number;
  pos_z: number;
  elevation_m: number;
}

export interface PathEdge {
  id: string;
  name: string;
  from_node_id: string;
  to_node_id: string;
  distance_m: number;
  is_accessible: boolean;
  surface_type: string;
  slope_pct: number;
  is_closed: boolean;
  closure_reason: string;
}

export interface RouteStep {
  edge_id: string;
  edge_name: string;
  from_node_id: string;
  from_name: string;
  to_node_id: string;
  to_name: string;
  distance_m: number;
  surface_type: string;
  is_accessible: boolean;
  slope_pct: number;
  instruction: string;
}

export interface RouteResult {
  found: boolean;
  accessible_only: boolean;
  total_distance_m: number;
  estimated_walk_min: number;
  node_ids: string[];
  edge_ids: string[];
  coordinates: { x: number; z: number }[];
  steps: RouteStep[];
  warnings: string[];
  message: string;
}

export interface Sensor {
  id: string;
  building_id: string | null;
  room_id: string | null;
  name: string;
  sensor_type: string;
  unit: string;
  status: string;
  current_value: number;
  threshold_max: number;
  pos_x: number;
  pos_y: number;
  pos_z: number;
  last_updated: string;
  is_simulated_demo: boolean;
}

export interface TelemetryPoint {
  hour_index: number;
  timestamp_label: string;
  energy_kwh: number;
  solar_kwh: number;
  occupancy: number;
  temperature_c: number;
  co2_ppm: number;
  pm25_ugm3: number;
  is_simulated_demo: boolean;
}

export interface DashboardSummary {
  is_simulated_demo: boolean;
  data_label: string;
  kpis: {
    total_energy_kw: number;
    total_solar_kw: number;
    net_grid_kw: number;
    total_occupancy: number;
    total_capacity: number;
    occupancy_pct: number;
    avg_temperature_c: number;
    avg_co2_ppm: number;
    aqi_status: string;
    sensors_online: number;
    sensors_warning: number;
    sensors_offline: number;
    total_sensors: number;
    total_assets: number;
    closed_paths: number;
  };
  building_breakdown: {
    id: string;
    code: string;
    name: string;
    category: string;
    energy_kw: number;
    occupancy: number;
    max_occupancy: number;
    temperature_c: number;
    co2_ppm: number;
  }[];
  timeseries: TelemetryPoint[];
  assets: CampusAsset[];
}

export interface SimulationInput {
  name: string;
  building_id: string | null;
  hvac_setpoint_c: number;
  hvac_eco_mode: boolean;
  lighting_level_pct: number;
  smart_dimming: boolean;
  occupancy_multiplier: number;
  schedule_start_hour: number;
  schedule_end_hour: number;
  weekend_setback: boolean;
  solar_offset_enabled: boolean;
  is_weekend: boolean;
}

export interface HourlyComparisonPoint {
  hour: number;
  label: string;
  baseline_kwh: number;
  projected_kwh: number;
  solar_generation_kwh: number;
  net_grid_kwh: number;
  baseline_occupancy: number;
  projected_occupancy: number;
  projected_temp_c: number;
}

export interface SimulationOutput {
  scenario_name: string;
  scope_label: string;
  data_label: string;
  is_simulated_demo: boolean;
  baseline_total_kwh: number;
  projected_total_kwh: number;
  net_grid_total_kwh: number;
  solar_total_kwh: number;
  energy_saved_kwh: number;
  savings_pct: number;
  co2_avoided_kg: number;
  comfort_score: number;
  peak_demand_baseline_kw: number;
  peak_demand_projected_kw: number;
  recommendations: string[];
  hourly_profile: HourlyComparisonPoint[];
}
