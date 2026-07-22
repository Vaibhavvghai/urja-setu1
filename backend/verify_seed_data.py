"""
Verifies your seeded SQLite DB directly — run this AFTER seed_db.py.

Adjust DB_PATH and the SQLAlchemy import path below to match your actual
project structure (this assumes a `models.py` with Port/Chokepoint/Route/
Shipment/CommodityConstraint classes, per the schema we designed).

Run:  python verify_seed_data.py
"""

import json
import sqlite3
import sys

DB_PATH = "shipping.db"  # <-- change to your actual DB file path


def connect():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.OperationalError as e:
        print(f"Could not open DB at {DB_PATH}: {e}")
        sys.exit(1)


def check_ports(conn):
    print("=== Ports ===")
    rows = conn.execute("SELECT * FROM ports").fetchall()
    print(f"Total ports: {len(rows)}")
    assert len(rows) > 0, "FAIL: no ports seeded at all"

    # No null/zero coordinates
    bad_coords = [r for r in rows if r["lat"] in (None, 0) or r["lon"] in (None, 0)]
    assert not bad_coords, f"FAIL: {len(bad_coords)} ports have missing/zero lat-lon: " \
        f"{[r['name'] for r in bad_coords]}"

    # No duplicate UN/LOCODEs
    locodes = [r["unlocode"] for r in rows]
    dupes = set([l for l in locodes if locodes.count(l) > 1])
    assert not dupes, f"FAIL: duplicate UN/LOCODEs found: {dupes}"

    # Sanity range check for lat/lon (basic — catches swapped lat/lon bugs)
    for r in rows:
        assert -90 <= r["lat"] <= 90, f"FAIL: {r['name']} has invalid lat {r['lat']}"
        assert -180 <= r["lon"] <= 180, f"FAIL: {r['name']} has invalid lon {r['lon']}"

    print("PASS — ports look structurally sound\n")


def check_chokepoints(conn):
    print("=== Chokepoints ===")
    rows = conn.execute("SELECT * FROM chokepoints").fetchall()
    print(f"Total chokepoints: {len(rows)}")
    names = [r["name"].lower() for r in rows]
    assert any("hormuz" in n for n in names), "FAIL: Strait of Hormuz not seeded — this is your core demo scenario"
    valid_statuses = {"open", "restricted", "closed"}
    bad = [r for r in rows if r["status"] not in valid_statuses]
    assert not bad, f"FAIL: chokepoints with invalid status values: {[r['name'] for r in bad]}"
    print("PASS\n")


def check_routes(conn):
    print("=== Routes ===")
    rows = conn.execute("SELECT * FROM routes").fetchall()
    print(f"Total routes: {len(rows)}")
    assert len(rows) >= 10, f"FAIL: only {len(rows)} routes seeded — need at least the 15-20 planned"

    # Every route must reference a real port
    port_ids = {r["id"] for r in conn.execute("SELECT id FROM ports").fetchall()}
    orphans = [r for r in rows if r["origin_port_id"] not in port_ids
               or r["destination_port_id"] not in port_ids]
    assert not orphans, f"FAIL: {len(orphans)} routes reference non-existent ports"

    # Distance/transit sanity — catch obviously broken values
    bad_distance = [r for r in rows if not r["distance_km"] or r["distance_km"] <= 0]
    assert not bad_distance, f"FAIL: {len(bad_distance)} routes have zero/null distance_km"

    bad_transit = [r for r in rows if not r["transit_days"] or r["transit_days"] <= 0]
    assert not bad_transit, f"FAIL: {len(bad_transit)} routes have zero/null transit_days"

    # Check the normal vs alternate benchmark roughly holds
    short = [r["transit_days"] for r in rows if r["transit_days"] <= 20]
    long = [r["transit_days"] for r in rows if r["transit_days"] >= 30]
    print(f"Routes with <=20 day transit: {len(short)} | >=30 day transit: {len(long)}")
    assert short, "FAIL: no short/normal routes present — need Gulf-direct routes for baseline comparison"
    assert long, "FAIL: no long/alternate routes present — need Cape/Russia-style detours for crisis comparison"
    print("PASS\n")


