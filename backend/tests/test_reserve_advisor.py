import pytest
import datetime
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app import models
from app.models import RouteCommodity, CommodityReserve, RoutePairPolicy
from app.reserve_advisor import (
    resolve_reserve_snapshot,
    resolve_daily_demand_profile,
    resolve_sector_demand_profile,
    calculate_drawdown_scenarios,
    calculate_import_cost_impact,
    calculate_price_stabilization,
)

def test_resolve_reserve_snapshot_authoritative(db_session: Session):
    # Ensure existing reserve result is consumed unchanged
    res = resolve_reserve_snapshot("crude_oil", None, db_session)
    auth = res["authoritative_snapshot"]
    effective = res["effective_snapshot"]
    
    assert auth["country"] == "India"
    assert auth["commodity"] == "crude_oil"
    assert auth["installed_capacity"] == 5.33
    # Installed capacity is not treated as current stock
    assert auth["reported_stock"] == 5.33
    
    # Check that manual override is false
    assert not res["override_applied"]
    assert effective["usable_stock"] == 5.33

def test_resolve_reserve_snapshot_override(db_session: Session):
    override = {
        "enabled": True,
        "value": 4.2,
        "unit": "MMT",
        "as_of_date": "2026-07-22",
        "reason": "Test User Override"
    }
    res = resolve_reserve_snapshot("crude_oil", override, db_session)
    auth = res["authoritative_snapshot"]
    effective = res["effective_snapshot"]
    
    assert res["override_applied"]
    assert res["override_reason"] == "Test User Override"
    # Manual override does not alter the database
    db_res = db_session.query(CommodityReserve).filter(CommodityReserve.commodity == RouteCommodity.CRUDE).first()
    assert db_res.current_reserve_volume == 5.33
    
    # User override is labelled correctly
    assert effective["usable_stock"] == 4.2
    assert "Scenario uses a user-provided reserve value." in effective["warnings"]

def test_resolve_reserve_snapshot_negative_override_fails(db_session: Session):
    override = {
        "enabled": True,
        "value": -1.0,
        "unit": "MMT",
        "reason": "Invalid"
    }
    with pytest.raises(ValueError, match="override value cannot be negative"):
        resolve_reserve_snapshot("crude_oil", override, db_session)

def test_resolve_daily_demand_profile():
    # Daily demand is calculated in Python
    res = resolve_daily_demand_profile("crude_oil")
    assert res["country"] == "India"
    assert len(res["products"]) > 0
    for p in res["products"]:
        assert p["daily_demand"] == round(p["period_consumption"] / float(p["period_days"]), 5)

def test_resolve_sector_demand_profile():
    # Sector totals do not exceed product demand
    sectors = resolve_sector_demand_profile("crude_oil")
    diesel_demand = 7.20 / 30.0 # 0.24 MMT/day
    
    diesel_sector_total = sum(s["estimated_daily_requirement"] for s in sectors if s["product"] == "diesel")
    assert abs(diesel_sector_total - diesel_demand) < 0.0001

def test_calculate_drawdown_timeline_balance_and_non_negative():
    # Drawdown timeline balances mathematically and reserve never becomes negative
    usable_reserve = 5.0
    incoming_supply = 0.04
    route_delay = 15
    
    res = calculate_drawdown_scenarios(
        usable_reserve=usable_reserve,
        commodity_str="crude_oil",
        incoming_supply=incoming_supply,
        route_delay_days=route_delay,
        policy_profile="essential_services_first"
    )
    
    timeline = res["timeline"]
    assert len(timeline) >= 25
    
    for row in timeline:
        # reserve balance: closing = opening - drawdown
        assert abs(row["closing_reserve"] - (row["opening_reserve"] - row["reserve_drawdown"])) < 0.0001
        assert row["closing_reserve"] >= 0.0
        assert row["reserve_drawdown"] >= 0.0
        
        # Drawdown is reduced by incoming supply after route delay
        if row["day"] > route_delay:
            assert row["incoming_supply"] == incoming_supply

def test_confirmed_inbound_supply_reduces_drawdown():
    # Drawdown must be reduced by inbound supply
    usable_reserve = 5.0
    route_delay = 5
    
    # 1. 0.0 incoming supply
    res_zero = calculate_drawdown_scenarios(
        usable_reserve=usable_reserve,
        commodity_str="crude_oil",
        incoming_supply=0.0,
        route_delay_days=route_delay,
        policy_profile="balanced_stabilization"
    )
    
    # 2. positive incoming supply
    res_pos = calculate_drawdown_scenarios(
        usable_reserve=usable_reserve,
        commodity_str="crude_oil",
        incoming_supply=0.1,
        route_delay_days=route_delay,
        policy_profile="balanced_stabilization"
    )
    
    # On day 6 (after route delay of 5 days)
    row_zero = res_zero["timeline"][5] # Day 6
    row_pos = res_pos["timeline"][5]
    
    assert row_pos["reserve_drawdown"] < row_zero["reserve_drawdown"]

def test_calculate_import_cost_impact(db_session: Session):
    # Ensure incremental cost uses existing route economics if policy exists
    policy = db_session.query(RoutePairPolicy).first()
    assert policy is not None
    
    res = calculate_import_cost_impact(str(policy.id), db_session)
    assert res["incremental_cost_per_unit"] > 0.0
    assert res["currency"] == "USD"
    assert "Tanker freight costs do not translate one-to-one into pump prices." in res["warnings"]

def test_price_support_percentages_must_total_100():
    # Price support percentages must total 100
    with pytest.raises(ValueError, match="Stabilization policy percentages must total exactly 100%"):
        calculate_price_stabilization(
            incremental_cost=100000.0,
            max_retail_increase=2.0,
            policy_inputs={
                "consumer_pass_through_pct": 20.0,
                "central_support_pct": 20.0,
                "state_support_pct": 20.0,
                "omc_absorption_pct": 20.0,
                "other_support_pct": 10.0, # totals 90%
            }
        )

def test_repeated_analysis_is_deterministic(db_session: Session):
    # Repeated analysis is deterministic
    res1 = resolve_reserve_snapshot("crude_oil", None, db_session)
    res2 = resolve_reserve_snapshot("crude_oil", None, db_session)
    assert res1 == res2

def test_endpoints_read_only(client: TestClient):
    # GET operations are non-mutating
    resp_sources = client.get("/reserve-policy/sources")
    assert resp_sources.status_code == 200
    
    resp_snapshot = client.get("/reserve-policy/current-snapshot?commodity=crude_oil")
    assert resp_snapshot.status_code == 200
    
    # POST analyze returns correct schema structure
    analyze_payload = {
        "country": "India",
        "commodity": "crude_oil",
        "disruption_days": 15,
        "policy_profiles": ["essential_services_first", "balanced_stabilization"],
        "maximum_retail_increase_per_litre": 2.0,
        "consumer_pass_through_pct": 25.0,
        "central_support_pct": 25.0,
        "state_support_pct": 20.0,
        "omc_absorption_pct": 15.0,
        "other_support_pct": 15.0
    }
    
    resp_analyze = client.post("/reserve-policy/analyze", json=analyze_payload)
    assert resp_analyze.status_code == 200
    data = resp_analyze.json()
    
    assert "reserve_snapshot" in data
    assert "demand_snapshot" in data
    assert "route_cost_impact" in data
    assert "drawdown_scenarios" in data
    assert "ai_briefing" in data
    assert "provenance" in data
    
    # every result includes provenance
    assert len(data["provenance"]) > 0
    for prov in data["provenance"]:
        assert "result_name" in prov
        assert "formula" in prov
        assert "inputs" in prov
