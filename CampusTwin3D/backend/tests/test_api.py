import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.seed import seed_campus_data


@pytest.fixture()
def client():
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSession()
    seed_campus_data(db, force=True)
    db.close()

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(db_path):
        os.remove(db_path)


def test_health_and_demo_label(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["is_simulated_demo"] is True
    assert "SIMULATED DEMO" in data["data_label"]


def test_buildings_and_floor_room_inspection(client):
    res = client.get("/api/buildings")
    assert res.status_code == 200
    buildings = res.json()
    assert len(buildings) == 7

    detail = client.get(f"/api/buildings/{buildings[0]['id']}")
    assert detail.status_code == 200
    b_data = detail.json()
    assert len(b_data["floors"]) >= 2
    assert len(b_data["floors"][0]["rooms"]) >= 2
    assert len(b_data["assets"]) >= 1


def test_building_crud_lifecycle(client):
    create_res = client.post(
        "/api/buildings",
        json={
            "code": "BIO-08",
            "name": "Genomics Annex",
            "category": "Research",
            "floors_count": 2,
            "pos_x": 0.0,
            "pos_z": 36.0,
            "width": 10.0,
            "depth": 8.0,
            "height": 9.0,
        },
    )
    assert create_res.status_code == 201
    bid = create_res.json()["id"]

    patch_res = client.patch(f"/api/buildings/{bid}", json={"name": "Genomics & Robotics Annex"})
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Genomics & Robotics Annex"

    del_res = client.delete(f"/api/buildings/{bid}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True


def test_wayfinding_accessible_and_closure_detour(client):
    # Standard route from Library to North Quad can use Library Grand Steps (edge-1, non-accessible)
    std_res = client.post(
        "/api/paths/route",
        json={"start_node_id": "node-lib", "end_node_id": "node-quad-n", "accessible_only": False},
    )
    assert std_res.status_code == 200
    std = std_res.json()
    assert std["found"] is True
    assert "edge-1" in std["edge_ids"]

    # Accessible route MUST avoid Stairs (edge-1) and take an accessible ramp/arcade detour
    acc_res = client.post(
        "/api/paths/route",
        json={"start_node_id": "node-lib", "end_node_id": "node-quad-n", "accessible_only": True},
    )
    assert acc_res.status_code == 200
    acc = acc_res.json()
    assert acc["found"] is True
    assert "edge-1" not in acc["edge_ids"]
    assert acc["total_distance_m"] > std["total_distance_m"]

    # Closing edge-2 & edge-3 isolates node-lib in accessible mode -> returns found=False cleanly
    blocked_res = client.post(
        "/api/paths/route",
        json={
            "start_node_id": "node-lib",
            "end_node_id": "node-quad-n",
            "accessible_only": True,
            "closed_edge_ids": ["edge-2", "edge-3"],
        },
    )
    assert blocked_res.status_code == 200
    assert blocked_res.json()["found"] is False


def test_energy_simulator_baseline_comparison(client):
    res = client.post(
        "/api/simulator/run",
        json={
            "name": "Aggressive Eco Test",
            "hvac_setpoint_c": 24.5,
            "hvac_eco_mode": True,
            "lighting_level_pct": 55,
            "smart_dimming": True,
            "occupancy_multiplier": 0.9,
            "schedule_start_hour": 8,
            "schedule_end_hour": 18,
            "weekend_setback": True,
            "solar_offset_enabled": True,
        },
    )
    assert res.status_code == 200
    sim = res.json()
    assert sim["is_simulated_demo"] is True
    assert "SIMULATED DEMO" in sim["data_label"]
    assert len(sim["hourly_profile"]) == 24
    assert sim["net_grid_total_kwh"] < sim["baseline_total_kwh"]
    assert sim["savings_pct"] > 0


def test_dashboard_and_demo_scenario_injection(client):
    dash = client.get("/api/dashboard/summary")
    assert dash.status_code == 200
    assert dash.json()["is_simulated_demo"] is True
    assert len(dash.json()["timeseries"]) == 24

    inject = client.post("/api/sensors/demo/inject", json={"preset": "heatwave"})
    assert inject.status_code == 200
    assert inject.json()["preset"] == "heatwave"

    tick = client.post("/api/sensors/demo/tick")
    assert tick.status_code == 200
    assert "SIMULATED DEMO" in tick.json()["data_label"]
