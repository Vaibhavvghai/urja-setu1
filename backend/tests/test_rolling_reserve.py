import pytest
import datetime
import json
from app.main import (
    advance_cycle,
    compute_cost_benefit,
    compute_annualized_diversification_cost,
    compare_rolling_reserve_with_physical
)
from app import models

def test_post_route_pair_policy_success_and_conflict(client):
    # Retrieve primary and secondary routes for test
    routes = client.get("/routes").json()
    r_prim = routes[0]
    r_sec = routes[1]
    
    payload = {
        "primary_route_id": r_prim["id"],
        "secondary_route_id": r_sec["id"],
        "commodity": "lng",
        "origin_port_id": r_prim["origin_port_id"],
        "data_source": "simulated"
    }
    
    # 1. First POST creates policy
    res1 = client.post("/route-pair-policies", json=payload)
    assert res1.status_code == 201
    created = res1.json()
    assert created["primary_route_id"] == r_prim["id"]
    assert created["secondary_route_id"] == r_sec["id"]
    assert created["current_diversion_units"] == 1
    assert created["cycles_since_last_increment"] == 0
    assert created["status"] == "bootstrapping"
    
    # 2. Second identical POST returns 409 Conflict with existing_policy_id
    res2 = client.post("/route-pair-policies", json=payload)
    assert res2.status_code == 409
    body2 = res2.json()
    assert "existing_policy_id" in body2
    assert body2["existing_policy_id"] == created["id"]

def test_get_rolling_reserve_status(client):
    # Query for commodity with seeded policies (e.g. lpg)
    res_lpg = client.get("/rolling-reserve/lpg")
    assert res_lpg.status_code == 200
    data_lpg = res_lpg.json()
    assert data_lpg["commodity"] == "lpg"
    assert data_lpg["total_floating_reserve"] > 0
    assert len(data_lpg["policies"]) >= 2
    for p in data_lpg["policies"]:
        assert p["commodity"] == "lpg"
        assert "cumulative_in_transit_secondary" in p
        
    # Query for unknown/unseeded commodity returns wrapper object with total_floating_reserve: 0 and policies: []
    res_unknown = client.get("/rolling-reserve/nonexistent_commodity")
    assert res_unknown.status_code == 200
    data_unknown = res_unknown.json()
    assert data_unknown == {
        "commodity": "nonexistent_commodity",
        "total_floating_reserve": 0.0,
        "policies": []
    }

def test_cost_benefit_zero_history(client, db_session):
    # Primary route with no chokepoint (or chokepoint with 0 signals like Malacca)
    r_no_cp = db_session.query(models.Route).filter(models.Route.chokepoint_id == None).first()
    r_alt = db_session.query(models.Route).filter(models.Route.id != r_no_cp.id).first()
    
    policy = models.RoutePairPolicy(
        primary_route_id=r_no_cp.id,
        secondary_route_id=r_alt.id,
        commodity="crude",
        origin_port_id=r_no_cp.origin_port_id,
        data_source="simulated"
    )
    db_session.add(policy)
    db_session.commit()
    
    dc = models.DispatchCycle(route_pair_policy_id=policy.id, cycle_length_days=15, data_source="simulated")
    db_session.add(dc)
    db_session.commit()
    
    res = client.get(f"/route-pair-policies/{policy.id}/cost-benefit")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "insufficient_data"
    assert data["basis"]["days_of_history_used"] == 0
    assert data["basis"]["reason"] is not None

def test_cost_benefit_fewer_than_10_distinct_days(client, db_session):
    # Route on Bab-el-Mandeb which has 5 distinct days of signals seeded
    cp_bab = db_session.query(models.Chokepoint).filter(models.Chokepoint.name == "Bab-el-Mandeb").first()
    r_bab = db_session.query(models.Route).filter(models.Route.chokepoint_id == cp_bab.id).first()
    r_alt = db_session.query(models.Route).filter(models.Route.id != r_bab.id).first()
    
    policy = models.RoutePairPolicy(
        primary_route_id=r_bab.id,
        secondary_route_id=r_alt.id,
        commodity="crude",
        origin_port_id=r_bab.origin_port_id,
        data_source="simulated"
    )
    db_session.add(policy)
    db_session.commit()
    
    dc = models.DispatchCycle(route_pair_policy_id=policy.id, cycle_length_days=15, data_source="simulated")
    db_session.add(dc)
    db_session.commit()
    
    res = client.get(f"/route-pair-policies/{policy.id}/cost-benefit")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "insufficient_data"
    assert data["basis"]["days_of_history_used"] == 5
    assert "fewer than 10 days" in data["basis"]["reason"].lower()