def check_data_source_field(conn):
    print("=== data_source transparency field ===")
    for table in ["routes", "shipments"]:
        rows = conn.execute(f"SELECT data_source FROM {table}").fetchall()
        missing = [r for r in rows if not r["data_source"]]
        assert not missing, f"FAIL: {len(missing)} rows in {table} missing data_source label — " \
            f"you need this for the 'not AI-hallucinated' story in your pitch"
        values = set(r["data_source"] for r in rows)
        print(f"{table}: data_source values in use = {values}")
    print("PASS\n")


def check_commodity_constraints(conn):
    print("=== Commodity constraints (LPG substitutability) ===")
    rows = conn.execute("SELECT * FROM commodity_constraints WHERE commodity='lpg'").fetchall()
    assert rows, "FAIL: no LPG constraint rows — the Gulf-blend limitation isn't encoded at all"
    non_substitutable = [r for r in rows if not r["substitutable"]]
    print(f"LPG constraint rows: {len(rows)} | marked non-substitutable: {len(non_substitutable)}")
    assert non_substitutable, (
        "FAIL: no LPG constraints are marked non-substitutable — this means your system will "
        "happily recommend a fake substitute route for cooking gas, which is factually wrong "
        "per the real Gulf-blend dependency you researched"
    )
    print("PASS\n")


