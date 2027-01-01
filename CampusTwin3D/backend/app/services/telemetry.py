import random
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from ..models import Building, Room, Sensor, CampusAsset, TelemetryReading


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def tick_simulated_readings(db: Session) -> dict:
    """
    Advance all simulated demo readings by one realistic stochastic step
    to emulate live IoT telemetry across rooms and campus sensors.
    """
    now_str = _now_iso()
    rooms = db.query(Room).all()
    for room in rooms:
        occ_delta = random.choice([-2, -1, 0, 0, 1, 2])
        room.occupancy = max(0, min(room.capacity, room.occupancy + occ_delta))
        occ_ratio = room.occupancy / max(1, room.capacity)
        room.temperature_c = round(max(18.5, min(29.5, room.temperature_c + random.uniform(-0.25, 0.28))), 1)
        target_co2 = 420.0 + occ_ratio * 580.0
        room.co2_ppm = round(max(400.0, min(1450.0, room.co2_ppm * 0.7 + target_co2 * 0.3 + random.uniform(-12, 14))), 0)
        room.energy_kw = round(max(0.6, room.energy_kw + random.uniform(-0.35, 0.38) + occ_delta * 0.12), 2)
        room.hvac_mode = "Eco" if room.occupancy == 0 else ("Boost" if room.co2_ppm > 900 or room.temperature_c > 25.5 else "Auto")

    sensors = db.query(Sensor).all()
    buildings = {b.id: b for b in db.query(Building).all()}
    for sensor in sensors:
        sensor.is_simulated_demo = True
        sensor.last_updated = now_str
        if sensor.status == "Offline":
            continue
        b_rooms = [r for r in rooms if r.building_id == sensor.building_id]
        if sensor.sensor_type == "Temperature" and b_rooms:
            sensor.current_value = round(sum(r.temperature_c for r in b_rooms) / len(b_rooms), 1)
        elif sensor.sensor_type == "AirQuality" and b_rooms:
            sensor.current_value = round(sum(r.co2_ppm for r in b_rooms) / len(b_rooms), 0)
        elif sensor.sensor_type == "Occupancy" and b_rooms:
            sensor.current_value = float(sum(r.occupancy for r in b_rooms))
        elif sensor.sensor_type == "Energy" and b_rooms:
            sensor.current_value = round(sum(r.energy_kw for r in b_rooms) * 2.1, 1)
        elif sensor.sensor_type == "Solar":
            b = buildings.get(sensor.building_id)
            cap = b.solar_capacity_kw if b else 40.0
            sensor.current_value = round(max(0.0, min(cap, sensor.current_value + random.uniform(-2.5, 2.8))), 1)
        else:
            sensor.current_value = round(max(0.0, sensor.current_value + random.uniform(-1.5, 1.5)), 1)

        if sensor.current_value > sensor.threshold_max:
            sensor.status = "Warning"
        elif sensor.status == "Warning" and sensor.current_value <= sensor.threshold_max * 0.94:
            sensor.status = "Online"

    db.commit()
    return {"status": "updated", "data_label": "SIMULATED DEMO READINGS", "timestamp": now_str}


def inject_demo_preset(db: Session, preset: str, building_id: str | None = None) -> dict:
    """
    Inject an interactive operational stress-test scenario into the simulated demo data.
    Supported presets: normal | heatwave | peak_lecture | hvac_fault | night_setback
    """
    now_str = _now_iso()
    room_q = db.query(Room)
    sensor_q = db.query(Sensor)
    asset_q = db.query(CampusAsset)
    if building_id:
        room_q = room_q.filter(Room.building_id == building_id)
        sensor_q = sensor_q.filter(Sensor.building_id == building_id)
        asset_q = asset_q.filter(CampusAsset.building_id == building_id)

    rooms = room_q.all()
    sensors = sensor_q.all()
    assets = asset_q.all()

    for r in rooms:
        if preset == "heatwave":
            r.temperature_c = round(random.uniform(26.4, 29.2), 1)
            r.energy_kw = round(r.energy_kw * 1.32, 2)
            r.hvac_mode = "Boost"
        elif preset == "peak_lecture":
            r.occupancy = int(round(r.capacity * random.uniform(0.85, 0.98)))
            r.co2_ppm = round(random.uniform(860, 1180), 0)
            r.energy_kw = round(max(2.5, r.capacity * 0.14), 2)
            r.lighting_pct = 95
        elif preset == "hvac_fault":
            r.temperature_c = round(random.uniform(27.5, 30.1), 1)
            r.co2_ppm = round(random.uniform(980, 1340), 0)
            r.hvac_mode = "Fault"
        elif preset == "night_setback":
            r.occupancy = random.randint(0, max(1, int(r.capacity * 0.05)))
            r.temperature_c = round(random.uniform(20.0, 21.8), 1)
            r.co2_ppm = round(random.uniform(410, 460), 0)
            r.energy_kw = round(max(0.7, r.energy_kw * 0.38), 2)
            r.lighting_pct = 20
            r.hvac_mode = "Eco"
        else:  # normal
            r.occupancy = int(round(r.capacity * random.uniform(0.35, 0.65)))
            r.temperature_c = round(random.uniform(21.4, 23.2), 1)
            r.co2_ppm = round(random.uniform(460, 620), 0)
            r.energy_kw = round(max(1.5, r.capacity * 0.085), 2)
            r.lighting_pct = 75
            r.hvac_mode = "Auto"

    for a in assets:
        if preset == "hvac_fault" and "HVAC" in a.asset_type:
            a.status = "Warning"
            a.efficiency_pct = 58.0
        elif preset == "heatwave" and "HVAC" in a.asset_type:
            a.status = "Warning"
            a.power_kw = round(a.power_kw * 1.35, 1)
        else:
            a.status = "Online"
            a.efficiency_pct = 92.5

    db.flush()

    for s in sensors:
        s.is_simulated_demo = True
        s.last_updated = now_str
        s.status = "Online"
        if preset == "hvac_fault" and s.sensor_type in ("Temperature", "AirQuality"):
            s.status = "Warning"

    tick_simulated_readings(db)

    # Also update 24h campus telemetry curve scaling for immediate dashboard reflection
    readings = db.query(TelemetryReading).all()
    mult = {"heatwave": 1.28, "peak_lecture": 1.18, "hvac_fault": 1.12, "night_setback": 0.55}.get(preset, 1.0)
    for t in readings:
        t.energy_kwh = round(max(40.0, (460.0 + (t.hour_index % 12) * 32.0) * mult * (0.45 if t.hour_index < 6 or t.hour_index > 21 else 1.0)), 1)
        if preset == "heatwave":
            t.temperature_c = round(25.8 + 0.35 * max(0, 12 - abs(14 - t.hour_index)), 1)
        elif preset == "night_setback":
            t.temperature_c = round(20.5 + 0.1 * t.hour_index % 2, 1)
        else:
            t.temperature_c = round(21.2 + 0.2 * max(0, 10 - abs(14 - t.hour_index)), 1)

    db.commit()
    return {"status": "applied", "preset": preset, "data_label": "SIMULATED DEMO READINGS", "timestamp": now_str}
