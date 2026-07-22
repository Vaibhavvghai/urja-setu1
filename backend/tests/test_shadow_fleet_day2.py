import pytest
from app import models
from app.models import RouteCommodity

def test_get_flagged_vessels_all_reasons(client):
    response = client.get("/vessels/flagged")
    assert response.status_code == 200
    flagged = response.json()
    assert len(flagged) > 0
    
    # Euxine Sea (imo: 9345097, status: intermittent) -> Condition (a) only
    v_a = next((v for v in flagged if v["imo_id"] == "9345097"), None)
    assert v_a is not None
    assert "a" in v_a["flag_reasons"]
    assert "b" not in v_a["flag_reasons"]
    assert "c" not in v_a["flag_reasons"]
    
    # Vostok (imo: 9411223, status: active, has unresolved risk transit) -> Condition (b) only
    v_b = next((v for v in flagged if v["imo_id"] == "9411223"), None)
    assert v_b is not None
    assert "b" in v_b["flag_reasons"]
    assert "a" not in v_b["flag_reasons"]
    assert "c" not in v_b["flag_reasons"]
    
    # Kavkaz (imo: 9299446, status: active, has SAR observation after gap end) -> Condition (c) only
    v_c = next((v for v in flagged if v["imo_id"] == "9299446"), None)
    assert v_c is not None
    assert "c" in v_c["flag_reasons"]
    assert "a" not in v_c["flag_reasons"]
    assert "b" not in v_c["flag_reasons"]

def test_get_flagged_vessels_empty_db(client, db_session):
    db_session.query(models.CorridorRiskTransit).delete()
    db_session.query(models.SarObservation).delete()
    db_session.execute(models.Vessel.__table__.update().values(transponder_status="active"))
    db_session.commit()
    
    response = client.get("/vessels/flagged")
    assert response.status_code == 200
    assert response.json() == []

def test_get_confidence_scores_by_corridor(client):
    # Retrieve corridor Hormuz (id 1) which has both verified and dark_fleet scores
    response = client.get("/confidence-scores?corridor_id=1")
    assert response.status_code == 200
    scores = response.json()
    assert len(scores) == 2
    
    channel_types = [s["channel_type"] for s in scores]
    assert "verified" in channel_types
    assert "dark_fleet" in channel_types

def test_get_confidence_scores_invalid_corridor(client):
    response = client.get("/confidence-scores?corridor_id=99999")
    assert response.status_code == 404
    assert "Corridor not found" in response.json()["detail"]

def test_get_routes_confidence_fields(client):
    response = client.get("/routes")
    assert response.status_code == 200
    routes = response.json()
    
    # Route with chokepoint (e.g., Hormuz chokepoint_id=1)
    h_route = next((r for r in routes if r["chokepoint_id"] == 1), None)
    assert h_route is not None
    assert h_route["confidence"] is not None
    assert h_route["confidence"]["score"] == 92
    assert h_route["confidence"]["dark_fleet_alternative_confidence"] == 45
    
    # Route with no chokepoint_id
    no_cp_route = next((r for r in routes if r["chokepoint_id"] is None), None)
    if no_cp_route:
         assert no_cp_route["confidence"] is None

def test_get_route_alternates_confidence(client):
    routes = client.get("/routes").json()
    h_route = next((r for r in routes if r["chokepoint_id"] == 1), None)
    assert h_route is not None
    
    response = client.get(f"/routes/{h_route['id']}/alternates")
    assert response.status_code == 200
    alts = response.json()
    assert len(alts) > 0
    
    for alt in alts:
        if alt["chokepoint_id"] is None:
            assert alt["confidence"] is None

def test_dark_fleet_supply_endpoints(client):
    response = client.get("/dark-fleet-supply")
    assert response.status_code == 200
    supplies = response.json()
    assert len(supplies) == 3
    
    # Check that crude supply links to a confidence score and LPG / LNG do not
    crude = next(s for s in supplies if s["commodity"] == "crude")
    assert crude["confidence_score_id"] is not None
    
    lpg = next(s for s in supplies if s["commodity"] == "lpg")
    assert lpg["confidence_score_id"] is None
    
    # Check corridor filter
    c_id = crude["corridor_id"]
    response = client.get(f"/dark-fleet-supply?corridor_id={c_id}")
    assert response.status_code == 200
    filtered = response.json()
    assert len(filtered) > 0
    assert all(s["corridor_id"] == c_id for s in filtered)
    
    # Check non-matching filter returns empty list
    response = client.get("/dark-fleet-supply?commodity=lng&corridor_id=1")
    assert response.status_code == 200
    assert response.json() == []

    # Check invalid corridor returns 404
    response = client.get("/dark-fleet-supply?corridor_id=9999")
    assert response.status_code == 404
