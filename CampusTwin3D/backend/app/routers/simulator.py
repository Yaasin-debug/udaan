import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Building, SimulationScenario
from ..schemas import SimulationInput, SimulationOutput
from ..services.simulator import run_energy_simulation

router = APIRouter(prefix="/api/simulator", tags=["Energy & Operations Simulator"])


@router.post("/run", response_model=SimulationOutput)
def simulate_operations(payload: SimulationInput, db: Session = Depends(get_db)):
    if payload.building_id:
        b = db.query(Building).filter(Building.id == payload.building_id).first()
        if not b:
            raise HTTPException(status_code=404, detail="Building not found")
        base_energy = b.base_energy_kwh
        max_occ = b.max_occupancy
        solar_cap = b.solar_capacity_kw if b.has_solar else 0.0
        scope = f"{b.code} — {b.name}"
    else:
        buildings = db.query(Building).all()
        base_energy = sum(b.base_energy_kwh for b in buildings) or 5000.0
        max_occ = sum(b.max_occupancy for b in buildings) or 2000
        solar_cap = sum(b.solar_capacity_kw for b in buildings if b.has_solar)
        scope = f"Entire Campus ({len(buildings)} Buildings)"

    return run_energy_simulation(
        sim_input=payload,
        base_energy_kwh=base_energy,
        max_occupancy=max_occ,
        solar_capacity_kw=solar_cap,
        scope_label=scope,
    )


@router.get("/scenarios")
def list_saved_scenarios(db: Session = Depends(get_db)):
    return db.query(SimulationScenario).order_by(SimulationScenario.created_at.desc()).all()


@router.post("/scenarios")
def save_scenario(payload: SimulationInput, db: Session = Depends(get_db)):
    result = simulate_operations(payload, db)
    scen = SimulationScenario(
        id=f"scen-{uuid.uuid4().hex[:6]}",
        name=payload.name,
        hvac_setpoint_c=payload.hvac_setpoint_c,
        hvac_eco_mode=payload.hvac_eco_mode,
        lighting_level_pct=payload.lighting_level_pct,
        smart_dimming=payload.smart_dimming,
        occupancy_multiplier=payload.occupancy_multiplier,
        schedule_start_hour=payload.schedule_start_hour,
        schedule_end_hour=payload.schedule_end_hour,
        weekend_setback=payload.weekend_setback,
        solar_offset_enabled=payload.solar_offset_enabled,
        baseline_kwh=result.baseline_total_kwh,
        projected_kwh=result.net_grid_total_kwh,
        savings_pct=result.savings_pct,
        created_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    )
    db.add(scen)
    db.commit()
    db.refresh(scen)
    return scen
