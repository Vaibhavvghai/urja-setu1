import pytest

def test_get_ports(client):
    response = client.get("/ports")
    assert response.status_code == 200
    ports = response.json()
    assert len(ports) >= 20
    
    # Assert specific WPI extracted ports exist with correct UN/LOCODEs and country
    kandla = next(p for p in ports if p["unlocode"] == "INIXY")
    assert kandla["name"] == "Kandla"
    assert kandla["country"] == "India"
    
    lagos = next(p for p in ports if p["unlocode"] == "NGLOS")
    assert lagos["name"] == "Lagos"
    assert lagos["country"] == "Nigeria"

def test_get_port_by_id(client):
    ports = client.get("/ports").json()
    p_id = ports[0]["id"]
    response = client.get(f"/ports/{p_id}")
    assert response.status_code == 200
    assert response.json()["id"] == p_id
    
    # Edge case: non-existent ID
    response = client.get("/ports/9999")
    assert response.status_code == 404

def test_get_chokepoints(client):
    response = client.get("/chokepoints")
    assert response.status_code == 200
    chokepoints = response.json()
    assert len(chokepoints) == 3
    
    hormuz = next(cp for cp in chokepoints if cp["name"] == "Strait of Hormuz")
    assert hormuz["status"] == "closed"
    assert hormuz["severity_score"] == 5

def test_patch_chokepoint_status(client):
    chokepoints = client.get("/chokepoints").json()
    hormuz = next(cp for cp in chokepoints if cp["name"] == "Strait of Hormuz")
    
    # Happy path: reopen Hormuz
    response = client.patch(f"/chokepoints/{hormuz['id']}/status", json={
        "status": "open",
        "severity_score": 1
    })
    assert response.status_code == 200
    assert response.json()["status"] == "open"
    assert response.json()["severity_score"] == 1
    
    # Edge case: invalid severity
    response = client.patch(f"/chokepoints/{hormuz['id']}/status", json={
        "severity_score": 10
    })
    assert response.status_code == 422

def test_get_reserves_isprl_baseline(client):
    response = client.get("/reserves")
    assert response.status_code == 200
    reserves = response.json()
    assert len(reserves) == 3
    
    # Verify exact ISPRL facilities and capacity sums
    facilities = {r["facility_name"]: r["capacity_mmt"] for r in reserves}
    assert "Visakhapatnam" in facilities
    assert "Mangalore" in facilities
    assert "Padur" in facilities
    
    assert facilities["Visakhapatnam"] == 1.33
    assert facilities["Mangalore"] == 1.50
    assert facilities["Padur"] == 2.50
    assert sum(facilities.values()) == 5.33
    
    for r in reserves:
        assert r["target_days"] == 90

def test_get_routes_and_distances(client):
    # Verify real-world computed routes
    routes = client.get("/routes").json()
    ports = client.get("/ports").json()
    port_names = {p["id"]: p["unlocode"] for p in ports}
    
    # Find Ras Tanura -> Jamnagar/Sikka crude route
    rt_to_sikka = next(
        r for r in routes 
        if port_names[r["origin_port_id"]] == "SARTA" 
        and port_names[r["destination_port_id"]] == "INSKK"
        and r["commodity"] == "crude"
        and r["is_alternate_of"] is None
    )
    
    # Real sea route distance between Ras Tanura and Sikka is ~2200-2600 km
    assert 2100.0 <= rt_to_sikka["distance_km"] <= 2600.0
    
    # Find alternate Yanbu bypass route for Ras Tanura -> Jamnagar/Sikka
    rt_to_sikka_bypass = next(
        r for r in routes
        if r["is_alternate_of"] == rt_to_sikka["id"]
        and port_names[r["origin_port_id"]] == "SAYBI"
    )
    # Distance from Yanbu to Sikka should be around 4,500 to 5,200 km
    assert 4500.0 <= rt_to_sikka_bypass["distance_km"] <= 5200.0


def test_russian_cape_detour_distance(client):
    routes = client.get("/routes").json()
    ports = client.get("/ports").json()
    port_names = {p["id"]: p["unlocode"] for p in ports}
    
    # Russian Primorsk -> Jamnagar/Sikka crude routes
    rus_suez = next(
        r for r in routes
        if port_names[r["origin_port_id"]] == "RUPRI"
        and port_names[r["destination_port_id"]] == "INSKK"
        and r["chokepoint_id"] is not None
    )
    
    rus_cape = next(
        r for r in routes
        if r["is_alternate_of"] == rus_suez["id"]
    )
    
    # Suez distance should be ~13,000 to 15,000 km
    assert 13000.0 <= rus_suez["distance_km"] <= 15000.0
    # Cape detour should be significantly longer (>21,000 km)
    assert rus_cape["distance_km"] >= 21000.0