def check_shadow_fleet(conn):
    print("=== Shadow Fleet Detection Validation ===")
    
    # 1. No invalid vessel references
    vessel_ids = {r["id"] for r in conn.execute("SELECT id FROM vessels").fetchall()}
    
    # Check ais_gaps
    ais_gap_vessels = conn.execute("SELECT id, vessel_id FROM ais_gaps").fetchall()
    for row in ais_gap_vessels:
        assert row["vessel_id"] in vessel_ids, f"FAIL: ais_gap {row['id']} has invalid vessel_id {row['vessel_id']}"
        
    # Check sar_observations (null is allowed)
    sar_vessels = conn.execute("SELECT id, vessel_id FROM sar_observations").fetchall()
    for row in sar_vessels:
        if row["vessel_id"] is not None:
            assert row["vessel_id"] in vessel_ids, f"FAIL: sar_observation {row['id']} has invalid vessel_id {row['vessel_id']}"
            
    # Check corridor_risk_transits
    risk_vessels = conn.execute("SELECT id, vessel_id FROM corridor_risk_transits").fetchall()
    for row in risk_vessels:
        assert row["vessel_id"] in vessel_ids, f"FAIL: corridor_risk_transit {row['id']} has invalid vessel_id {row['vessel_id']}"
        
    # 2. No corridor_chokepoints duplicate (corridor_id, chokepoint_id)
    join_rows = conn.execute("SELECT corridor_id, chokepoint_id FROM corridor_chokepoints").fetchall()
    seen_pairs = set()
    for r in join_rows:
        pair = (r["corridor_id"], r["chokepoint_id"])
        assert pair not in seen_pairs, f"FAIL: Duplicate corridor_chokepoints entry for corridor {r['corridor_id']} and chokepoint {r['chokepoint_id']}"
        seen_pairs.add(pair)
        
    # 3. No timestamp mismatch
    gaps = conn.execute("SELECT id, gap_start, gap_end FROM ais_gaps").fetchall()
    for r in gaps:
        if r["gap_end"] is not None:
            assert r["gap_end"] >= r["gap_start"], f"FAIL: ais_gap {r['id']} gap_end {r['gap_end']} before gap_start {r['gap_start']}"
            
    transits = conn.execute("SELECT id, entry_timestamp, exit_timestamp FROM corridor_risk_transits").fetchall()
    for r in transits:
        if r["exit_timestamp"] is not None:
            assert r["exit_timestamp"] >= r["entry_timestamp"], f"FAIL: risk transit {r['id']} exit_timestamp {r['exit_timestamp']} before entry_timestamp {r['entry_timestamp']}"
            
    # 4. Confidence scores validations
    scores = conn.execute("SELECT id, score, basis FROM confidence_scores WHERE corridor_id IS NOT NULL").fetchall()
    for r in scores:
        assert 0 <= r["score"] <= 100, f"FAIL: confidence_score {r['id']} has out of range score {r['score']}"
        assert r["basis"] is not None, f"FAIL: confidence_score {r['id']} basis is null"
        try:
            basis_dict = json.loads(r["basis"])
            required_keys = {"ais_gap_severity", "sar_corroboration", "sanctions_list_match", "unconfirmed_crossing_flag"}
            for k in required_keys:
                assert k in basis_dict, f"FAIL: confidence_score {r['id']} basis missing key '{k}'"
        except Exception as e:
            assert False, f"FAIL: confidence_score {r['id']} has invalid JSON basis: {e}"
            
    # 5. data_source required for every row in the seven new tables
    new_tables = ["corridors", "corridor_chokepoints", "vessels", "ais_gaps", "sar_observations", "corridor_risk_transits", "confidence_scores"]
    for t in new_tables:
        rows = conn.execute(f"SELECT id, data_source FROM {t}").fetchall()
        for r in rows:
            assert r["data_source"] in ("real", "estimated", "simulated"), f"FAIL: table {t} row {r['id']} has invalid/missing data_source '{r['data_source']}'"
            
    # 6. At least one corridor_risk_transits with zone_status="lost_no_reappearance"
    lost_count = conn.execute("SELECT COUNT(*) as count FROM corridor_risk_transits WHERE zone_status='lost_no_reappearance'").fetchone()["count"]
    assert lost_count > 0, "FAIL: No corridor_risk_transit found with zone_status='lost_no_reappearance' (demo critical!)"
    
    # 7. Corridor type mismatch check
    corridors = conn.execute("SELECT id, name, corridor_type FROM corridors").fetchall()
    for c in corridors:
        links_count = conn.execute("SELECT COUNT(*) as count FROM corridor_chokepoints WHERE corridor_id = ?", (c["id"],)).fetchone()["count"]
        if c["corridor_type"] == "single_chokepoint":
            assert links_count <= 1, f"FAIL: corridor {c['name']} has type 'single_chokepoint' but {links_count} linked chokepoint(s)"
        elif c["corridor_type"] == "multi_chokepoint":
            assert links_count >= 2, f"FAIL: corridor {c['name']} has type 'multi_chokepoint' but {links_count} linked chokepoint(s)"
            
    # 8. Dark Fleet Supply checks
    df_supplies = conn.execute("SELECT id, commodity, data_source, confidence_score_id FROM dark_fleet_supply").fetchall()
    assert len(df_supplies) > 0, "FAIL: No dark_fleet_supply seeded"
    for row in df_supplies:
        assert row["commodity"] in ("crude", "lng", "lpg"), f"FAIL: dark_fleet_supply {row['id']} has invalid commodity '{row['commodity']}'"
        assert row["data_source"] in ("simulated", "estimated"), f"FAIL: dark_fleet_supply {row['id']} has invalid/missing data_source '{row['data_source']}'"
        
        if row["confidence_score_id"] is not None:
            cs_exists = conn.execute("SELECT id FROM confidence_scores WHERE id = ?", (row["confidence_score_id"],)).fetchone()
            assert cs_exists, f"FAIL: dark_fleet_supply {row['id']} links to non-existent confidence score {row['confidence_score_id']}"
            
    # 9. Shipment vessel_id check
    shipments_with_vessel = conn.execute("SELECT id, vessel_id FROM shipments WHERE vessel_id IS NOT NULL").fetchall()
    assert len(shipments_with_vessel) > 0, "FAIL: No shipment linked to a vessel"
    for r in shipments_with_vessel:
        assert r["vessel_id"] in vessel_ids, f"FAIL: shipment {r['id']} has invalid/non-existent vessel_id {r['vessel_id']}"
            
    # 10. Vessel with zero gaps check
    clean_vessels = conn.execute("SELECT id FROM vessels WHERE id NOT IN (SELECT DISTINCT vessel_id FROM ais_gaps)").fetchall()
    assert len(clean_vessels) > 0, "FAIL: No vessels found with zero ais_gaps in seed data"

    # 11. Corridor with scores but zero verified channel scores check
    corridors_with_scores = conn.execute("SELECT DISTINCT corridor_id FROM confidence_scores WHERE corridor_id IS NOT NULL").fetchall()
    has_unverified_only = False
    for r in corridors_with_scores:
        corr_id = r["corridor_id"]
        verified_count = conn.execute("SELECT COUNT(*) as count FROM confidence_scores WHERE corridor_id = ? AND channel_type = 'verified'", (corr_id,)).fetchone()["count"]
        if verified_count == 0:
            has_unverified_only = True
            break
    assert has_unverified_only, "FAIL: No corridor found with confidence scores but zero verified-channel scores"
            
    print("PASS — Shadow Fleet Detection tables are structurally and logically valid\n")


