import math
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from .models import (
    Building,
    Floor,
    Room,
    CampusAsset,
    PathNode,
    PathEdge,
    Sensor,
    TelemetryReading,
    SimulationScenario,
)


def seed_campus_data(db: Session, force: bool = False) -> None:
    if force:
        db.query(TelemetryReading).delete()
        db.query(SimulationScenario).delete()
        db.query(Sensor).delete()
        db.query(CampusAsset).delete()
        db.query(Room).delete()
        db.query(Floor).delete()
        db.query(PathEdge).delete()
        db.query(PathNode).delete()
        db.query(Building).delete()
        db.commit()
    elif db.query(Building).count() > 0:
        return

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    buildings_data = [
        {
            "id": "bldg-eng",
            "code": "ENG-01",
            "name": "Aurora Engineering Hub",
            "category": "Academic",
            "description": "Smart classrooms, robotics maker bay, and high-performance computing labs.",
            "floors_count": 4,
            "pos_x": -22.0,
            "pos_z": -16.0,
            "width": 16.0,
            "depth": 12.0,
            "height": 16.0,
            "color": "#38bdf8",
            "has_solar": True,
            "solar_capacity_kw": 65.0,
            "base_energy_kwh": 980.0,
            "max_occupancy": 420,
            "entrance_node_id": "node-eng",
        },
        {
            "id": "bldg-sci",
            "code": "SCI-02",
            "name": "Helix AI & Bio Research Center",
            "category": "Research",
            "description": "Cleanrooms, AI compute cluster, wet labs, and environmental sensing suites.",
            "floors_count": 4,
            "pos_x": 22.0,
            "pos_z": -16.0,
            "width": 15.0,
            "depth": 12.0,
            "height": 17.5,
            "color": "#a78bfa",
            "has_solar": True,
            "solar_capacity_kw": 55.0,
            "base_energy_kwh": 1240.0,
            "max_occupancy": 310,
            "entrance_node_id": "node-sci",
        },
        {
            "id": "bldg-lib",
            "code": "LIB-03",
            "name": "Meridian Digital Library",
            "category": "Commons",
            "description": "24/7 collaborative study zones, VR media studio, and quiet acoustic floors.",
            "floors_count": 3,
            "pos_x": 0.0,
            "pos_z": -26.0,
            "width": 18.0,
            "depth": 11.0,
            "height": 13.0,
            "color": "#2dd4bf",
            "has_solar": True,
            "solar_capacity_kw": 70.0,
            "base_energy_kwh": 640.0,
            "max_occupancy": 500,
            "entrance_node_id": "node-lib",
        },
        {
            "id": "bldg-stu",
            "code": "STU-04",
            "name": "Horizon Student Commons",
            "category": "Commons",
            "description": "Campus dining hall, innovation auditorium, student wellness center, and atrium.",
            "floors_count": 3,
            "pos_x": -20.0,
            "pos_z": 16.0,
            "width": 16.0,
            "depth": 13.0,
            "height": 12.0,
            "color": "#fb923c",
            "has_solar": True,
            "solar_capacity_kw": 48.0,
            "base_energy_kwh": 780.0,
            "max_occupancy": 600,
            "entrance_node_id": "node-stu",
        },
        {
            "id": "bldg-med",
            "code": "MED-05",
            "name": "Vanguard Health & Simulation Wing",
            "category": "Research",
            "description": "Digital health telemetry labs, simulation suites, and clinical ergonomics rooms.",
            "floors_count": 3,
            "pos_x": 20.0,
            "pos_z": 15.0,
            "width": 15.0,
            "depth": 12.0,
            "height": 13.5,
            "color": "#f472b6",
            "has_solar": True,
            "solar_capacity_kw": 50.0,
            "base_energy_kwh": 820.0,
            "max_occupancy": 280,
            "entrance_node_id": "node-med",
        },
        {
            "id": "bldg-res",
            "code": "RES-06",
            "name": "Solstice Eco Residence Hall",
            "category": "Residential",
            "description": "Net-zero student housing with smart thermostats and heat-recovery ventilation.",
            "floors_count": 4,
            "pos_x": -38.0,
            "pos_z": 0.0,
            "width": 12.0,
            "depth": 18.0,
            "height": 15.5,
            "color": "#34d399",
            "has_solar": True,
            "solar_capacity_kw": 62.0,
            "base_energy_kwh": 690.0,
            "max_occupancy": 380,
            "entrance_node_id": "node-res",
        },
        {
            "id": "bldg-pwr",
            "code": "PWR-07",
            "name": "Microgrid & Central Utility Plant",
            "category": "Utility",
            "description": "District chilled-water plant, battery storage inverters, and campus NOC.",
            "floors_count": 2,
            "pos_x": 38.0,
            "pos_z": 0.0,
            "width": 12.0,
            "depth": 14.0,
            "height": 9.5,
            "color": "#facc15",
            "has_solar": True,
            "solar_capacity_kw": 95.0,
            "base_energy_kwh": 540.0,
            "max_occupancy": 45,
            "entrance_node_id": "node-pwr",
        },
    ]

    for b in buildings_data:
        db.add(Building(**b))

    # Floors & Rooms template per building
    room_templates = {
        "Academic": [
            ("Lecture Hall A", "Lecture Hall", 90, 56, 22.3, 680, 11.4, 0, 0, 2, 1),
            ("Robotics Maker Lab", "Lab", 36, 24, 22.8, 590, 9.2, 2, 0, 2, 1),
            ("Faculty Pods", "Office", 24, 14, 21.9, 490, 3.8, 0, 1, 2, 1),
            ("CAD Studio", "Lab", 40, 28, 22.5, 620, 7.6, 2, 1, 2, 1),
        ],
        "Research": [
            ("AI Compute Cluster", "Server Room", 12, 4, 19.6, 440, 22.5, 0, 0, 2, 1),
            ("Biomedical Wet Lab", "Lab", 28, 19, 21.8, 530, 11.8, 2, 0, 2, 1),
            ("Cleanroom Bay", "Lab", 16, 8, 20.5, 420, 14.2, 0, 1, 2, 1),
            ("Researcher Collaboration", "Office", 30, 18, 22.4, 570, 4.4, 2, 1, 2, 1),
        ],
        "Commons": [
            ("Main Atrium & Cafe", "Cafeteria", 140, 88, 23.1, 720, 12.0, 0, 0, 2, 1),
            ("Quiet Reading Wing", "Study", 95, 62, 21.9, 540, 5.1, 2, 0, 2, 1),
            ("Digital Media Studio", "Lab", 32, 21, 22.2, 580, 6.9, 0, 1, 2, 1),
            ("Group Seminar Pods", "Study", 48, 30, 22.6, 610, 4.2, 2, 1, 2, 1),
        ],
        "Residential": [
            ("North Suite Wing", "Office", 55, 34, 22.1, 510, 5.4, 0, 0, 2, 1),
            ("South Suite Wing", "Office", 55, 31, 22.3, 505, 5.1, 2, 0, 2, 1),
            ("Eco Laundry & Lounge", "Study", 30, 12, 23.0, 540, 6.2, 0, 1, 2, 1),
            ("Heat Recovery Bay", "Mechanical", 6, 1, 21.0, 430, 4.8, 2, 1, 2, 1),
        ],
        "Utility": [
            ("District Chiller Hall", "Mechanical", 10, 4, 20.8, 450, 19.5, 0, 0, 2, 1),
            ("Microgrid Battery Vault", "Server Room", 8, 2, 19.8, 425, 11.2, 2, 0, 2, 1),
            ("Campus NOC Control", "Office", 16, 9, 21.6, 480, 6.4, 0, 1, 4, 1),
        ],
    }

    for b in buildings_data:
        cat = b["category"]
        tmpl = room_templates[cat]
        for lvl in range(1, b["floors_count"] + 1):
            floor_id = f"{b['id']}-f{lvl}"
            db.add(
                Floor(
                    id=floor_id,
                    building_id=b["id"],
                    level=lvl,
                    name=f"Level {lvl}" if lvl > 1 else "Level 1 (Ground)",
                    area_sqm=round(b["width"] * b["depth"] * 4.5, 1),
                )
            )
            for idx, (rname, rtype, cap, occ, temp, co2, kw, gx, gy, gw, gh) in enumerate(tmpl):
                # Subtle realistic variation across floors
                scale = 1.0 - (lvl - 1) * 0.08
                adj_occ = min(cap, max(1, int(round(occ * scale))))
                db.add(
                    Room(
                        id=f"{floor_id}-r{idx+1}",
                        floor_id=floor_id,
                        building_id=b["id"],
                        code=f"{b['code'].split('-')[0]}-{lvl}0{idx+1}",
                        name=f"{rname} ({lvl}F)",
                        room_type=rtype,
                        capacity=cap,
                        occupancy=adj_occ,
                        temperature_c=round(temp + (lvl - 1) * 0.2, 1),
                        co2_ppm=round(co2 - (lvl - 1) * 15, 0),
                        energy_kw=round(kw * scale, 2),
                        hvac_mode="Auto",
                        lighting_pct=80 if lvl <= 2 else 70,
                        grid_x=gx,
                        grid_y=gy,
                        grid_w=gw,
                        grid_h=gh,
                    )
                )

    # Campus Assets
    assets_data = [
        ("asset-1", "bldg-eng", "Aurora VRF Chiller #1", "HVAC Chiller", "Online", 28.4, 93.2, "Rooftop East"),
        ("asset-2", "bldg-eng", "Aurora Solar Canopy", "Solar Array", "Online", 46.5, 96.1, "Rooftop Deck"),
        ("asset-3", "bldg-eng", "Main Switchgear Meter", "Smart Meter", "Online", 64.2, 99.4, "Level 1 Utility"),
        ("asset-4", "bldg-sci", "Helix Precision AHU-2", "Air Handler", "Online", 32.0, 91.5, "Mechanical Penthouse"),
        ("asset-5", "bldg-sci", "BioLab Backup UPS", "Smart Meter", "Online", 18.6, 98.0, "Level 1 Server Core"),
        ("asset-6", "bldg-lib", "Meridian Solar Skylight PV", "Solar Array", "Online", 52.0, 95.4, "Roof Atrium"),
        ("asset-7", "bldg-lib", "Accessible Glass Elevator", "Elevator", "Online", 6.2, 94.8, "Central Core"),
        ("asset-8", "bldg-stu", "Commons Kitchen Heat Exchanger", "HVAC Chiller", "Warning", 24.5, 81.0, "Service Mezzanine"),
        ("asset-9", "bldg-stu", "South Plaza EV Fast Chargers (4x)", "EV Charger", "Online", 22.0, 97.2, "South Dropoff"),
        ("asset-10", "bldg-med", "Vanguard HEPA Filtration Unit", "Air Handler", "Online", 19.4, 94.0, "Level 3 Roof"),
        ("asset-11", "bldg-res", "Solstice Heat-Pump Array", "HVAC Chiller", "Online", 16.8, 95.0, "West Mechanical"),
        ("asset-12", "bldg-pwr", "Campus 2MWh LFP Battery Bank", "Solar Array", "Online", 74.0, 96.8, "Battery Vault"),
        ("asset-13", "bldg-pwr", "District Chilled Water Loop", "HVAC Chiller", "Online", 48.0, 92.4, "Chiller Hall"),
    ]
    for aid, bid, name, atype, status, pwr, eff, loc in assets_data:
        db.add(
            CampusAsset(
                id=aid,
                building_id=bid,
                name=name,
                asset_type=atype,
                status=status,
                power_kw=pwr,
                efficiency_pct=eff,
                location_label=loc,
            )
        )

    # Path Nodes (Wayfinding Graph)
    nodes_data = [
        ("node-lib", "Meridian Library Entrance", "Entrance", "bldg-lib", 0.0, -18.5, 1.0),
        ("node-eng", "Aurora Engineering Plaza", "Entrance", "bldg-eng", -15.0, -9.5, 1.0),
        ("node-sci", "Helix Research Entrance", "Entrance", "bldg-sci", 15.0, -9.5, 1.0),
        ("node-quad-n", "North Quad Commons", "Junction", None, 0.0, -10.0, 0.8),
        ("node-quad-c", "Central Solar Pavilion", "Landmark", None, 0.0, 0.0, 0.0),
        ("node-quad-w", "West Garden Crossroads", "Junction", None, -16.0, 2.0, 0.2),
        ("node-quad-e", "East Bioswale Bridge", "Junction", None, 16.0, 2.0, 0.2),
        ("node-res", "Solstice Residence Gate", "Entrance", "bldg-res", -30.5, 0.0, 0.4),
        ("node-pwr", "Microgrid Plant Gate", "Entrance", "bldg-pwr", 30.5, 0.0, 0.3),
        ("node-stu", "Horizon Student Commons", "Entrance", "bldg-stu", -14.0, 11.5, 0.0),
        ("node-med", "Vanguard Health Wing", "Entrance", "bldg-med", 14.0, 11.5, 0.0),
        ("node-transit", "South Eco-Shuttle Hub", "Transit", None, 0.0, 24.0, 0.0),
    ]
    for nid, name, ntype, bid, x, z, elev in nodes_data:
        db.add(
            PathNode(
                id=nid,
                name=name,
                node_type=ntype,
                building_id=bid,
                pos_x=x,
                pos_z=z,
                elevation_m=elev,
            )
        )

    # Path Edges (Carefully crafted so accessible routes and closures create real alternate paths!)
    edges_data = [
        ("edge-1", "Library Grand Steps", "node-lib", "node-quad-n", 48.0, False, "Stairs", 8.5, False, ""),
        ("edge-2", "Library West Accessible Ramp", "node-lib", "node-eng", 88.0, True, "Ramp", 2.8, False, ""),
        ("edge-3", "Library East Covered Walk", "node-lib", "node-sci", 88.0, True, "Covered Breezeway", 2.4, False, ""),
        ("edge-4", "Engineering North Arcade", "node-eng", "node-quad-n", 75.0, True, "Covered Breezeway", 1.5, False, ""),
        ("edge-5", "Science North Promenade", "node-sci", "node-quad-n", 75.0, True, "Paved Walkway", 1.8, False, ""),
        ("edge-6", "Central Quad Axis", "node-quad-n", "node-quad-c", 55.0, True, "Paved Walkway", 1.2, False, ""),
        ("edge-7", "West Promenade", "node-eng", "node-quad-w", 68.0, True, "Paved Walkway", 1.6, False, ""),
        ("edge-8", "Central West Walk", "node-quad-w", "node-quad-c", 82.0, True, "Paved Walkway", 1.0, False, ""),
        ("edge-9", "Central East Footbridge", "node-quad-c", "node-quad-e", 82.0, True, "Footbridge", 1.5, False, ""),
        ("edge-10", "East Research Terrace", "node-sci", "node-quad-e", 68.0, False, "Stairs", 7.2, False, ""),
        ("edge-11", "Residence Garden Path", "node-res", "node-quad-w", 78.0, True, "Paved Walkway", 1.4, False, ""),
        ("edge-12", "Residence South Ramp", "node-res", "node-stu", 105.0, True, "Ramp", 2.9, False, ""),
        ("edge-13", "Commons West Walk", "node-quad-w", "node-stu", 56.0, True, "Covered Breezeway", 1.2, False, ""),
        ("edge-14", "Health Wing Connector", "node-quad-e", "node-med", 56.0, True, "Covered Breezeway", 1.2, False, ""),
        ("edge-15", "Utility Service Lane", "node-quad-e", "node-pwr", 78.0, True, "Paved Walkway", 1.0, True, "Scheduled trench maintenance (demo closure)"),
        ("edge-16", "Health Utility Bypass", "node-med", "node-pwr", 112.0, True, "Paved Walkway", 1.8, False, ""),
        ("edge-17", "Commons-Health Plaza", "node-stu", "node-med", 140.0, True, "Paved Walkway", 0.8, False, ""),
        ("edge-18", "Commons Transit Walk", "node-stu", "node-transit", 92.0, True, "Covered Breezeway", 1.1, False, ""),
        ("edge-19", "Health Transit Walk", "node-med", "node-transit", 92.0, True, "Paved Walkway", 1.1, False, ""),
        ("edge-20", "Central Transit Steps", "node-quad-c", "node-transit", 115.0, False, "Stairs", 6.5, False, ""),
    ]
    for eid, name, fn, tn, dist, acc, surf, slope, closed, reason in edges_data:
        db.add(
            PathEdge(
                id=eid,
                name=name,
                from_node_id=fn,
                to_node_id=tn,
                distance_m=dist,
                is_accessible=acc,
                surface_type=surf,
                slope_pct=slope,
                is_closed=closed,
                closure_reason=reason,
            )
        )

    # Sensors (21 simulated IoT nodes placed cleanly around buildings)
    sensors_data = [
        ("sen-eng-e", "bldg-eng", None, "ENG Main Smart Meter", "Energy", "kW", "Online", 78.5, 115.0, -22.0, 17.0, -16.0),
        ("sen-eng-t", "bldg-eng", None, "ENG Thermal Zone Avg", "Temperature", "°C", "Online", 22.4, 26.0, -25.0, 9.0, -13.0),
        ("sen-eng-a", "bldg-eng", None, "ENG IAQ CO2 Node", "AirQuality", "ppm", "Online", 595.0, 950.0, -19.0, 9.0, -13.0),
        ("sen-sci-e", "bldg-sci", None, "SCI Lab Cluster Meter", "Energy", "kW", "Online", 96.2, 130.0, 22.0, 18.5, -16.0),
        ("sen-sci-t", "bldg-sci", None, "SCI Cleanroom Temp", "Temperature", "°C", "Online", 21.1, 25.0, 19.0, 9.5, -13.0),
        ("sen-sci-a", "bldg-sci", None, "SCI Lab Air Quality", "AirQuality", "ppm", "Online", 495.0, 900.0, 25.0, 9.5, -13.0),
        ("sen-lib-o", "bldg-lib", None, "LIB Footfall Counter", "Occupancy", "pax", "Online", 198.0, 460.0, 0.0, 14.0, -26.0),
        ("sen-lib-a", "bldg-lib", None, "LIB Atrium CO2 Sensor", "AirQuality", "ppm", "Online", 615.0, 950.0, 3.0, 8.0, -22.0),
        ("sen-lib-s", "bldg-lib", None, "LIB Skylight Solar PV", "Solar", "kW", "Online", 52.0, 70.0, -3.0, 14.2, -26.0),
        ("sen-stu-o", "bldg-stu", None, "STU Commons Occupancy", "Occupancy", "pax", "Online", 245.0, 540.0, -20.0, 13.0, 16.0),
        ("sen-stu-t", "bldg-stu", None, "STU Kitchen Temp Probe", "Temperature", "°C", "Warning", 25.4, 25.0, -17.0, 7.0, 13.0),
        ("sen-stu-e", "bldg-stu", None, "STU Energy Demand", "Energy", "kW", "Online", 66.8, 100.0, -23.0, 7.0, 13.0),
        ("sen-med-a", "bldg-med", None, "MED Clinical Wing IAQ", "AirQuality", "ppm", "Online", 510.0, 850.0, 20.0, 14.5, 15.0),
        ("sen-med-t", "bldg-med", None, "MED Sim Suite Temp", "Temperature", "°C", "Online", 21.8, 25.0, 17.0, 8.0, 12.0),
        ("sen-med-e", "bldg-med", None, "MED Power Analyzer", "Energy", "kW", "Online", 64.0, 95.0, 23.0, 8.0, 12.0),
        ("sen-res-t", "bldg-res", None, "RES Living Wing Temp", "Temperature", "°C", "Online", 22.1, 26.0, -38.0, 16.5, 0.0),
        ("sen-res-e", "bldg-res", None, "RES Net-Zero Meter", "Energy", "kW", "Online", 44.2, 85.0, -35.0, 9.0, 3.0),
        ("sen-pwr-s", "bldg-pwr", None, "PWR Microgrid PV Inverter", "Solar", "kW", "Online", 74.0, 95.0, 38.0, 11.0, 0.0),
        ("sen-pwr-e", "bldg-pwr", None, "PWR Chiller Plant Load", "Energy", "kW", "Online", 82.0, 120.0, 35.0, 6.5, 3.0),
    ]
    for sid, bid, rid, name, stype, unit, status, val, tmax, px, py, pz in sensors_data:
        db.add(
            Sensor(
                id=sid,
                building_id=bid,
                room_id=rid,
                name=name,
                sensor_type=stype,
                unit=unit,
                status=status,
                current_value=val,
                threshold_max=tmax,
                pos_x=px,
                pos_y=py,
                pos_z=pz,
                last_updated=now_str,
                is_simulated_demo=True,
            )
        )

    # 24-hour Campus Telemetry Series (clearly marked simulated demo)
    for h in range(24):
        occ_factor = 0.06 if (h < 6 or h > 21) else (0.28 + 0.68 * math.sin(math.pi * (h - 6) / 15.0))
        solar_kw = round(310.0 * (math.sin(math.pi * (h - 6) / 12.0) ** 1.3), 1) if 6 <= h <= 18 else 0.0
        energy = round(230.0 + 490.0 * occ_factor, 1)
        occ = int(round(1450 * occ_factor))
        temp = round(21.2 + 2.3 * occ_factor, 1)
        co2 = round(425.0 + 380.0 * occ_factor, 0)
        pm25 = round(8.5 + 6.0 * occ_factor, 1)
        db.add(
            TelemetryReading(
                building_id=None,
                hour_index=h,
                timestamp_label=f"{h:02d}:00",
                energy_kwh=energy,
                solar_kwh=solar_kw,
                occupancy=occ,
                temperature_c=temp,
                co2_ppm=co2,
                pm25_ugm3=pm25,
                is_simulated_demo=True,
            )
        )

    # Default saved scenario
    db.add(
        SimulationScenario(
            id="scen-eco-default",
            name="Eco Smart-Campus Preset",
            hvac_setpoint_c=23.5,
            hvac_eco_mode=True,
            lighting_level_pct=70,
            smart_dimming=True,
            occupancy_multiplier=1.0,
            schedule_start_hour=8,
            schedule_end_hour=19,
            weekend_setback=True,
            solar_offset_enabled=True,
            baseline_kwh=5690.0,
            projected_kwh=3920.0,
            savings_pct=31.1,
            created_at=now_str,
        )
    )

    db.commit()
