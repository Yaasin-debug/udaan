import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import Building, Floor, Room, CampusAsset, PathNode, PathEdge
from ..schemas import (
    BuildingOut,
    BuildingDetailOut,
    BuildingCreate,
    BuildingUpdate,
)

router = APIRouter(prefix="/api/buildings", tags=["Buildings"])


def _compute_building_metrics(db: Session, building: Building) -> BuildingOut:
    rooms = db.query(Room).filter(Room.building_id == building.id).all()
    if rooms:
        live_energy = round(sum(r.energy_kw for r in rooms), 2)
        live_occ = sum(r.occupancy for r in rooms)
        avg_temp = round(sum(r.temperature_c for r in rooms) / len(rooms), 1)
        avg_co2 = round(sum(r.co2_ppm for r in rooms) / len(rooms), 0)
    else:
        live_energy = round(building.base_energy_kwh / 24.0, 2)
        live_occ = int(building.max_occupancy * 0.35)
        avg_temp = 22.2
        avg_co2 = 510.0

    return BuildingOut(
        id=building.id,
        code=building.code,
        name=building.name,
        category=building.category,
        description=building.description,
        floors_count=building.floors_count,
        pos_x=building.pos_x,
        pos_z=building.pos_z,
        width=building.width,
        depth=building.depth,
        height=building.height,
        color=building.color,
        has_solar=building.has_solar,
        solar_capacity_kw=building.solar_capacity_kw,
        base_energy_kwh=building.base_energy_kwh,
        max_occupancy=building.max_occupancy,
        entrance_node_id=building.entrance_node_id,
        live_energy_kw=live_energy,
        live_occupancy=live_occ,
        avg_temperature_c=avg_temp,
        avg_co2_ppm=avg_co2,
        is_simulated_demo=True,
    )


@router.get("", response_model=list[BuildingOut])
def list_buildings(db: Session = Depends(get_db)):
    buildings = db.query(Building).order_by(Building.code).all()
    return [_compute_building_metrics(db, b) for b in buildings]


@router.get("/{building_id}", response_model=BuildingDetailOut)
def get_building(building_id: str, db: Session = Depends(get_db)):
    building = (
        db.query(Building)
        .options(joinedload(Building.floors).joinedload(Floor.rooms), joinedload(Building.assets))
        .filter(Building.id == building_id)
        .first()
    )
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")

    summary = _compute_building_metrics(db, building)
    sorted_floors = sorted(building.floors, key=lambda f: f.level)
    return BuildingDetailOut(
        **summary.model_dump(),
        floors=sorted_floors,
        assets=building.assets,
    )


@router.post("", response_model=BuildingOut, status_code=201)
def create_building(payload: BuildingCreate, db: Session = Depends(get_db)):
    if db.query(Building).filter(Building.code == payload.code).first():
        raise HTTPException(status_code=400, detail=f"Building code '{payload.code}' already exists.")

    bid = f"bldg-{uuid.uuid4().hex[:6]}"
    node_id = f"node-{bid}"
    building = Building(
        id=bid,
        entrance_node_id=node_id,
        **payload.model_dump(),
    )
    db.add(building)

    # Create default floors, sample rooms, an entrance node, and connect to Central Quad
    for lvl in range(1, payload.floors_count + 1):
        fid = f"{bid}-f{lvl}"
        db.add(
            Floor(
                id=fid,
                building_id=bid,
                level=lvl,
                name=f"Level {lvl}" if lvl > 1 else "Level 1 (Ground)",
                area_sqm=round(payload.width * payload.depth * 4.0, 1),
            )
        )
        db.add(
            Room(
                id=f"{fid}-r1",
                floor_id=fid,
                building_id=bid,
                code=f"{payload.code}-{lvl}01",
                name=f"Primary Zone ({lvl}F)",
                room_type="Lab" if payload.category == "Research" else "Lecture Hall",
                capacity=max(20, payload.max_occupancy // (payload.floors_count * 2)),
                occupancy=max(5, payload.max_occupancy // (payload.floors_count * 4)),
                temperature_c=22.2,
                co2_ppm=520.0,
                energy_kw=round(payload.base_energy_kwh / (24.0 * payload.floors_count * 2), 2),
                grid_x=0,
                grid_y=0,
                grid_w=2,
                grid_h=1,
            )
        )
        db.add(
            Room(
                id=f"{fid}-r2",
                floor_id=fid,
                building_id=bid,
                code=f"{payload.code}-{lvl}02",
                name=f"Collaborative Suite ({lvl}F)",
                room_type="Study",
                capacity=max(15, payload.max_occupancy // (payload.floors_count * 2)),
                occupancy=max(4, payload.max_occupancy // (payload.floors_count * 4)),
                temperature_c=22.4,
                co2_ppm=540.0,
                energy_kw=round(payload.base_energy_kwh / (24.0 * payload.floors_count * 2), 2),
                grid_x=2,
                grid_y=0,
                grid_w=2,
                grid_h=1,
            )
        )

    db.add(
        CampusAsset(
            id=f"asset-{uuid.uuid4().hex[:6]}",
            building_id=bid,
            name=f"{payload.code} Smart HVAC Unit",
            asset_type="HVAC Chiller",
            status="Online",
            power_kw=14.5,
            efficiency_pct=93.0,
            location_label="Rooftop",
        )
    )

    # Create walkable entrance node & link to Central Quad if present
    db.add(
        PathNode(
            id=node_id,
            name=f"{payload.name} Entrance",
            node_type="Entrance",
            building_id=bid,
            pos_x=payload.pos_x,
            pos_z=payload.pos_z + (payload.depth / 2.0) + 2.5,
            elevation_m=0.4,
        )
    )
    quad = db.query(PathNode).filter(PathNode.id == "node-quad-c").first()
    if quad:
        dist = round(((payload.pos_x - quad.pos_x) ** 2 + (payload.pos_z - quad.pos_z) ** 2) ** 0.5 * 3.5, 1)
        db.add(
            PathEdge(
                id=f"edge-{uuid.uuid4().hex[:6]}",
                name=f"{payload.code} Quad Connector",
                from_node_id=node_id,
                to_node_id=quad.id,
                distance_m=max(25.0, dist),
                is_accessible=True,
                surface_type="Paved Walkway",
                slope_pct=1.5,
            )
        )

    db.commit()
    db.refresh(building)
    return _compute_building_metrics(db, building)


@router.patch("/{building_id}", response_model=BuildingOut)
def update_building(building_id: str, payload: BuildingUpdate, db: Session = Depends(get_db)):
    building = db.query(Building).filter(Building.id == building_id).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")
    for key, val in payload.model_dump(exclude_unset=True).items():
        setattr(building, key, val)
    db.commit()
    db.refresh(building)
    return _compute_building_metrics(db, building)


@router.delete("/{building_id}")
def delete_building(building_id: str, db: Session = Depends(get_db)):
    building = db.query(Building).filter(Building.id == building_id).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")
    if building.entrance_node_id:
        db.query(PathNode).filter(PathNode.id == building.entrance_node_id).delete()
    db.delete(building)
    db.commit()
    return {"deleted": True, "building_id": building_id}