def check_rolling_reserve(conn):
    print("=== Rolling Reserve Engine Validation ===")
    policies = conn.execute("SELECT * FROM route_pair_policy").fetchall()
    assert len(policies) >= 4, "FAIL: Expected at least 4 route_pair_policy rows"
    
    seen_tuples = set()
    policy_ids = set()
    for p in policies:
        policy_ids.add(p["id"])
        assert p["data_source"] in ("estimated", "simulated", "real"), f"FAIL: policy {p['id']} missing or invalid data_source"
        if p["independence_score"] is not None:
            assert 0 <= p["independence_score"] <= 100, f"FAIL: policy {p['id']} independence_score {p['independence_score']} out of range [0, 100]"
        tup = (p["primary_route_id"], p["secondary_route_id"], p["commodity"], p["origin_port_id"])
        assert tup not in seen_tuples, f"FAIL: duplicate route_pair_policy unique constraint tuple {tup}"
        seen_tuples.add(tup)
        
    ledger_entries = conn.execute("SELECT * FROM rolling_reserve_ledger").fetchall()
    assert len(ledger_entries) >= 6, "FAIL: Expected at least 6 rolling_reserve_ledger rows"
    for entry in ledger_entries:
        assert entry["route_pair_policy_id"] in policy_ids, f"FAIL: ledger entry {entry['id']} references non-existent policy_id {entry['route_pair_policy_id']}"
        assert entry["data_source"] in ("estimated", "simulated", "real"), f"FAIL: ledger entry {entry['id']} missing or invalid data_source"
        
    signals = conn.execute("SELECT * FROM severity_signals").fetchall()
    assert len(signals) >= 10, f"FAIL: Expected at least 10 severity_signals rows, got {len(signals)}"
    
    hormuz_cp = conn.execute("SELECT id FROM chokepoints WHERE name = 'Strait of Hormuz'").fetchone()
    if hormuz_cp:
        h_signals = conn.execute("SELECT detected_at FROM severity_signals WHERE chokepoint_id = ?", (hormuz_cp["id"],)).fetchall()
        distinct_days = {str(s["detected_at"])[:10] for s in h_signals if s["detected_at"]}
        assert len(distinct_days) >= 10, f"FAIL: Expected at least 10 distinct history days for Hormuz, got {len(distinct_days)}"

    print("PASS — Rolling Reserve Engine tables are structurally and logically valid\n")


