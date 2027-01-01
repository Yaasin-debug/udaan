from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Building, Room, Sensor, CampusAsset, TelemetryReading, PathEdge
from ..schemas import TelemetryPointOut

router = APIRouter(prefix="/api/dashboard", tags=["Telemetry Dashboard"])


@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    buildings = db.query(Building).all()
    rooms = db.query(Room).all()
    sensors = db.query(Sensor).all()
    assets = db.query(CampusAsset).all()
    edges = db.query(PathEdge).all()
    timeseries = db.query(TelemetryReading).order_by(TelemetryReading.hour_index).all()

    total_energy_kw = round(sum(r.energy_kw for r in rooms), 1)
    total_occupancy = sum(r.occupancy for r in rooms)
    total_capacity = sum(b.max_occupancy for b in buildings)
    avg_temp_c = round(sum(r.temperature_c for r in rooms) / len(rooms), 1) if rooms else 22.0
    avg_co2_ppm = round(sum(r.co2_ppm for r in rooms) / len(rooms), 0) if rooms else 500.0
    total_solar_kw = round(
        sum(s.current_value for s in sensors if s.sensor_type == "Solar" and s.status != "Offline"),
        1,
    )

    online_sensors = sum(1 for s in sensors if s.status == "Online")
    warning_sensors = sum(1 for s in sensors if s.status == "Warning")
    offline_sensors = sum(1 for s in sensors if s.status == "Offline")
    closed_paths = sum(1 for e in edges if e.is_closed)

    aqi_status = "Good" if avg_co2_ppm < 700 else ("Moderate" if avg_co2_ppm < 1000 else "Elevated")

    building_breakdown = []
    for b in buildings:
        b_rooms = [r for r in rooms if r.building_id == b.id]
        b_energy = round(sum(r.energy_kw for r in b_rooms), 1)
        b_occ = sum(r.occupancy for r in b_rooms)
        b_temp = round(sum(r.temperature_c for r in b_rooms) / len(b_rooms), 1) if b_rooms else 22.0
        b_co2 = round(sum(r.co2_ppm for r in b_rooms) / len(b_rooms), 0) if b_rooms else 500.0
        building_breakdown.append(
            {
                "id": b.id,
                "code": b.code,
                "name": b.name,
                "category": b.category,
                "energy_kw": b_energy,
                "occupancy": b_occ,
                "max_occupancy": b.max_occupancy,
                "temperature_c": b_temp,
                "co2_ppm": b_co2,
            }
        )

    return {
        "is_simulated_demo": True,
        "data_label": "SIMULATED DEMO READINGS",
        "kpis": {
            "total_energy_kw": total_energy_kw,
            "total_solar_kw": total_solar_kw,
            "net_grid_kw": round(max(0.0, total_energy_kw - total_solar_kw), 1),
            "total_occupancy": total_occupancy,
            "total_capacity": total_capacity,
            "occupancy_pct": round((total_occupancy / max(1, total_capacity)) * 100, 1),
            "avg_temperature_c": avg_temp_c,
            "avg_co2_ppm": avg_co2_ppm,
            "aqi_status": aqi_status,
            "sensors_online": online_sensors,
            "sensors_warning": warning_sensors,
            "sensors_offline": offline_sensors,
            "total_sensors": len(sensors),
            "total_assets": len(assets),
            "closed_paths": closed_paths,
        },
        "building_breakdown": building_breakdown,
        "timeseries": [
            TelemetryPointOut.model_validate(t, from_attributes=True).model_dump() for t in timeseries
        ],
        "assets": [
            {
                "id": a.id,
                "building_id": a.building_id,
                "name": a.name,
                "asset_type": a.asset_type,
                "status": a.status,
                "power_kw": a.power_kw,
                "efficiency_pct": a.efficiency_pct,
                "location_label": a.location_label,
            }
            for a in assets
        ],
    }