def test_get_route_alternates_ranking(client):
    routes = client.get("/routes").json()
    ports = client.get("/ports").json()
    port_names = {p["id"]: p["unlocode"] for p in ports}
    
    # Ras Tanura -> Jamnagar/Sikka primary route ID
    rt_to_sikka = next(
        r for r in routes 
        if port_names[r["origin_port_id"]] == "SARTA" 
        and port_names[r["destination_port_id"]] == "INSKK"
        and r["commodity"] == "crude"
        and r["is_alternate_of"] is None
    )
    
    response = client.get(f"/routes/{rt_to_sikka['id']}/alternates")
    assert response.status_code == 200
    alternates = response.json()
    
    # Should contain blocked (0 km) alternate, Yanbu bypass alternate, and West Africa alternate
    assert len(alternates) >= 2
    
    # Verify cost sorting (cheapest first)
    costs = [alt["extra_cost_estimate"] for alt in alternates]
    assert costs == sorted(costs)

def test_get_shipments_filter(client):
    response = client.get("/shipments?status=in_transit")
    assert response.status_code == 200
    shipments = response.json()
    assert len(shipments) >= 1
    for s in shipments:
        assert s["status"] == "in_transit"

def test_post_shipments_invalid_route(client):
    response = client.post("/shipments", json={
        "route_id": 99999,
        "volume": 50000.0,
        "departure_date": "2026-07-12",
        "eta": "2026-07-20"
    })
    assert response.status_code == 400
    assert "Invalid route_id" in response.json()["detail"]

def test_get_vessels(client):
    response = client.get("/vessels")
    assert response.status_code == 200
    vessels = response.json()
    assert len(vessels) >= 8
    suspect = next(v for v in vessels if v["imo_id"] == "9256242")
    assert suspect["name"] == "Amber I"
    assert suspect["transponder_status"] == "dark"
    assert suspect["data_source"] == "simulated"

def test_get_vessel_by_id(client):
    vessels = client.get("/vessels").json()
    v_id = vessels[0]["id"]
    response = client.get(f"/vessels/{v_id}")
    assert response.status_code == 200
    assert response.json()["id"] == v_id
    
    response = client.get("/vessels/99999")
    assert response.status_code == 404

def test_get_ais_gaps(client):
    response = client.get("/ais_gaps")
    assert response.status_code == 200
    gaps = response.json()
    assert len(gaps) == 8
    for g in gaps:
        assert g["last_lat"] is not None
        assert g["gap_start"] is not None

def test_get_confidence_scores(client):
    response = client.get("/confidence_scores")
    assert response.status_code == 200
    scores = response.json()
    assert len(scores) > 0
    for s in scores:
        assert 0.0 <= s["score"] <= 100.0
        assert s["basis"] != ""