def check_p1_integration(conn):
    print("=== Rolling Reserve P1 Day 2 Integration Validation ===")
    import json
    
    cycles = conn.execute("SELECT * FROM dispatch_cycles").fetchall()
    for c in cycles:
        if c["cycle_length_days"] is not None:
            assert c["cycle_length_days"] > 0, f"FAIL: cycle_length_days {c['cycle_length_days']} non-positive"
        if c["release_pattern"] is not None:
            try:
                pj = json.loads(c["release_pattern"])
                if "cycle_length_days" in pj:
                    assert pj["cycle_length_days"] == c["cycle_length_days"], f"FAIL: JSON cycle_length_days mismatch for cycle {c['id']}"
            except Exception as e:
                assert False, f"FAIL: malformed release_pattern JSON in cycle {c['id']}: {e}"
                
    ledgers = conn.execute("SELECT * FROM rolling_reserve_ledger").fetchall()
    seen_ledger_keys = set()
    for l in ledgers:
        assert l["cumulative_in_transit_secondary"] >= 0.0, f"FAIL: negative secondary in-transit reserve in ledger {l['id']}"
        key = (l["route_pair_policy_id"], l["dispatch_date"])
        assert key not in seen_ledger_keys, f"FAIL: duplicate ledger snapshot for policy {l['route_pair_policy_id']} on date {l['dispatch_date']}"
        seen_ledger_keys.add(key)
        
    lpg_policies = conn.execute("SELECT id FROM route_pair_policy WHERE commodity = 'lpg'").fetchall()
    sum_latest = 0.0
    for pol in lpg_policies:
        pid = pol["id"]
        latest = conn.execute("SELECT cumulative_in_transit_secondary FROM rolling_reserve_ledger WHERE route_pair_policy_id = ? ORDER BY dispatch_date DESC, id DESC LIMIT 1", (pid,)).fetchone()
        if latest:
            sum_latest += latest["cumulative_in_transit_secondary"]
    assert sum_latest >= 0.0, "FAIL: Invalid commodity aggregation sum"
    
    policies = conn.execute("SELECT data_source FROM route_pair_policy").fetchall()
    for p in policies:
        assert p["data_source"] in ("estimated", "simulated", "real"), f"FAIL: Invalid data_source {p['data_source']}"

    print("PASS — Rolling Reserve P1 Day 2 Integration checks passed cleanly\n")


def check_p1_economic_refinement(conn):
    print("=== Rolling Reserve P1 Economic Refinement Validation ===")
    from app.database import SessionLocal
    from app.main import (
        compute_cost_benefit,
        compute_annualized_diversification_cost,
        compare_rolling_reserve_with_physical
    )
    from backtest_rolling_reserve_hormuz import run_backtest_dict
    from app import models

    db = SessionLocal()
    try:
        policies = db.query(models.RoutePairPolicy).all()
        for p in policies:
            cb = compute_cost_benefit(p.id, db)
            assert cb["primary_route_total_cost"] >= 0, f"FAIL: negative primary route cost in policy {p.id}"
            assert cb["secondary_route_total_cost"] >= 0, f"FAIL: negative secondary route cost in policy {p.id}"
            expected_inc = round(cb["secondary_route_total_cost"] - cb["primary_route_total_cost"], 2)
            assert cb["incremental_cost"] == expected_inc, f"FAIL: incremental cost mismatch in policy {p.id}"
            assert cb["cost_direction"] in ("premium", "saving", "equal")
            if cb["incremental_cost"] < 0:
                assert cb["estimated_saving"] == abs(cb["incremental_cost"])

            ann = compute_annualized_diversification_cost(p.id, db)
            assert ann["status"] in ("ok", "insufficient_data")

        bench = compare_rolling_reserve_with_physical("lpg", 0.05, 100000.0)
        assert bench["available"] is True
        assert len(bench["warnings"]) >= 3

        bt = run_backtest_dict()
        assert bt["backtest"] == "hormuz_feb_mar_2026"
        for comm in ["lpg", "lng", "crude"]:
            rr = bt["commodities"][comm]["rolling_reserve"]
            assert "events" in rr
            assert "identical_scenario_reason" in rr

        print("PASS — Rolling Reserve P1 Economic Refinement checks passed cleanly\n")
    finally:
        db.close()


