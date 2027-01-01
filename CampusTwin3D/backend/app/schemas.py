from pydantic import BaseModel, Field
from typing import Optional


class RoomOut(BaseModel):
    id: str
    floor_id: str
    building_id: str
    code: str
    name: str
    room_type: str
    capacity: int
    occupancy: int
    temperature_c: float
    co2_ppm: float
    energy_kw: float
    hvac_mode: str
    lighting_pct: int
    grid_x: int
    grid_y: int
    grid_w: int
    grid_h: int

    class Config:
        from_attributes = True


class FloorOut(BaseModel):
    id: str
    building_id: str
    level: int
    name: str
    area_sqm: float
    rooms: list[RoomOut] = []

    class Config:
        from_attributes = True


class AssetOut(BaseModel):
    id: str
    building_id: Optional[str] = None
    name: str
    asset_type: str
    status: str
    power_kw: float
    efficiency_pct: float
    location_label: str

    class Config:
        from_attributes = True


class BuildingOut(BaseModel):
    id: str
    code: str
    name: str
    category: str
    description: str
    floors_count: int
    pos_x: float
    pos_z: float
    width: float
    depth: float
    height: float
    color: str
    has_solar: bool
    solar_capacity_kw: float
    base_energy_kwh: float
    max_occupancy: int
    entrance_node_id: Optional[str] = None
    live_energy_kw: float = 0.0
    live_occupancy: int = 0
    avg_temperature_c: float = 22.0
    avg_co2_ppm: float = 520.0
    is_simulated_demo: bool = True

    class Config:
        from_attributes = True


class BuildingDetailOut(BuildingOut):
    floors: list[FloorOut] = []
    assets: list[AssetOut] = []


class BuildingCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=12)
    name: str = Field(..., min_length=2, max_length=80)
    category: str = "Academic"
    description: str = ""
    floors_count: int = Field(3, ge=1, le=12)
    pos_x: float = 0.0
    pos_z: float = 0.0
    width: float = Field(12.0, ge=4.0, le=35.0)
    depth: float = Field(10.0, ge=4.0, le=35.0)
    height: float = Field(12.0, ge=4.0, le=50.0)
    color: str = "#38bdf8"
    has_solar: bool = True
    solar_capacity_kw: float = 40.0
    base_energy_kwh: float = 110.0
    max_occupancy: int = 200


class BuildingUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    has_solar: Optional[bool] = None
    solar_capacity_kw: Optional[float] = None
    base_energy_kwh: Optional[float] = None
    max_occupancy: Optional[int] = None
    pos_x: Optional[float] = None
    pos_z: Optional[float] = None


class PathNodeOut(BaseModel):
    id: str
    name: str
    node_type: str
    building_id: Optional[str] = None
    pos_x: float
    pos_z: float
    elevation_m: float

    class Config:
        from_attributes = True


class PathEdgeOut(BaseModel):
    id: str
    name: str
    from_node_id: str
    to_node_id: str
    distance_m: float
    is_accessible: bool
    surface_type: str
    slope_pct: float
    is_closed: bool
    closure_reason: str

    class Config:
        from_attributes = True


class PathEdgeCreate(BaseModel):
    name: str
    from_node_id: str
    to_node_id: str
    distance_m: float = Field(..., gt=0)
    is_accessible: bool = True
    surface_type: str = "Paved Walkway"
    slope_pct: float = 1.5
    is_closed: bool = False
    closure_reason: str = ""


class PathEdgeUpdate(BaseModel):
    name: Optional[str] = None
    is_accessible: Optional[bool] = None
    surface_type: Optional[str] = None
    slope_pct: Optional[float] = None
    is_closed: Optional[bool] = None
    closure_reason: Optional[str] = None


class RouteRequest(BaseModel):
    start_node_id: str
    end_node_id: str
    accessible_only: bool = False
    closed_edge_ids: Optional[list[str]] = None


class RouteStepOut(BaseModel):
    edge_id: str
    edge_name: str
    from_node_id: str
    from_name: str
    to_node_id: str
    to_name: str
    distance_m: float
    surface_type: str
    is_accessible: bool
    slope_pct: float
    instruction: str


class RouteResponse(BaseModel):
    found: bool
    accessible_only: bool
    total_distance_m: float
    estimated_walk_min: float
    node_ids: list[str]
    edge_ids: list[str]
    coordinates: list[dict[str, float]]
    steps: list[RouteStepOut]
    warnings: list[str]
    message: str


class SensorOut(BaseModel):
    id: str
    building_id: Optional[str] = None
    room_id: Optional[str] = None
    name: str
    sensor_type: str
    unit: str
    status: str
    current_value: float
    threshold_max: float
    pos_x: float
    pos_y: float
    pos_z: float
    last_updated: str
    is_simulated_demo: bool = True

    class Config:
        from_attributes = True


class SensorCreate(BaseModel):
    building_id: Optional[str] = None
    room_id: Optional[str] = None
    name: str
    sensor_type: str
    unit: str
    status: str = "Online"
    current_value: float = 0.0
    threshold_max: float = 100.0
    pos_x: float = 0.0
    pos_y: float = 4.0
    pos_z: float = 0.0


class SensorUpdate(BaseModel):
    name: Optional[str] = None
    status: Optional[str] = None
    current_value: Optional[float] = None
    threshold_max: Optional[float] = None


class DemoScenarioInject(BaseModel):
    preset: str = Field(..., description="normal | heatwave | peak_lecture | hvac_fault | night_setback")
    building_id: Optional[str] = None


class SimulationInput(BaseModel):
    name: str = "Custom Operations Scenario"
    building_id: Optional[str] = None
    hvac_setpoint_c: float = Field(23.5, ge=18.0, le=28.0)
    hvac_eco_mode: bool = True
    lighting_level_pct: int = Field(65, ge=10, le=100)
    smart_dimming: bool = True
    occupancy_multiplier: float = Field(1.0, ge=0.2, le=1.5)
    schedule_start_hour: int = Field(8, ge=0, le=23)
    schedule_end_hour: int = Field(19, ge=1, le=24)
    weekend_setback: bool = True
    solar_offset_enabled: bool = True
    is_weekend: bool = False


class HourlyComparisonPoint(BaseModel):
    hour: int
    label: str
    baseline_kwh: float
    projected_kwh: float
    solar_generation_kwh: float
    net_grid_kwh: float
    baseline_occupancy: int
    projected_occupancy: int
    projected_temp_c: float


class SimulationOutput(BaseModel):
    scenario_name: str
    scope_label: str
    data_label: str = "SIMULATED DEMO READINGS"
    is_simulated_demo: bool = True
    baseline_total_kwh: float
    projected_total_kwh: float
    net_grid_total_kwh: float
    solar_total_kwh: float
    energy_saved_kwh: float
    savings_pct: float
    co2_avoided_kg: float
    comfort_score: float
    peak_demand_baseline_kw: float
    peak_demand_projected_kw: float
    recommendations: list[str]
    hourly_profile: list[HourlyComparisonPoint]


class TelemetryPointOut(BaseModel):
    hour_index: int
    timestamp_label: str
    energy_kwh: float
    solar_kwh: float
    occupancy: int
    temperature_c: float
    co2_ppm: float
    pm25_ugm3: float
    is_simulated_demo: bool = True