def test_cost_benefit_missing_cycle_length(client, db_session):
    # Policy on Hormuz (12 distinct days) but missing cycle_length_days
    policies = client.get("/route-pair-policies?commodity=lng").json()
    p_id = policies[0]["id"]
    
    res = client.get(f"/route-pair-policies/{p_id}/cost-benefit")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "insufficient_data"
    assert data["basis"]["cycle_length_days"] is None
    assert data["basis"]["reason"] is not None

def test_cost_benefit_sufficient_history_and_cycle_length(client, db_session):
    # Policy 1 (LPG on Hormuz) has 12 distinct days of signals and cycle_length_days = 15
    policies = client.get("/route-pair-policies?commodity=lpg").json()
    p1 = policies[0]
    
    res = client.get(f"/route-pair-policies/{p1['id']}/cost-benefit")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "computed"
    assert data["marginal_cost"] is not None
    assert data["marginal_expected_benefit"] is not None
    assert isinstance(data["recommend_ceiling"], bool)
    assert data["basis"]["days_of_history_used"] == 12
    assert data["basis"]["disruption_probability_per_day"] == 3 / 12.0  # 3 high-severity days out of 12

def test_advance_cycle_increment_logic(db_session):
    # Find a route pair not in seed policies
    routes = db_session.query(models.Route).all()
    r1 = routes[2]
    r2 = routes[3]
    
    policy = models.RoutePairPolicy(
        primary_route_id=r1.id,
        secondary_route_id=r2.id,
        commodity="crude",
        origin_port_id=r1.origin_port_id,
        current_diversion_units=1,
        cycles_since_last_increment=0,
        status="steady_state",
        data_source="simulated"
    )
    db_session.add(policy)
    db_session.commit()
    db_session.refresh(policy)
    
    # 1st call to advance_cycle: cycles_since_last_increment becomes 1, diversion units stays 1
    p1 = advance_cycle(policy.id, db_session)
    assert p1.cycles_since_last_increment == 1
    assert p1.current_diversion_units == 1
    
    # 2nd call to advance_cycle: cycles_since_last_increment reaches 2 -> increments diversion units to 2, resets cycles to 0
    p2 = advance_cycle(policy.id, db_session)
    assert p2.cycles_since_last_increment == 0
    assert p2.current_diversion_units == 2

def test_advance_cycle_blocked_by_unresolved_flag(db_session):
    # Find another distinct route pair
    routes = db_session.query(models.Route).all()
    r1 = routes[4]
    r2 = routes[5]
    
    policy = models.RoutePairPolicy(
        primary_route_id=r1.id,
        secondary_route_id=r2.id,
        commodity="lng",
        origin_port_id=r1.origin_port_id,
        current_diversion_units=1,
        cycles_since_last_increment=1,
        status="steady_state",
        data_source="simulated"
    )
    db_session.add(policy)
    db_session.commit()
    db_session.refresh(policy)
    
    flag = models.PolicyReviewFlag(
        route_pair_policy_id=policy.id,
        reason="Test unresolved flag blocking increment",
        raised_at=datetime.datetime.utcnow(),
        resolved=False,
        data_source="simulated"
    )
    db_session.add(flag)
    db_session.commit()
    
    # Call advance_cycle (cycles_since_last_increment will become 2, but unresolved flag blocks diversion unit increment)
    p_advanced = advance_cycle(policy.id, db_session)
    assert p_advanced.cycles_since_last_increment == 2
    assert p_advanced.current_diversion_units == 1  # Not incremented!