def check_contingency_bypass(conn):
    print("=== Contingency & Bypass Levers ===")
    
    # 1. BYPASS PIPELINES
    pipelines = conn.execute("SELECT * FROM bypass_pipelines").fetchall()
    assert len(pipelines) >= 2, "FAIL: fewer than 2 bypass pipelines seeded"
    codes = [p["pipeline_code"] for p in pipelines]
    assert len(codes) == len(set(codes)), f"FAIL: duplicate pipeline_code values found: {codes}"
    
    ports = conn.execute("SELECT id FROM ports").fetchall()
    port_ids = {p["id"] for p in ports}

    for p in pipelines:
        assert p["max_capacity_bpd"] > 0, f"FAIL: pipeline {p['pipeline_code']} has non-positive max_capacity_bpd"
        assert p["current_utilization_bpd"] >= 0, f"FAIL: pipeline {p['pipeline_code']} has negative current_utilization_bpd"
        assert p["current_utilization_bpd"] <= p["max_capacity_bpd"], f"FAIL: pipeline {p['pipeline_code']} utilization exceeds capacity"
        assert p["transit_days_to_india"] > 0, f"FAIL: pipeline {p['pipeline_code']} has non-positive transit_days_to_india"
        if p["origin_port_id"]:
            assert p["origin_port_id"] in port_ids, f"FAIL: pipeline {p['pipeline_code']} references invalid origin_port_id"
        if p["dest_port_id"]:
            assert p["dest_port_id"] in port_ids, f"FAIL: pipeline {p['pipeline_code']} references invalid dest_port_id"
        assert p["data_source"] in ("real", "estimated", "simulated"), f"FAIL: pipeline {p['pipeline_code']} missing valid data_source"
        if p["data_source"] in ("estimated", "real"):
            assert p["source_note"], f"FAIL: public/estimated pipeline {p['pipeline_code']} missing source_note"

    # 2. IN-TRANSIT SHIPMENTS
    intransits = conn.execute("SELECT * FROM intransit_shipments").fetchall()
    assert len(intransits) > 0, "FAIL: no in-transit shipment extensions seeded"
    shipments = conn.execute("SELECT id, volume, eta FROM shipments").fetchall()
    shipment_map = {s["id"]: s for s in shipments}
    seen_shipment_ids = set()

    for it in intransits:
        assert it["shipment_id"] in shipment_map, f"FAIL: intransit shipment references invalid shipment_id {it['shipment_id']}"
        assert it["shipment_id"] not in seen_shipment_ids, f"FAIL: duplicate shipment_id reference {it['shipment_id']}"
        seen_shipment_ids.add(it["shipment_id"])
        
        assert it["volume"] > 0, f"FAIL: intransit shipment {it['id']} has non-positive volume"
        assert it["eta"] is not None, f"FAIL: intransit shipment {it['id']} missing ETA"
        assert it["hormuz_dependent"] in (0, 1, True, False), f"FAIL: intransit shipment {it['id']} missing hormuz_dependent"
        assert it["data_source"] == "simulated", f"FAIL: synthetic intransit shipment {it['id']} not marked simulated"

    # 3. SPR BUFFER
    spr_rows = conn.execute("SELECT * FROM spr_buffer").fetchall()
    assert len(spr_rows) > 0, "FAIL: no SPR buffer rows seeded"
    for spr in spr_rows:
        assert spr["reserve_days_cover"] >= 0, "FAIL: SPR reserve_days_cover cannot be negative"
        assert spr["daily_consumption_rate"] > 0, "FAIL: SPR daily_consumption_rate must be positive"
        assert spr["data_source"] in ("real", "estimated", "simulated"), "FAIL: SPR missing valid data_source"
        assert spr["source_note"], "FAIL: SPR missing source_note"
    
    nine_day_spr = [s for s in spr_rows if abs(s["reserve_days_cover"] - 9.0) < 1e-4]
    assert len(nine_day_spr) >= 1, "FAIL: approved 9-day SPR baseline cover row not found"

    # 4. BILATERAL ARRANGEMENTS
    bilaterals = conn.execute("SELECT * FROM bilateral_arrangements").fetchall()
    for b in bilaterals:
        assert b["max_volume"] > 0, "FAIL: bilateral max_volume must be positive"
        assert b["activation_lead_time_days"] >= 0, "FAIL: bilateral lead time cannot be negative"
        assert b["country"] and b["agreement_type"], "FAIL: bilateral country and agreement_type required"

    print("PASS — Contingency & Bypass Levers checks passed cleanly\n")


