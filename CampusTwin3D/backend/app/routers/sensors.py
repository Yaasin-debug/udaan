import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Sensor, CampusAsset
from ..schemas import SensorOut, SensorCreate, SensorUpdate, DemoScenarioInject, AssetOut
from ..services.telemetry import tick_simulated_readings, inject_demo_preset
from ..seed import seed_campus_data

router = APIRouter(prefix="/api/sensors", tags=["Sensors & Demo Readings"])


@router.get("", response_model=list[SensorOut])
def list_sensors(db: Session = Depends(get_db)):
    return db.query(Sensor).order_by(Sensor.building_id, Sensor.sensor_type).all()


@router.get("/assets", response_model=list[AssetOut])
def list_assets(db: Session = Depends(get_db)):
    return db.query(CampusAsset).order_by(CampusAsset.building_id, CampusAsset.asset_type).all()


@router.post("", response_model=SensorOut, status_code=201)
def create_sensor(payload: SensorCreate, db: Session = Depends(get_db)):
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    sensor = Sensor(
        id=f"sen-{uuid.uuid4().hex[:6]}",
        last_updated=now_str,
        is_simulated_demo=True,
        **payload.model_dump(),
    )
    db.add(sensor)
    db.commit()
    db.refresh(sensor)
    return sensor


@router.patch("/{sensor_id}", response_model=SensorOut)
def update_sensor(sensor_id: str, payload: SensorUpdate, db: Session = Depends(get_db)):
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(sensor, k, v)
    sensor.last_updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    sensor.is_simulated_demo = True
    db.commit()
    db.refresh(sensor)
    return sensor


@router.delete("/{sensor_id}")
def delete_sensor(sensor_id: str, db: Session = Depends(get_db)):
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    db.delete(sensor)
    db.commit()
    return {"deleted": True, "sensor_id": sensor_id}


@router.post("/demo/tick")
def advance_demo_readings(db: Session = Depends(get_db)):
    return tick_simulated_readings(db)


@router.post("/demo/inject")
def inject_demo_readings(payload: DemoScenarioInject, db: Session = Depends(get_db)):
    valid = {"normal", "heatwave", "peak_lecture", "hvac_fault", "night_setback"}
    if payload.preset not in valid:
        raise HTTPException(status_code=400, detail=f"Invalid preset. Choose from {sorted(valid)}")
    return inject_demo_preset(db, payload.preset, payload.building_id)


@router.post("/demo/reset")
def reset_all_demo_data(db: Session = Depends(get_db)):
    seed_campus_data(db, force=True)
    return {"status": "reset", "data_label": "SIMULATED DEMO READINGS"}
