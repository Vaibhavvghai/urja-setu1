import pytest
import datetime
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app import models
from app.models import Shipment, Route, Port, ShipmentStatus, RouteCommodity
from app.live_control_loop import (
    LiveStateStore,
    resolve_shipment_vessel_identity,
    calculate_route_progress,
    calculate_live_eta,
    calculate_shipment_vulnerability,
    recalculate_live_reserve_plan,
)

def test_vessel_identity_resolution(db_session: Session):
    shipment = db_session.query(Shipment).filter(Shipment.status == ShipmentStatus.IN_TRANSIT).first()
    assert shipment is not None
    
    ident = resolve_shipment_vessel_identity(shipment, db_session)
    assert ident["shipment_id"] == shipment.id
    assert ident["match_status"] == "matched"
    # IMO should be present or mock-seeded
    assert "imo" in ident or "imo_id" in ident

def test_route_progress_deterministic(db_session: Session):
    shipment = db_session.query(Shipment).filter(Shipment.status == ShipmentStatus.IN_TRANSIT).first()
    route = shipment.route
    
    # 1. Coordinate directly at origin port
    orig_port = db_session.query(Port).filter(Port.id == route.origin_port_id).first()
    prog_start = calculate_route_progress(orig_port.lat, orig_port.lon, route, db_session)
    assert prog_start["progress_pct"] == 0.0
    assert prog_start["route_state"] == "on_route"
    
    # 2. Coordinate directly at destination port
    dest_port = db_session.query(Port).filter(Port.id == route.destination_port_id).first()
    prog_end = calculate_route_progress(dest_port.lat, dest_port.lon, route, db_session)
    assert prog_end["progress_pct"] == 100.0
    assert prog_end["distance_remaining_nm"] == 0.0

def test_vulnerability_clamp_and_factors():
    # Shipment vulnerability is never below 10%
    vessel_state = {"position_age_minutes": 10.0, "speed_knots": 14.5}
    route_progress = {"route_state": "on_route", "cross_track_distance_nm": 5.0, "distance_remaining_nm": 100.0}
    eta_data = {"delay_hours": 2.0}
    
    vuln = calculate_shipment_vulnerability(vessel_state, route_progress, eta_data)
    assert vuln["minimum_vulnerability"] == 0.10
    assert vuln["effective_vulnerability"] == 0.10  # clamped to minimum
    assert vuln["risk_level"] == "normal"
    
    # Dynamic risks should increase vulnerability
    vessel_state_stale = {"position_age_minutes": 150.0, "speed_knots": 14.5}
    route_progress_deviated = {"route_state": "major_deviation", "cross_track_distance_nm": 150.0, "distance_remaining_nm": 100.0}
    eta_data_delayed = {"delay_hours": 50.0}
    
    vuln_high = calculate_shipment_vulnerability(vessel_state_stale, route_progress_deviated, eta_data_delayed)
    assert vuln_high["effective_vulnerability"] > 0.10
    # Confirm clamping to max 0.95
    assert vuln_high["effective_vulnerability"] <= 0.95
    assert vuln_high["risk_level"] in ("high", "critical")

def test_live_reserve_timeline_drawdown_non_negative(db_session: Session):
    store = LiveStateStore()
    store.reset()
    
    plan = recalculate_live_reserve_plan(1, db_session)
    timeline = plan["timeline"]
    
    for row in timeline:
        assert row["opening_reserve"] >= 0.0
        assert row["closing_reserve"] >= 0.0
        assert row["planned_drawdown"] >= 0.0
        assert row["additional_drawdown"] >= 0.0

def test_live_plan_idempotency_and_versioning(db_session: Session):
    store = LiveStateStore()
    store.reset()
    
    # 1. Initial calculation
    plan1 = recalculate_live_reserve_plan(1, db_session)
    assert plan1["plan_version"] == 1
    
    # 2. Repeated calculation with identical inputs should not create a new plan version
    plan2 = recalculate_live_reserve_plan(1, db_session)
    assert plan2["plan_version"] == 1
    assert plan2["plan_id"] == plan1["plan_id"]
    
    # 3. Simulate new input (change in vessel state)
    shipment = db_session.query(Shipment).filter(Shipment.status == ShipmentStatus.IN_TRANSIT).first()
    ident = resolve_shipment_vessel_identity(shipment, db_session)
    imo = ident["imo"]
    
    # Add coordinates in store
    store.vessel_states[imo] = {
        "shipment_id": shipment.id,
        "imo": imo,
        "latitude": 15.0,
        "longitude": 60.0,
        "speed_knots": 10.0,
        "position_timestamp": datetime.datetime.utcnow().isoformat(),
        "received_at": datetime.datetime.utcnow().isoformat(),
        "provider": "simulation",
        "source_type": "simulated",
        "position_age_minutes": 150.0,  # stale position triggers risk recalc
        "freshness_status": "stale"
    }
    
    # Trigger recalculation
    plan3 = recalculate_live_reserve_plan(1, db_session)
    assert plan3["plan_version"] == 2
    assert plan3["plan_id"] != plan1["plan_id"]

def test_endpoints_scenario_lifecycle_and_replay(client: TestClient):
    # Scenario start / pause / resume / stop lifecycle endpoints
    r1 = client.post("/live-reserve/scenarios/1/start")
    assert r1.status_code == 200
    assert r1.json()["status"] == "ok"
    
    r2 = client.post("/live-reserve/scenarios/1/pause")
    assert r2.status_code == 200
    assert r2.json()["status"] == "ok"
    
    # Replay start
    r3 = client.post("/live-reserve/replay/start")
    assert r3.status_code == 200
    assert r3.json()["status"] == "ok"
    
    # Status endpoint check
    r4 = client.get("/live-reserve/status")
    assert r4.status_code == 200
    data = r4.json()
    assert data["control_loop_status"] in ("running", "paused", "stopped")
    assert data["provider_status"] == "simulation"
    
    # Plan current
    r5 = client.get("/live-reserve/plan/current")
    assert r5.status_code == 200
    assert "plan_version" in r5.json()
    
    # Explain endpoint
    r6 = client.post("/live-reserve/explain")
    assert r6.status_code == 200
    assert "situation_summary" in r6.json()
    assert "reserve_effect" in r6.json()