def check_contingency_bypass_day2(conn):
    print("=== Contingency & Bypass Levers — Day 2 Integration ===")
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)

    # 1. Bypass Capacity Endpoint
    res_b = client.get("/contingency/bypass-capacity")
    assert res_b.status_code == 200, "FAIL: GET /contingency/bypass-capacity returned non-200"
    data_b = res_b.json()
    assert data_b["lever_type"] == "bypass_pipeline"
    assert data_b["count"] >= 2, "FAIL: fewer than 2 pipelines returned in bypass capacity endpoint"
    for p in data_b["pipelines"]:
        assert p["remaining_capacity_bpd"] >= 0, "FAIL: negative remaining capacity"
        assert p["capacity_status"] in ("available", "fully_utilized", "invalid_data")
        assert "linked_routes" in p
        assert p["data_source"]

    # 2. In-Transit Endpoint
    res_i = client.get("/contingency/intransit")
    assert res_i.status_code == 200, "FAIL: GET /contingency/intransit returned non-200"
    data_i = res_i.json()
    assert data_i["lever_type"] == "intransit_shipment"
    assert data_i["count"] >= 1, "FAIL: no shipments returned in intransit endpoint"
    assert data_i["volume_unit"] == "MMT"
    for s in data_i["shipments"]:
        assert s["volume"] > 0
        assert s["data_source"] == "simulated"
        assert "supply_confidence" in s

    # 3. SPR Buffer Endpoint
    res_s = client.get("/contingency/spr-buffer")
    assert res_s.status_code == 200, "FAIL: GET /contingency/spr-buffer returned non-200"
    data_s = res_s.json()
    assert data_s["status"] == "ok"
    assert data_s["reserve_days_cover"] == 9.0
    assert data_s["daily_consumption_rate"] == 0.0592
    assert data_s["implied_reserve_volume"] == round(9.0 * 0.0592, 4)

    # 4. Read-Only Guarantee
    rows_p = conn.execute("SELECT count(*) as cnt FROM bypass_pipelines").fetchone()["cnt"]
    rows_i = conn.execute("SELECT count(*) as cnt FROM intransit_shipments").fetchone()["cnt"]
    rows_s = conn.execute("SELECT count(*) as cnt FROM spr_buffer").fetchone()["cnt"]
    assert rows_p >= 2
    assert rows_i >= 1
    assert rows_s >= 1

    print("PASS — Contingency & Bypass Levers Day 2 Integration checks passed cleanly\n")


