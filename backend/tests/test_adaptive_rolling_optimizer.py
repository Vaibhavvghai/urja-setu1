import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app import models
from app.adaptive_rolling_optimizer import (
    OptimizerPlanStore,
    solve_rolling_horizon_drawdown_plan,
    generate_optimizer_explanation
)

def test_solve_rolling_horizon_drawdown_plan_optimal(db_session: Session):
    store = OptimizerPlanStore()
    store.reset()
    
    plan = solve_rolling_horizon_drawdown_plan(db_session, horizon_days=30, policy_mode="balanced")
    assert plan["plan_version"] == 1
    assert plan["solver_status"] in ("optimal", "feasible_with_warnings")
    assert len(plan["timeline"]) == 30
    
    # Check bounds
    for row in plan["timeline"]:
        assert row["opening_reserve"] >= 0.0
        assert row["closing_reserve"] >= 0.0
        assert row["reserve_drawdown"] >= 0.0
        assert row["reserve_drawdown"] <= 0.12  # default max daily limit

def test_planning_mode_p50_vs_p90(db_session: Session):
    store = OptimizerPlanStore()
    store.reset()
    
    plan_p50 = solve_rolling_horizon_drawdown_plan(db_session, horizon_days=15, planning_mode="expected")
    plan_p90 = solve_rolling_horizon_drawdown_plan(db_session, horizon_days=15, planning_mode="conservative")
    
    assert plan_p50["plan_version"] == 1
    assert plan_p90["plan_version"] == 2
    assert plan_p50["plan_id"] != plan_p90["plan_id"]

def test_custom_floor_and_infeasibility(db_session: Session):
    store = OptimizerPlanStore()
    store.reset()
    
    # Setting an unrealistically high reserve floor (e.g. 10.0 MMT when stock is 5.33 MMT) should flag floor breaches
    plan = solve_rolling_horizon_drawdown_plan(
        db_session,
        horizon_days=10,
        custom_reserve_floor=10.00
    )
    assert any(row["reserve_floor_breach"] for row in plan["timeline"])

def test_optimizer_endpoints_and_approval_flow(client: TestClient):
    # Status endpoint
    r1 = client.get("/reserve-optimizer/status")
    assert r1.status_code == 200
    assert r1.json()["optimizer_status"] == "ready"
    
    # Inputs current endpoint
    r2 = client.get("/reserve-optimizer/inputs/current")
    assert r2.status_code == 200
    assert "sector_profiles" in r2.json()
    
    # Optimize endpoint
    r3 = client.post("/reserve-optimizer/optimize?horizon_days=15&policy_mode=critical_services_first")
    assert r3.status_code == 200
    plan_data = r3.json()
    plan_id = plan_data["plan_id"]
    assert plan_data["approval_status"] == "pending"
    
    # Explanation endpoint
    r4 = client.get(f"/reserve-optimizer/plans/{plan_id}/explanation")
    assert r4.status_code == 200
    assert "situation_summary" in r4.json()
    
    # Approve endpoint
    r5 = client.post(f"/reserve-optimizer/plans/{plan_id}/approve")
    assert r5.status_code == 200
    assert r5.json()["status"] == "ok"
    
    # Verify current plan shows approved status
    r6 = client.get(f"/reserve-optimizer/plans/{plan_id}")
    assert r6.status_code == 200
    assert r6.json()["approval_status"] == "approved"

def test_compare_profiles_endpoint(client: TestClient):
    r = client.post("/reserve-optimizer/compare-profiles")
    assert r.status_code == 200
    data = r.json()
    assert len(data["profiles"]) == 4
    assert "comparison_summary" in data

def test_additional_and_reduced_drawdown_separation(db_session: Session):
    store = OptimizerPlanStore()
    store.reset()
    
    # 1. Baseline optimization plan
    plan1 = solve_rolling_horizon_drawdown_plan(db_session, horizon_days=10, custom_daily_limit=0.10)
    assert "reduced_drawdown" in plan1["advisory_action"]
    
    # 2. Plan with reduced daily ceiling
    plan2 = solve_rolling_horizon_drawdown_plan(db_session, horizon_days=10, custom_daily_limit=0.04)
    # Check that reduced drawdown is recorded correctly
    day1_red = plan2["advisory_action"]["reduced_drawdown"]["crude_oil"]
    assert day1_red >= 0.0

def test_deterministic_reproducibility_on_repeat_run(db_session: Session):
    store = OptimizerPlanStore()
    store.reset()
    
    plan_a = solve_rolling_horizon_drawdown_plan(db_session, horizon_days=15, policy_mode="balanced")
    plan_b = solve_rolling_horizon_drawdown_plan(db_session, horizon_days=15, policy_mode="balanced")
    
    assert plan_a["objective_values"] == plan_b["objective_values"]
    assert plan_a["timeline"][0]["closing_reserve"] == plan_b["timeline"][0]["closing_reserve"]

def test_advisory_non_execution_guarantee(client: TestClient, db_session: Session):
    # Fetch initial stock in DB
    crude_before = db_session.query(models.CommodityReserve).filter(
        models.CommodityReserve.commodity == models.RouteCommodity.CRUDE
    ).first()
    stock_before = crude_before.current_reserve_volume
    
    # Trigger optimization & approve plan
    r = client.post("/reserve-optimizer/optimize")
    plan_id = r.json()["plan_id"]
    client.post(f"/reserve-optimizer/plans/{plan_id}/approve")
    
    # Verify DB stock remains strictly unchanged (No automatic release!)
    crude_after = db_session.query(models.CommodityReserve).filter(
        models.CommodityReserve.commodity == models.RouteCommodity.CRUDE
    ).first()
    assert crude_after.current_reserve_volume == stock_before

