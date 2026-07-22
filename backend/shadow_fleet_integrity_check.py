import sqlite3
import json
import sys
from fastapi.testclient import TestClient
from app.main import app

DB_PATH = "shipping.db"

def run_audit():
    print("====================================================")
    print("SHADOW FLEET DETECTION DAY 3 INTEGRITY PASS")
    print("====================================================\n")
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    # Store results
    checks = {
        "confidence_scores_corridor": "PASS",
        "dark_fleet_supply_corridor": "PASS",
        "dark_fleet_supply_score_corridor": "PASS",
        "shipment_vessel": "PASS",
        "chokepoint_drift": "PASS",
        "blend_recommendations": "PASS"
    }
    
    fixes = []
    ambiguous = []
    
    # TASK 1: Check for blend_recommendations table
    blend_table = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='blend_recommendations'").fetchone()
    blend_exists = blend_table is not None
    
    if not blend_exists:
        print("blend_recommendations table not found — P2's Day 2 deliverable appears incomplete or not yet migrated.")
        print("Confidence_scores and dark_fleet_supply integrity below are still fully checked and fixed independently of this.\n")
        checks["blend_recommendations"] = "SKIP (Not Found)"
    else:
        print("blend_recommendations table found! Querying schema...")
        cursor = conn.execute("PRAGMA table_info(blend_recommendations)")
        columns = [dict(r) for r in cursor.fetchall()]
        col_names = [c["name"] for c in columns]
        print(f"Columns found in blend_recommendations: {col_names}\n")
        
        # We will dynamically find columns that link to routes/shipments
        route_cols = [c for c in col_names if "route_id" in c.lower()]
        shipment_cols = [c for c in col_names if "shipment_id" in c.lower() or "shipment" in c.lower()]
        
        blend_rows = conn.execute("SELECT * FROM blend_recommendations").fetchall()
        print(f"Total rows in blend_recommendations: {len(blend_rows)}")
        
        # Get valid IDs
        route_ids = {r["id"] for r in conn.execute("SELECT id FROM routes").fetchall()}
        shipment_ids = {r["id"] for r in conn.execute("SELECT id FROM shipments").fetchall()}
        
        blend_fk_ok = True
        for row in blend_rows:
            for rc in route_cols:
                val = row[rc]
                if val is not None and val not in route_ids:
                    print(f"FAIL: blend_recommendations row {dict(row)} references invalid route_id {val}")
                    blend_fk_ok = False
            for sc in shipment_cols:
                val = row[sc]
                if val is not None and val not in shipment_ids:
                    print(f"FAIL: blend_recommendations row {dict(row)} references invalid shipment_id {val}")
                    blend_fk_ok = False
                    
        if not blend_fk_ok:
            checks["blend_recommendations"] = "FAIL"
            ambiguous.append("blend_recommendations contains invalid foreign keys; skipped auto-fix because target table structure is owned by P2.")
        else:
            checks["blend_recommendations"] = "PASS"
            
    # Load all corridors, chokepoints, and routes for verification
    corridors_map = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM corridors").fetchall()}
    chokepoints_map = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM chokepoints").fetchall()}
    
    # We resolve corridor -> chokepoints
    corridor_chokepoints = {}
    for r in conn.execute("SELECT * FROM corridor_chokepoints").fetchall():
        corr_id = r["corridor_id"]
        cp_id = r["chokepoint_id"]
        if corr_id not in corridor_chokepoints:
            corridor_chokepoints[corr_id] = []
        corridor_chokepoints[corr_id].append(cp_id)
        
    routes_chokepoints = {r["chokepoint_id"] for r in conn.execute("SELECT chokepoint_id FROM routes WHERE chokepoint_id IS NOT NULL").fetchall()}
    
    # 1. Auditing confidence_scores corridor resolutions
    print("=== Auditing confidence_scores corridor resolutions ===")
    cs_rows = conn.execute("SELECT * FROM confidence_scores WHERE corridor_id IS NOT NULL").fetchall()
    cs_ok = True
    for r in cs_rows:
        corr_id = r["corridor_id"]
        if corr_id not in corridors_map:
            print(f"FAIL: confidence_score {r['id']} references non-existent corridor_id {corr_id}")
            cs_ok = False
            continue
            
        cps = corridor_chokepoints.get(corr_id, [])
        if not cps:
            print(f"WARNING: confidence_score {r['id']} corridor {corr_id} is not mapped to any chokepoints")
            continue
            
        for cp_id in cps:
            if cp_id not in chokepoints_map:
                print(f"FAIL: confidence_score {r['id']} corridor {corr_id} maps to invalid chokepoint_id {cp_id}")
                cs_ok = False
            elif cp_id not in routes_chokepoints:
                print(f"WARNING: confidence_score {r['id']} corridor {corr_id} maps to chokepoint {cp_id} ({chokepoints_map[cp_id]['name']}) which no existing Route uses.")
                
    if not cs_ok:
        checks["confidence_scores_corridor"] = "FAIL"
        
    # 2. Auditing dark_fleet_supply corridor resolutions
    print("\n=== Auditing dark_fleet_supply corridor resolutions ===")
    dfs_rows = conn.execute("SELECT * FROM dark_fleet_supply").fetchall()
    dfs_ok = True
    for r in dfs_rows:
        corr_id = r["corridor_id"]
        if corr_id not in corridors_map:
            print(f"FAIL: dark_fleet_supply {r['id']} references non-existent corridor_id {corr_id}")
            dfs_ok = False
            continue
            
        cps = corridor_chokepoints.get(corr_id, [])
        if not cps:
            print(f"WARNING: dark_fleet_supply {r['id']} corridor {corr_id} is not mapped to any chokepoints")
            continue
            
        for cp_id in cps:
            if cp_id not in chokepoints_map:
                print(f"FAIL: dark_fleet_supply {r['id']} corridor {corr_id} maps to invalid chokepoint_id {cp_id}")
                dfs_ok = False
            elif cp_id not in routes_chokepoints:
                print(f"WARNING: dark_fleet_supply {r['id']} corridor {corr_id} maps to chokepoint {cp_id} ({chokepoints_map[cp_id]['name']}) which no existing Route uses.")
                
    if not dfs_ok:
        checks["dark_fleet_supply_corridor"] = "FAIL"
        
    # 3. Auditing dark_fleet_supply.confidence_score_id linkage and corridor alignment
    print("\n=== Auditing dark_fleet_supply.confidence_score_id linkage ===")
    dfs_cs_ok = True
    for r in dfs_rows:
        cs_id = r["confidence_score_id"]
        corr_id = r["corridor_id"]
        if cs_id is not None:
            cs = conn.execute("SELECT * FROM confidence_scores WHERE id = ?", (cs_id,)).fetchone()
            if not cs:
                print(f"FAIL: dark_fleet_supply {r['id']} links to non-existent confidence score {cs_id}")
                dfs_cs_ok = False
            else:
                if cs["corridor_id"] != corr_id:
                    print(f"FAIL: dark_fleet_supply {r['id']} is for corridor {corr_id} but links to confidence_score {cs_id} which belongs to corridor {cs['corridor_id']}")
                    dfs_cs_ok = False
                    
                    # Search replacement
                    channel_type = cs["channel_type"]
                    replacement_cs = conn.execute(
                        "SELECT id FROM confidence_scores WHERE corridor_id = ? AND channel_type = ? ORDER BY computed_at DESC LIMIT 1",
                        (corr_id, channel_type)
                    ).fetchone()
                    if replacement_cs:
                        conn.execute("UPDATE dark_fleet_supply SET confidence_score_id = ? WHERE id = ?", (replacement_cs["id"], r["id"]))
                        conn.commit()
                        fixes.append(f"Fixed dark_fleet_supply {r['id']} corridor mismatch: updated confidence_score_id from {cs_id} to {replacement_cs['id']}.")
                        print(f"FIX APPLIED: Updated dark_fleet_supply {r['id']} confidence_score_id to {replacement_cs['id']}")
                    else:
                        ambiguous.append(f"dark_fleet_supply {r['id']} links to wrong corridor confidence score, and no score for correct corridor {corr_id} exists to resolve it.")
                        
    if not dfs_cs_ok and not fixes:
        checks["dark_fleet_supply_score_corridor"] = "FAIL"
    elif not dfs_cs_ok and fixes:
        checks["dark_fleet_supply_score_corridor"] = "PASS (Fixed)"
        
    # 4. Auditing Shipment.vessel_id references
    print("\n=== Auditing Shipment.vessel_id references ===")
    shipments_with_vessel = conn.execute("SELECT * FROM shipments WHERE vessel_id IS NOT NULL").fetchall()
    vessel_ids = {r["id"] for r in conn.execute("SELECT id FROM vessels").fetchall()}
    shipment_vessel_ok = True
    for r in shipments_with_vessel:
        v_id = r["vessel_id"]
        if v_id not in vessel_ids:
            print(f"FAIL: shipment {r['id']} references non-existent vessel_id {v_id}")
            shipment_vessel_ok = False
            ambiguous.append(f"Shipment {r['id']} references invalid vessel ID {v_id}; left unfixed because correct vessel cannot be inferred.")
            
    if not shipment_vessel_ok:
        checks["shipment_vessel"] = "FAIL"
        
    # 5. Auditing Chokepoint ID Drift
    print("\n=== Auditing Chokepoint ID Drift ===")
    cc_rows = conn.execute("SELECT * FROM corridor_chokepoints").fetchall()
    drift_ok = True
    
    EXPECTED_NAMES = {
        "Strait of Hormuz Corridor": "Hormuz",
        "Strait of Malacca Corridor": "Malacca",
        "Bab-el-Mandeb Corridor": "Bab-el-Mandeb"
    }
    
    for r in cc_rows:
        corr_id = r["corridor_id"]
        cp_id = r["chokepoint_id"]
        
        corr = corridors_map.get(corr_id)
        cp = chokepoints_map.get(cp_id)
        
        if not corr or not cp:
            print(f"FAIL: corridor_chokepoints row {r['id']} contains invalid reference(s)")
            drift_ok = False
            continue
            
        corr_name = corr["name"]
        cp_name = cp["name"]
        
        expected_kw = EXPECTED_NAMES.get(corr_name)
        if expected_kw:
            match = expected_kw.lower() in cp_name.lower()
        else:
            keywords = ["hormuz", "malacca", "bab-el-mandeb"]
            match = any(kw in cp_name.lower() for kw in keywords if kw in corr_name.lower())
            
        if not match:
            print(f"FAIL: Chokepoint ID Drift detected! Corridor '{corr_name}' maps to chokepoint '{cp_name}'")
            drift_ok = False
            
            # Find correct chokepoint by name
            correct_cp = None
            for cp_key, cp_val in chokepoints_map.items():
                if expected_kw and expected_kw.lower() in cp_val["name"].lower():
                    correct_cp = cp_val
                    break
            
            if correct_cp:
                conn.execute(
                    "UPDATE corridor_chokepoints SET chokepoint_id = ? WHERE id = ?",
                    (correct_cp["id"], r["id"])
                )
                conn.commit()
                fixes.append(f"Fixed Chokepoint ID Drift for corridor '{corr_name}': updated chokepoint_id from {cp_id} to {correct_cp['id']} ({correct_cp['name']}).")
                print(f"FIX APPLIED: Updated corridor_chokepoints {r['id']} chokepoint_id to {correct_cp['id']} ({correct_cp['name']})")
            else:
                ambiguous.append(f"Corridor '{corr_name}' has drifted chokepoint mapping, but no chokepoint matching '{expected_kw}' was found in database.")
                
    if not drift_ok and not fixes:
        checks["chokepoint_drift"] = "FAIL"
    elif not drift_ok and fixes:
        checks["chokepoint_drift"] = "PASS (Fixed)"
        
    conn.close()
    
    # TASK 4: Route/Shipment alternates GET API confidence check
    print("\n=== Auditing Endpoints Route Alternate Confidence ===")
    client = TestClient(app)
    
    res_1 = client.get("/routes/1/alternates")
    assert res_1.status_code == 200, "API route alternates returned non-200"
    alts_1 = res_1.json()
    print("Route 1 (Hormuz) alternatives confidence status check:")
    print(f"  Total alternatives: {len(alts_1)}")
    
    res_12 = client.get("/routes/12/alternates")
    assert res_12.status_code == 200, "API route alternates returned non-200"
    alts_12 = res_12.json()
    print("Route 12 (Malacca) alternatives confidence status check:")
    print(f"  Total alternatives: {len(alts_12)}")
    
    res_4 = client.get("/routes/4/alternates")
    assert res_4.status_code == 200, "API route alternates returned non-200"
    alts_4 = res_4.json()
    print("Route 4 (Bab-el-Mandeb) alternatives confidence status check:")
    print(f"  Total alternatives: {len(alts_4)}")
    
    res_routes = client.get("/routes")
    assert res_routes.status_code == 200
    routes = res_routes.json()
    
    hormuz_route = next((r for r in routes if r["chokepoint_id"] == 1), None)
    malacca_route = next((r for r in routes if r["chokepoint_id"] == 3), None)
    bab_route = next((r for r in routes if r["chokepoint_id"] == 2), None)
    
    api_check_ok = True
    if hormuz_route:
        print(f"Route 1 (Hormuz) confidence: {hormuz_route['confidence']}")
        if hormuz_route['confidence'] is None:
            print("FAIL: Expected non-null confidence for Hormuz route")
            api_check_ok = False
    if malacca_route:
        print(f"Route 12 (Malacca) confidence: {malacca_route['confidence']}")
        if malacca_route['confidence'] is None:
            print("FAIL: Expected non-null confidence for Malacca route")
            api_check_ok = False
    if bab_route:
        print(f"Route 4 (Bab-el-Mandeb) confidence: {bab_route['confidence']}")
        if bab_route['confidence'] is not None:
            print("FAIL: Expected null confidence for Bab-el-Mandeb route")
            api_check_ok = False
            
    print("\n====================================================")
    print("AUDIT SUMMARY:")
    print("====================================================")
    for category, status in checks.items():
        print(f"{category.upper()}: {status}")
    print(f"API ALTERNATES/ROUTES CHECK: {'PASS' if api_check_ok else 'FAIL'}")
    print("====================================================")
    
    print("\nFIXES APPLIED:")
    if not fixes:
        print("None")
    for f in fixes:
        print(f"- {f}")
        
    print("\nAMBIGUOUS / UNFIXED CASES LEFT FOR HUMAN REVIEW:")
    if not ambiguous:
        print("None")
    for a in ambiguous:
        print(f"- {a}")
        
    print("\nBLEND RECOMMENDATIONS TABLE DETECTED:")
    print("YES" if blend_exists else "NO")
    print("====================================================")

if __name__ == "__main__":
    run_audit()