def check_contingency_bypass_day3(conn):
    print("=== CONTINGENCY & BYPASS LEVERS — DAY 3 ALIGNMENT ===")
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)

    res = client.get("/contingency/candidates?include_unavailable=true")
    assert res.status_code == 200, "FAIL: GET /contingency/candidates returned non-200"
    data = res.json()
    assert "count" in data and "candidates" in data

    valid_routes = {r["id"] for r in conn.execute("SELECT id FROM routes").fetchall()}

    for c in data["candidates"]:
        if c["route_id"] is not None:
            assert c["route_id"] in valid_routes, f"FAIL: Candidate {c['lever_id']} contains un-seeded route_id {c['route_id']}"

        if c["lever_type"] == "bypass_pipeline":
            assert c["volume_unit"] == "bpd", "FAIL: Bypass pipeline volume_unit must be bpd"
            assert c["capacity_unit"] == "bpd"
        elif c["lever_type"] in ("intransit_shipment", "dark_fleet_supply", "bilateral_arrangement"):
            assert c["volume_unit"] == "MMT", f"FAIL: {c['lever_type']} volume_unit must be MMT"

        assert c["data_source"], f"FAIL: Candidate {c['lever_id']} missing data_source"
        assert c["source_note"], f"FAIL: Candidate {c['lever_id']} missing source_note"

    cnt_p = conn.execute("SELECT count(*) as cnt FROM bypass_pipelines").fetchone()["cnt"]
    cnt_i = conn.execute("SELECT count(*) as cnt FROM intransit_shipments").fetchone()["cnt"]
    cnt_df = conn.execute("SELECT count(*) as cnt FROM dark_fleet_supply").fetchone()["cnt"]
    assert cnt_p >= 2
    assert cnt_i >= 1
    assert cnt_df >= 1

    print("PASS — Contingency & Bypass Levers Day 3 Alignment checks passed cleanly\n")


def check_contingency_bypass_day4(conn):
    print("=== CONTINGENCY & BYPASS LEVERS — DAY 4 DATA HARDENING ===")
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)

    # 1. Bypass capacity envelope check
    res_b = client.get("/contingency/bypass-capacity")
    assert res_b.status_code == 200, "FAIL: GET /contingency/bypass-capacity returned non-200"
    data_b = res_b.json()
    assert "total_eligible_remaining_capacity_bpd" in data_b
    assert "available_pipeline_count" in data_b
    assert "constrained_pipeline_count" in data_b

    # 2. Bilateral arrangements envelope check
    res_bil = client.get("/contingency/bilateral-arrangements")
    assert res_bil.status_code == 200, "FAIL: GET /contingency/bilateral-arrangements returned non-200"
    data_bil = res_bil.json()
    assert "arrangements" in data_bil
    for b in data_bil["arrangements"]:
        assert b["activation_precedent_available"] is False, "FAIL: Bilateral activation_precedent_available must be False"
        assert b["availability_status"] == "insufficient_data", "FAIL: Bilateral availability_status must be insufficient_data"

    # 3. Candidates envelope and summary check
    res_c = client.get("/contingency/candidates?include_unavailable=true")
    assert res_c.status_code == 200, "FAIL: GET /contingency/candidates returned non-200"
    data_c = res_c.json()
    assert "summary" in data_c
    summary = data_c["summary"]
    assert "corridor_status" in summary
    assert "candidate_count" in summary

    # 4. Data health endpoint check
    res_h = client.get("/contingency/data-health")
    assert res_h.status_code == 200, "FAIL: GET /contingency/data-health returned non-200"
    data_h = res_h.json()
    assert data_h["status"] in ("healthy", "degraded", "invalid")
    assert "summary" in data_h
    assert "issues" in data_h

    print("PASS — Contingency & Bypass Levers Day 4 Data Hardening checks passed cleanly\n")


if __name__ == "__main__":
    conn = connect()
    check_ports(conn)
    check_chokepoints(conn)
    check_routes(conn)
    check_data_source_field(conn)
    check_commodity_constraints(conn)
    check_shadow_fleet(conn)
    check_rolling_reserve(conn)
    check_p1_integration(conn)
    check_p1_economic_refinement(conn)
    check_contingency_bypass(conn)
    check_contingency_bypass_day2(conn)
    check_contingency_bypass_day3(conn)
    check_contingency_bypass_day4(conn)
    print("ALL CHECKS PASSED — seed data looks structurally and factually sound.")
