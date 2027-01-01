from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


class Building(Base):
    __tablename__ = "buildings"

    id = Column(String, primary_key=True, index=True)
    code = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)  # Academic, Research, Residential, Utility, Commons, Admin
    description = Column(Text, default="")
    floors_count = Column(Integer, default=3)
    pos_x = Column(Float, default=0.0)
    pos_z = Column(Float, default=0.0)
    width = Column(Float, default=12.0)
    depth = Column(Float, default=10.0)
    height = Column(Float, default=12.0)
    color = Column(String, default="#38bdf8")
    has_solar = Column(Boolean, default=True)
    solar_capacity_kw = Column(Float, default=45.0)
    base_energy_kwh = Column(Float, default=120.0)
    max_occupancy = Column(Integer, default=250)
    entrance_node_id = Column(String, nullable=True)

    floors = relationship("Floor", back_populates="building", cascade="all, delete-orphan")
    assets = relationship("CampusAsset", back_populates="building", cascade="all, delete-orphan")
    sensors = relationship("Sensor", back_populates="building", cascade="all, delete-orphan")


class Floor(Base):
    __tablename__ = "floors"

    id = Column(String, primary_key=True, index=True)
    building_id = Column(String, ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False)
    level = Column(Integer, nullable=False)
    name = Column(String, nullable=False)
    area_sqm = Column(Float, default=650.0)

    building = relationship("Building", back_populates="floors")
    rooms = relationship("Room", back_populates="floor", cascade="all, delete-orphan")


class Room(Base):
    __tablename__ = "rooms"

    id = Column(String, primary_key=True, index=True)
    floor_id = Column(String, ForeignKey("floors.id", ondelete="CASCADE"), nullable=False)
    building_id = Column(String, ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False)
    code = Column(String, nullable=False)
    name = Column(String, nullable=False)
    room_type = Column(String, nullable=False)  # Lecture Hall, Lab, Server Room, Office, Study, Cafeteria, Mechanical
    capacity = Column(Integer, default=30)
    occupancy = Column(Integer, default=12)
    temperature_c = Column(Float, default=22.4)
    co2_ppm = Column(Float, default=540.0)
    energy_kw = Column(Float, default=4.8)
    hvac_mode = Column(String, default="Auto")
    lighting_pct = Column(Integer, default=75)
    grid_x = Column(Integer, default=0)
    grid_y = Column(Integer, default=0)
    grid_w = Column(Integer, default=1)
    grid_h = Column(Integer, default=1)

    floor = relationship("Floor", back_populates="rooms")


class CampusAsset(Base):
    __tablename__ = "campus_assets"

    id = Column(String, primary_key=True, index=True)
    building_id = Column(String, ForeignKey("buildings.id", ondelete="CASCADE"), nullable=True)
    name = Column(String, nullable=False)
    asset_type = Column(String, nullable=False)  # HVAC Chiller, Solar Array, Smart Meter, Elevator, EV Charger, Air Handler
    status = Column(String, default="Online")  # Online, Warning, Maintenance, Offline
    power_kw = Column(Float, default=8.5)
    efficiency_pct = Column(Float, default=92.0)
    location_label = Column(String, default="Rooftop")

    building = relationship("Building", back_populates="assets")


class PathNode(Base):
    __tablename__ = "path_nodes"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    node_type = Column(String, default="Junction")  # Entrance, Junction, Transit, Landmark
    building_id = Column(String, nullable=True)
    pos_x = Column(Float, nullable=False)
    pos_z = Column(Float, nullable=False)
    elevation_m = Column(Float, default=0.0)


class PathEdge(Base):
    __tablename__ = "path_edges"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    from_node_id = Column(String, ForeignKey("path_nodes.id", ondelete="CASCADE"), nullable=False)
    to_node_id = Column(String, ForeignKey("path_nodes.id", ondelete="CASCADE"), nullable=False)
    distance_m = Column(Float, nullable=False)
    is_accessible = Column(Boolean, default=True)
    surface_type = Column(String, default="Paved Walkway")  # Paved Walkway, Ramp, Stairs, Covered Breezeway, Footbridge
    slope_pct = Column(Float, default=1.5)
    is_closed = Column(Boolean, default=False)
    closure_reason = Column(String, default="")


class Sensor(Base):
    __tablename__ = "sensors"

    id = Column(String, primary_key=True, index=True)
    building_id = Column(String, ForeignKey("buildings.id", ondelete="CASCADE"), nullable=True)
    room_id = Column(String, nullable=True)
    name = Column(String, nullable=False)
    sensor_type = Column(String, nullable=False)  # Energy, Occupancy, Temperature, AirQuality, Solar
    unit = Column(String, nullable=False)
    status = Column(String, default="Online")  # Online, Warning, Offline
    current_value = Column(Float, default=0.0)
    threshold_max = Column(Float, default=100.0)
    pos_x = Column(Float, default=0.0)
    pos_y = Column(Float, default=4.0)
    pos_z = Column(Float, default=0.0)
    last_updated = Column(String, default="")
    is_simulated_demo = Column(Boolean, default=True)

    building = relationship("Building", back_populates="sensors")


class TelemetryReading(Base):
    __tablename__ = "telemetry_readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    building_id = Column(String, nullable=True)
    hour_index = Column(Integer, nullable=False)  # 0..23
    timestamp_label = Column(String, nullable=False)
    energy_kwh = Column(Float, nullable=False)
    solar_kwh = Column(Float, default=0.0)
    occupancy = Column(Integer, nullable=False)
    temperature_c = Column(Float, nullable=False)
    co2_ppm = Column(Float, nullable=False)
    pm25_ugm3 = Column(Float, default=11.0)
    is_simulated_demo = Column(Boolean, default=True)


class SimulationScenario(Base):
    __tablename__ = "simulation_scenarios"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    hvac_setpoint_c = Column(Float, default=22.0)
    hvac_eco_mode = Column(Boolean, default=False)
    lighting_level_pct = Column(Integer, default=80)
    smart_dimming = Column(Boolean, default=True)
    occupancy_multiplier = Column(Float, default=1.0)
    schedule_start_hour = Column(Integer, default=8)
    schedule_end_hour = Column(Integer, default=20)
    weekend_setback = Column(Boolean, default=True)
    solar_offset_enabled = Column(Boolean, default=True)
    baseline_kwh = Column(Float, default=0.0)
    projected_kwh = Column(Float, default=0.0)
    savings_pct = Column(Float, default=0.0)
    created_at = Column(String, default="")