def test_contract_validation_endpoint(client, db_session):
    # 1. Valid contract validation
    routes = db_session.query(models.Route).all()
    r1, r2 = routes[6], routes[7]
    policy = models.RoutePairPolicy(
        primary_route_id=r1.id, secondary_route_id=r2.id, commodity="crude", origin_port_id=r1.origin_port_id,
        independence_score=80, status="steady_state", data_source="simulated"
    )
    db_session.add(policy)
    db_session.commit()

    rel_pattern = json.dumps({
        "cycle_length_days": 10,
        "primary_route_id": r1.id,
        "secondary_route_id": r2.id,
        "releases": [{"release_epoch": 0, "expected_arrival_epoch": 5}]
    })
    dc = models.DispatchCycle(
        route_pair_policy_id=policy.id, cycle_length_days=10, release_pattern=rel_pattern,
        bootstrap_epochs_remaining=0, computed_at=datetime.datetime.utcnow(), data_source="simulated"
    )
    db_session.add(dc)
    db_session.commit()

    res = client.get(f"/route-pair-policies/{policy.id}/validate-contract")
    assert res.status_code == 200
    val_data = res.json()
    assert val_data["valid"] is True
    assert len(val_data["errors"]) == 0

    # 2. Malformed JSON pattern
    dc.release_pattern = "{invalid_json}"
    db_session.commit()
    res2 = client.get(f"/route-pair-policies/{policy.id}/validate-contract")
    assert res2.status_code == 200
    val_data2 = res2.json()
    assert val_data2["valid"] is False
    assert any("invalid JSON" in err for err in val_data2["errors"])

    # 3. Mismatched cycle length
    dc.release_pattern = json.dumps({"cycle_length_days": 999})
    db_session.commit()
    res3 = client.get(f"/route-pair-policies/{policy.id}/validate-contract")
    assert res3.status_code == 200
    val_data3 = res3.json()
    assert val_data3["valid"] is False
    assert any("does not match" in err for err in val_data3["errors"])


def test_ledger_reconciliation_in_transit_and_idempotency(db_session):
    routes = db_session.query(models.Route).all()
    r1, r2 = routes[8], routes[9]
    policy = models.RoutePairPolicy(
        primary_route_id=r1.id, secondary_route_id=r2.id, commodity="lpg", origin_port_id=r1.origin_port_id,
        status="steady_state", data_source="simulated"
    )
    db_session.add(policy)
    db_session.commit()

    today = datetime.date.today()
    s_in_transit = models.Shipment(
        route_id=r2.id, volume=0.08, departure_date=today - datetime.timedelta(days=2),
        eta=today + datetime.timedelta(days=5), status="in_transit", data_source="simulated"
    )
    s_delivered = models.Shipment(
        route_id=r2.id, volume=0.05, departure_date=today - datetime.timedelta(days=10),
        eta=today - datetime.timedelta(days=1), status="delivered", data_source="simulated"
    )
    s_cancelled = models.Shipment(
        route_id=r2.id, volume=0.05, departure_date=today - datetime.timedelta(days=1),
        eta=today + datetime.timedelta(days=5), status="cancelled", data_source="simulated"
    )
    db_session.add_all([s_in_transit, s_delivered, s_cancelled])
    db_session.commit()

    from app.main import reconcile_rolling_reserve_ledger
    l1 = reconcile_rolling_reserve_ledger(policy.id, today, db_session)
    assert l1.cumulative_in_transit_secondary == 0.08

    # Run again: idempotent check
    l2 = reconcile_rolling_reserve_ledger(policy.id, today, db_session)
    assert l2.id == l1.id
    assert l2.cumulative_in_transit_secondary == 0.08


def test_days_of_cover_endpoint(client):
    res = client.get("/rolling-reserve/lpg/days-of-cover")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["commodity"] == "lpg"
    assert data["floating_reserve"] >= 0
    assert data["floating_reserve_days_of_cover"] is not None

    res_unknown = client.get("/rolling-reserve/nonexistent/days-of-cover")
    assert res_unknown.status_code == 200
    assert res_unknown.json()["status"] == "insufficient_data"


def test_bootstrapping_policies_do_not_ramp(db_session):
    routes = db_session.query(models.Route).all()
    r1, r2 = routes[10], routes[11]
    policy = models.RoutePairPolicy(
        primary_route_id=r1.id, secondary_route_id=r2.id, commodity="crude", origin_port_id=r1.origin_port_id,
        current_diversion_units=1, cycles_since_last_increment=2, status="bootstrapping", data_source="simulated"
    )
    db_session.add(policy)
    db_session.commit()

    p_adv = advance_cycle(policy.id, db_session)
    assert p_adv.current_diversion_units == 1  # Did not ramp because status="bootstrapping"


def test_incremental_cost_formula_and_direction(client, db_session):
    policies = client.get("/route-pair-policies?commodity=lpg").json()
    p1 = policies[0]
    res = client.get(f"/route-pair-policies/{p1['id']}/economics")
    assert res.status_code == 200
    data = res.json()

    assert data["primary_route_total_cost"] >= 0
    assert data["secondary_route_total_cost"] >= 0
    assert data["incremental_cost"] == round(data["secondary_route_total_cost"] - data["primary_route_total_cost"], 2)
    assert data["cost_direction"] in ("premium", "saving", "equal")
    if data["incremental_cost"] < 0:
        assert data["estimated_saving"] == abs(data["incremental_cost"])
    else:
        assert data["estimated_saving"] is None