def test_post_confidence_score(client):
    vessels = client.get("/vessels").json()
    suspect = next(v for v in vessels if v["imo_id"] == "9256242")
    
    response = client.post("/confidence_scores", json={
        "vessel_id": suspect["id"],
        "score": 5.0,
        "basis": "Correlated with critical event classification: transponder evasion in high-risk zone.",
        "data_source": "simulated"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["vessel_id"] == suspect["id"]
    assert data["score"] == 5.0
    
    response = client.post("/confidence_scores", json={
        "vessel_id": 99999,
        "score": 50.0,
        "basis": "Invalid vessel test"
    })
    assert response.status_code == 400

def test_aliases_endpoints(client):
    # Test IMO ID retrieval
    v_imo = "9256242"
    response = client.get(f"/vessels/{v_imo}")
    assert response.status_code == 200
    assert response.json()["name"] == "Amber I"

    # Test GET /vessels/{imo_id}/ais-gaps
    response = client.get(f"/vessels/{v_imo}/ais-gaps")
    assert response.status_code == 200
    gaps = response.json()
    assert len(gaps) == 2
    assert gaps[0]["last_lat"] == 25.10

    # Test hyphenated /confidence-scores GET
    response = client.get("/confidence-scores")
    assert response.status_code == 200
    assert len(response.json()) > 0

    # Test hyphenated /confidence-scores POST
    response = client.post("/confidence-scores", json={
        "score": 88.0,
        "basis": "Alias endpoint test",
        "data_source": "simulated"
    })
    assert response.status_code == 201
    assert response.json()["score"] == 88.0

def test_new_phase1_completions(client):
    # Test GET /ports?country=India
    ports = client.get("/ports?country=India").json()
    assert len(ports) > 0
    assert all(p["country"] == "India" for p in ports)
    port = ports[0]
    for key in ["id", "name", "unlocode", "country", "lat", "lon"]:
        assert key in port
        
    # Test GET /routes with origin_port_id & destination_port_id
    routes = client.get("/routes").json()
    assert len(routes) > 0
    route = routes[0]
    assert "origin_port_name" in route
    assert "destination_port_name" in route
    assert route["origin_port_name"] != ""
    assert route["destination_port_name"] != ""
    
    o_id = route["origin_port_id"]
    d_id = route["destination_port_id"]
    filtered_routes = client.get(f"/routes?origin_port_id={o_id}&destination_port_id={d_id}").json()
    assert len(filtered_routes) > 0
    assert all(r["origin_port_id"] == o_id and r["destination_port_id"] == d_id for r in filtered_routes)

    # Test GET /shipments returns joined route details
    shipments = client.get("/shipments").json()
    assert len(shipments) > 0
    shipment = shipments[0]
    assert "route" in shipment
    assert shipment["route"] is not None
    assert "origin_port_name" in shipment["route"]

    # Test GET /routes/{id}/alternates details (diffs, substitutable, cost rates)
    rt_to_sikka = next(r for r in routes if r["origin_port_name"] == "Ras Tanura" and r["destination_port_name"] == "Jamnagar/Sikka")
    alternates = client.get(f"/routes/{rt_to_sikka['id']}/alternates").json()
    assert len(alternates) > 0
    alt = alternates[0]
    assert "distance_diff_km" in alt
    assert "transit_days_diff" in alt
    assert "substitutable" in alt
    assert alt["substitutable"] is True

    # Test LPG constraint non-substitutability
    lpg_route = next(r for r in routes if r["commodity"] == "lpg" and r["chokepoint_id"] is not None)
    lpg_alts = client.get(f"/routes/{lpg_route['id']}/alternates").json()
    assert len(lpg_alts) > 0
    for lpg_alt in lpg_alts:
        assert lpg_alt["substitutable"] is False
        assert "not substitutable" in lpg_alt["note"].lower()

def test_crisis_summary_calm(client):
    chokepoints = client.get("/chokepoints").json()
    for cp in chokepoints:
        client.patch(f"/chokepoints/{cp['id']}/status", json={"status": "open"})
        
    response = client.get("/crisis-summary")
    assert response.status_code == 200
    assert response.json() == []

def test_crisis_summary_crisis(client):
    chokepoints = client.get("/chokepoints").json()
    hormuz = next(c for c in chokepoints if "hormuz" in c["name"].lower())
    hormuz_id = hormuz["id"]
    original_status = hormuz["status"]
    
    try:
        patch_resp = client.patch(f"/chokepoints/{hormuz_id}/status", json={"status": "closed"})
        assert patch_resp.status_code == 200
        
        response = client.get("/crisis-summary")
        assert response.status_code == 200
        summary = response.json()
        assert len(summary) == 1
        
        item = summary[0]
        assert item["chokepoint_id"] == hormuz_id
        assert item["chokepoint_name"] == hormuz["name"]
        assert item["total_shipments_affected"] >= 2
        
        commodities = {c["commodity"]: c for c in item["commodities"]}
        assert "crude" in commodities
        assert "lpg" in commodities
        
        lpg_info = commodities["lpg"]
        assert lpg_info["routes_count"] >= 1
        assert lpg_info["substitutable_count"] == 0
        assert lpg_info["non_substitutable_count"] == lpg_info["routes_count"]
        
        crude_info = commodities["crude"]
        assert crude_info["routes_count"] >= 1
        assert crude_info["non_substitutable_count"] == 0
        assert crude_info["substitutable_count"] == crude_info["routes_count"]
        assert crude_info["avg_extra_cost"] > 0.0
        
    finally:
        client.patch(f"/chokepoints/{hormuz_id}/status", json={"status": original_status})

def test_commodity_reserves_days_of_cover(client):
    # Test Crude (Healthy)
    resp = client.get("/reserves/crude/days-of-cover")
    assert resp.status_code == 200
    data = resp.json()
    assert data["commodity"] == "crude"
    assert data["status"] == "healthy"
    assert abs(data["days_of_cover"] - 90) < 1.0

    # Test LNG (Critical)
    resp = client.get("/reserves/lng/days-of-cover")
    assert resp.status_code == 200
    data = resp.json()
    assert data["commodity"] == "lng"
    assert data["status"] == "critical"
    assert abs(data["days_of_cover"] - 6.0) < 1.0

    # Test LPG (Critical)
    resp = client.get("/reserves/lpg/days-of-cover")
    assert resp.status_code == 200
    data = resp.json()
    assert data["commodity"] == "lpg"
    assert data["status"] == "critical"
    assert abs(data["days_of_cover"] - 18.0) < 1.0

def test_commodity_reserves_drawdown_plan(client):
    # Valid drawdown (Crude oil, 5 day gap)
    resp = client.get("/reserves/crude/drawdown-plan?gap_days=5")
    assert resp.status_code == 200
    data = resp.json()
    assert data["breached"] is False
    assert data["suggested_drawdown_rate"] == data["required_drawdown_rate"]

    # Breached drawdown (LPG, 25 day gap)
    resp = client.get("/reserves/lpg/drawdown-plan?gap_days=25")
    assert resp.status_code == 200
    data = resp.json()
    assert data["breached"] is True
    assert data["suggested_drawdown_rate"] < data["required_drawdown_rate"]
    assert "breach" in data["warning"].lower()

def test_alternates_includes_drawdown_plan(client):
    routes = client.get("/routes").json()
    rt_to_sikka = next(r for r in routes if r["origin_port_name"] == "Ras Tanura" and r["destination_port_name"] == "Jamnagar/Sikka")
    
    response = client.get(f"/routes/{rt_to_sikka['id']}/alternates")
    assert response.status_code == 200
    alternates = response.json()
    
    # Rerouted alternates should have drawdown plan
    rerouted_alts = [a for a in alternates if a["transit_days_diff"] > 0]
    assert len(rerouted_alts) > 0
    for alt in rerouted_alts:
        assert "drawdown_plan" in alt
        plan = alt["drawdown_plan"]
        assert plan is not None
        assert "required_drawdown_rate" in plan
        assert "suggested_drawdown_rate" in plan
        assert "breached" in plan

def test_multi_chokepoint_traceability(client):
    # 1. Create a News Event
    summary_text = "Simulated regional escalations affecting Persian Gulf and Red Sea shipping lanes."
    event_resp = client.post("/news-events", json={
        "raw_summary": summary_text,
        "source_url": "https://example.com/news/123"
    })
    assert event_resp.status_code == 201
    event_id = event_resp.json()["id"]

    # Retrieve chokepoints to ensure IDs are correct
    chokepoints = client.get("/chokepoints").json()
    hormuz = next(c for c in chokepoints if "hormuz" in c["name"].lower())
    bab = next(c for c in chokepoints if "bab-el" in c["name"].lower())

    # Cache original statuses
    orig_hormuz_status = hormuz["status"]
    orig_bab_status = bab["status"]

    try:
        # 2. Post severity signal to Hormuz (closed) linking to the news event
        sig1 = client.post(f"/chokepoints/{hormuz['id']}/severity-signal", json={
            "severity_score": 5,
            "status": "closed",
            "news_event_id": event_id
        })
        assert sig1.status_code == 201

        # 3. Post severity signal to Bab-el-Mandeb (restricted) linking to the same news event
        sig2 = client.post(f"/chokepoints/{bab['id']}/severity-signal", json={
            "severity_score": 4,
            "status": "restricted",
            "news_event_id": event_id
        })
        assert sig2.status_code == 201

        # 4. Query crisis summary and check linked note
        crisis_resp = client.get("/crisis-summary")
        assert crisis_resp.status_code == 200
        summary = crisis_resp.json()
        
        active_ids = [item["chokepoint_id"] for item in summary]
        assert hormuz["id"] in active_ids
        assert bab["id"] in active_ids
        combined_id = -(100 + event_id)
        assert combined_id in active_ids
        
        hormuz_summary = next(item for item in summary if item["chokepoint_id"] == hormuz["id"])
        bab_summary = next(item for item in summary if item["chokepoint_id"] == bab["id"])
        combined_summary = next(item for item in summary if item["chokepoint_id"] == combined_id)
        
        expected_note = f"linked event: {summary_text}"
        assert hormuz_summary["note"] == expected_note
        assert bab_summary["note"] == expected_note
        assert "simultaneously" in combined_summary["note"]
        assert "Combined Impact:" in combined_summary["chokepoint_name"]
        
        # Verify that LPG constraint propagated to combined
        lpg_combined = next((c for c in combined_summary["commodities"] if c["commodity"] == "lpg"), None)
        if lpg_combined:
            assert lpg_combined["substitutable_count"] == 0
            assert lpg_combined["non_substitutable_count"] > 0

    finally:
        # Restore statuses
        client.patch(f"/chokepoints/{hormuz['id']}/status", json={"status": orig_hormuz_status})
        client.patch(f"/chokepoints/{bab['id']}/status", json={"status": orig_bab_status})






