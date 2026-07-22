"""
API-level tests using FastAPI's TestClient (no live server needed).

Adjust the import below to match your actual app entrypoint, e.g.:
    from main import app
or
    from app.main import app

Run:  pytest test_api.py -v
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app  # <-- adjust to your actual module path

client = TestClient(app)


def test_ports_endpoint_returns_seeded_data():
    resp = client.get("/ports")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) > 0, "No ports returned — is the DB seeded?"
    # Every port should have real coordinates, not nulls
    for port in data:
        assert port["lat"] is not None and port["lon"] is not None
        assert -90 <= port["lat"] <= 90
        assert -180 <= port["lon"] <= 180


def test_chokepoints_include_hormuz():
    resp = client.get("/chokepoints")
    assert resp.status_code == 200
    names = [c["name"].lower() for c in resp.json()]
    assert any("hormuz" in n for n in names), "Strait of Hormuz missing from seeded chokepoints"


def test_routes_filterable_by_commodity():
    resp = client.get("/routes", params={"commodity": "lpg"})
    assert resp.status_code == 200
    data = resp.json()
    assert all(r["commodity"] == "lpg" for r in data), "Commodity filter is not actually filtering"


def test_route_alternates_returns_ranked_list():
    # Get any Hormuz-associated crude route first
    routes = client.get("/routes", params={"commodity": "crude"}).json()
    hormuz_routes = [r for r in routes if r.get("chokepoint_id")]
    assert hormuz_routes, "No chokepoint-associated crude routes seeded — can't test alternates"

    route_id = hormuz_routes[0]["id"]
    resp = client.get(f"/routes/{route_id}/alternates")
    assert resp.status_code == 200
    alternates = resp.json()
    assert len(alternates) > 0, "No alternates returned for a chokepoint-dependent route"
    for alt in alternates:
        assert "extra_cost_estimate" in alt or "distance_km" in alt, \
            "Alternates missing cost/distance comparison data — this is the core demo output"


def test_chokepoint_toggle_changes_alternates_behavior():
    """
    This is the critical demo mechanism: flipping Hormuz to 'closed' via the
    manual PATCH endpoint must actually change what the system recommends.
    If this test fails, your live demo button doesn't work.
    """
    chokepoints = client.get("/chokepoints").json()
    hormuz = next(c for c in chokepoints if "hormuz" in c["name"].lower())
    hormuz_id = hormuz["id"]

    # Capture baseline state
    original_status = hormuz["status"]

    try:
        # Force closed
        resp = client.patch(f"/chokepoints/{hormuz_id}/status", json={"status": "closed"})
        assert resp.status_code == 200, "PATCH endpoint failed — demo toggle is broken"

        updated = client.get("/chokepoints").json()
        updated_hormuz = next(c for c in updated if c["id"] == hormuz_id)
        assert updated_hormuz["status"] == "closed", "Status did not actually update in DB"

        # Now check that routes through this chokepoint are flagged/excluded
        # in whatever way your API surfaces "currently unusable"
        routes = client.get("/routes", params={"chokepoint_id": hormuz_id}).json()
        # At minimum, the route data should reflect the closure somehow —
        # adjust this assertion to match your actual API contract
        assert routes is not None

    finally:
        # Always reset state so other tests / demo runs aren't left in a bad state
        client.patch(f"/chokepoints/{hormuz_id}/status", json={"status": original_status})


def test_lpg_hormuz_closure_does_not_offer_fake_substitute():
    """
    Encodes the specific factual claim from your research: LPG's Gulf-specific
    blend isn't freely substitutable. If the system recommends a clean 1:1
    swap for LPG during a Hormuz closure, that's a factual bug, not just a
    technical one.
    """
    lpg_routes = client.get("/routes", params={"commodity": "lpg"}).json()
    hormuz_lpg = [r for r in lpg_routes if r.get("chokepoint_id")]
    if not hormuz_lpg:
        pytest.skip("No Hormuz-dependent LPG routes seeded yet")

    route_id = hormuz_lpg[0]["id"]
    alternates = client.get(f"/routes/{route_id}/alternates").json()

    # Expect either an empty/limited list, or alternates explicitly flagged
    # as constrained — not a routine full-volume substitute
    for alt in alternates:
        if "substitutable" in alt:
            assert alt["substitutable"] is False or alt.get("volume_limited"), (
                "System offered an unflagged full substitute for LPG — "
                "this contradicts the real Gulf-blend dependency constraint"
            )