def test_monetary_rounding_and_precision(client):
    policies = client.get("/route-pair-policies?commodity=lpg").json()
    p1 = policies[0]
    res = client.get(f"/route-pair-policies/{p1['id']}/economics")
    data = res.json()

    assert str(data["incremental_cost"]).split(".")[1] if "." in str(data["incremental_cost"]) else "0"
    assert len(str(data["incremental_cost"]).split(".")[1]) <= 2


def test_cost_benefit_modes_and_breakeven(db_session):
    policy = db_session.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.commodity == "lpg").first()

    # Mode B: Non-Monetized (default)
    cb_b = compute_cost_benefit(policy.id, db_session)
    assert cb_b["comparison_mode"] == "non_monetized"
    assert cb_b["expected_monetary_benefit"] is None

    # Mode A: Monetized (with valid monetary value per tonne)
    cb_a = compute_cost_benefit(policy.id, db_session, monetary_value_per_volume_unit=500.0)
    assert cb_a["comparison_mode"] == "monetized"
    assert cb_a["expected_monetary_benefit"] is not None
    assert cb_a["break_even"]["disruption_probability"] is not None


def test_annualized_cost_and_missing_pattern(client, db_session):
    # Policy 1 has cycle_length_days=15 but release_pattern is null in seed
    policies = client.get("/route-pair-policies?commodity=lpg").json()
    p1 = policies[0]

    ann = compute_annualized_diversification_cost(p1["id"], db_session)
    assert ann["status"] == "insufficient_data"
    assert "release_pattern" in ann["basis"]["reason"].lower()

    # Now add release pattern and verify annualized calculation
    cycle = db_session.query(models.DispatchCycle).filter(models.DispatchCycle.route_pair_policy_id == p1["id"]).first()
    cycle.release_pattern = json.dumps({"releases": [{"release_epoch": 0}]})
    db_session.commit()

    ann_valid = compute_annualized_diversification_cost(p1["id"], db_session)
    assert ann_valid["status"] == "ok"
    assert ann_valid["annualized_incremental_cost"] is not None
    assert ann_valid["annual_secondary_dispatches"] > 0


def test_physical_reserve_benchmark_warnings():
    bench = compare_rolling_reserve_with_physical("lpg", 0.05, 200000.0)
    assert bench["available"] is True
    assert bench["benchmark_name"] == "ISPRL LPG Cavern Benchmark"
    assert len(bench["warnings"]) >= 3


def test_backtest_event_trails_and_steady_state_basis(client):
    res = client.get("/backtests/hormuz-2026/rolling-reserve")
    assert res.status_code == 200
    data = res.json()

    assert data["backtest"] == "hormuz_feb_mar_2026"
    assert "lpg" in data["commodities"]
    rr = data["commodities"]["lpg"]["rolling_reserve"]
    assert "events" in rr
    assert "identical_scenario_reason" in rr
    ss = data["commodities"]["lpg"]["steady_state"]
    assert ss["steady_state_units"] == 3
    assert ss["basis"] == "configured_policy_maximum"


def test_economic_summary_endpoint(client):
    res = client.get("/rolling-reserve/lpg/economic-summary")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["commodity"] == "lpg"
    assert "pitch_statement" in data
    assert "physical_reserve_benchmark" in data


def test_policy_review_flags_endpoints(client):
    policies = client.get("/route-pair-policies?commodity=lpg").json()
    p1 = policies[0]

    # 1. Create flag
    payload = {
        "route_pair_policy_id": p1["id"],
        "reason": "Correlated severity signal detected between primary and secondary route chokepoints",
        "data_source": "simulated"
    }
    post_res = client.post("/policy-review-flags", json=payload)
    assert post_res.status_code == 201
    created = post_res.json()
    assert created["route_pair_policy_id"] == p1["id"]
    assert created["resolved"] is False

    # 2. Get flags filter
    get_res = client.get(f"/policy-review-flags?route_pair_policy_id={p1['id']}&resolved=false")
    assert get_res.status_code == 200
    flags = get_res.json()
    assert len(flags) >= 1

    # 3. Patch flag to resolve
    patch_res = client.patch(f"/policy-review-flags/{created['id']}", json={"resolved": True})
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["resolved"] is True
    assert updated["resolved_at"] is not None


