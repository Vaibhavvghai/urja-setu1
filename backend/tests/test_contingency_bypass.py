import datetime
import pytest
from sqlalchemy.exc import IntegrityError
from app import models
from app.models import DataSource, RouteCommodity, ShipmentStatus
import seed_db


def test_bypass_pipeline_creation(db_session):
    p = models.BypassPipeline(
        pipeline_code="TEST-PIPE-1",
        name="Test Bypass Pipeline",
        max_capacity_bpd=1000000.0,
        current_utilization_bpd=500000.0,
        transit_days_to_india=10,
        data_source=DataSource.SIMULATED,
        source_note="Test note"
    )
    db_session.add(p)
    db_session.commit()
    assert p.id is not None
    assert p.pipeline_code == "TEST-PIPE-1"


def test_duplicate_pipeline_code_rejected(db_session):
    p1 = models.BypassPipeline(
        pipeline_code="DUP-PIPE",
        name="Pipeline 1",
        max_capacity_bpd=1000000.0,
        current_utilization_bpd=100000.0,
        transit_days_to_india=5,
        data_source=DataSource.SIMULATED,
        source_note="Note 1"
    )
    db_session.add(p1)
    db_session.commit()

    p2 = models.BypassPipeline(
        pipeline_code="DUP-PIPE",
        name="Pipeline 2",
        max_capacity_bpd=500000.0,
        current_utilization_bpd=10000.0,
        transit_days_to_india=3,
        data_source=DataSource.SIMULATED,
        source_note="Note 2"
    )
    db_session.add(p2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_utilization_cannot_exceed_max_capacity(db_session):
    p = models.BypassPipeline(
        pipeline_code="OVER-UTIL",
        name="Over Utilized Pipeline",
        max_capacity_bpd=500000.0,
        current_utilization_bpd=600000.0,
        transit_days_to_india=5,
        data_source=DataSource.SIMULATED,
        source_note="Note"
    )
    db_session.add(p)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_negative_utilization_rejected(db_session):
    p = models.BypassPipeline(
        pipeline_code="NEG-UTIL",
        name="Negative Utilized Pipeline",
        max_capacity_bpd=500000.0,
        current_utilization_bpd=-10.0,
        transit_days_to_india=5,
        data_source=DataSource.SIMULATED,
        source_note="Note"
    )
    db_session.add(p)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_non_positive_transit_days_rejected(db_session):
    p = models.BypassPipeline(
        pipeline_code="ZERO-DAYS",
        name="Zero Days Pipeline",
        max_capacity_bpd=500000.0,
        current_utilization_bpd=100000.0,
        transit_days_to_india=0,
        data_source=DataSource.SIMULATED,
        source_note="Note"
    )
    db_session.add(p)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_origin_dest_port_fks_valid(db_session):
    ports = db_session.query(models.Port).all()
    p1, p2 = ports[0], ports[1]

    pipe = models.BypassPipeline(
        pipeline_code="PORT-FK-PIPE",
        name="Port FK Pipeline",
        origin_port_id=p1.id,
        dest_port_id=p2.id,
        max_capacity_bpd=1000000.0,
        current_utilization_bpd=200000.0,
        transit_days_to_india=8,
        data_source=DataSource.SIMULATED,
        source_note="FK Note"
    )
    db_session.add(pipe)
    db_session.commit()
    assert pipe.origin_port.name == p1.name
    assert pipe.dest_port.name == p2.name


def test_intransit_row_references_real_shipment(db_session):
    shp = db_session.query(models.Shipment).first()
    it = db_session.query(models.InTransitShipment).filter(models.InTransitShipment.shipment_id == shp.id).first()
    assert it is not None
    assert it.shipment.id == shp.id
    assert it.volume == shp.volume


def test_duplicate_shipment_reference_rejected(db_session):
    shp = db_session.query(models.Shipment).first()
    dup_it = models.InTransitShipment(
        shipment_id=shp.id,
        origin_region="Test Region",
        commodity=RouteCommodity.CRUDE,
        volume=100000.0,
        eta=datetime.date(2026, 3, 1),
        hormuz_dependent=True,
        data_source=DataSource.SIMULATED,
        source_note="Duplicate note"
    )
    db_session.add(dup_it)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_synthetic_intransit_seed_rows_marked_simulated(db_session):
    intransits = db_session.query(models.InTransitShipment).all()
    assert len(intransits) > 0
    for it in intransits:
        assert it.data_source == DataSource.SIMULATED or it.data_source == "simulated"


def test_spr_reserve_days_cannot_be_negative(db_session):
    spr = models.SPRBuffer(
        date=datetime.date(2026, 2, 28),
        commodity=RouteCommodity.CRUDE,
        reserve_days_cover=-1.0,
        daily_consumption_rate=0.0592,
        data_source=DataSource.SIMULATED,
        source_note="Negative days"
    )
    db_session.add(spr)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_spr_daily_consumption_must_be_positive(db_session):
    spr = models.SPRBuffer(
        date=datetime.date(2026, 2, 28),
        commodity=RouteCommodity.CRUDE,
        reserve_days_cover=9.0,
        daily_consumption_rate=0.0,
        data_source=DataSource.SIMULATED,
        source_note="Zero consumption"
    )
    db_session.add(spr)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_spr_uniqueness_rule(db_session):
    d = datetime.date(2026, 2, 10)
    spr2 = models.SPRBuffer(
        date=d,
        commodity=RouteCommodity.CRUDE,
        reserve_days_cover=12.0,
        daily_consumption_rate=0.0592,
        data_source=DataSource.SIMULATED,
        source_note="Duplicate date+commodity"
    )
    db_session.add(spr2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_bilateral_max_volume_must_be_positive(db_session):
    b = models.BilateralArrangement(
        country="Oman",
        agreement_type="CRUDE_SWAP",
        max_volume=0.0,
        activation_lead_time_days=3,
        data_source=DataSource.SIMULATED,
        source_note="Zero volume"
    )
    db_session.add(b)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_bilateral_lead_time_cannot_be_negative(db_session):
    b = models.BilateralArrangement(
        country="Oman",
        agreement_type="CRUDE_SWAP",
        max_volume=500000.0,
        activation_lead_time_days=-1,
        data_source=DataSource.SIMULATED,
        source_note="Negative lead time"
    )
    db_session.add(b)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_country_agreement_uniqueness(db_session):
    b1 = models.BilateralArrangement(
        country="Kuwait",
        agreement_type="BILATERAL_SWAP",
        max_volume=2.0,
        activation_lead_time_days=5,
        data_source=DataSource.SIMULATED,
        source_note="First agreement"
    )
    db_session.add(b1)
    db_session.commit()

    b2 = models.BilateralArrangement(
        country="Kuwait",
        agreement_type="BILATERAL_SWAP",
        max_volume=3.0,
        activation_lead_time_days=2,
        data_source=DataSource.SIMULATED,
        source_note="Duplicate agreement"
    )
    db_session.add(b2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


from sqlalchemy import inspect


def test_alembic_migration_creates_all_four_tables(db_session):
    tables = inspect(db_session.get_bind()).get_table_names()
    assert "bypass_pipelines" in tables
    assert "intransit_shipments" in tables
    assert "spr_buffer" in tables
    assert "bilateral_arrangements" in tables


def test_seed_process_is_idempotent(db_session):
    cnt_pipes1 = db_session.query(models.BypassPipeline).count()
    cnt_it1 = db_session.query(models.InTransitShipment).count()
    cnt_spr1 = db_session.query(models.SPRBuffer).count()

    seed_db.seed()

    cnt_pipes2 = db_session.query(models.BypassPipeline).count()
    cnt_it2 = db_session.query(models.InTransitShipment).count()
    cnt_spr2 = db_session.query(models.SPRBuffer).count()

    assert cnt_pipes1 == cnt_pipes2
    assert cnt_it1 == cnt_it2
    assert cnt_spr1 == cnt_spr2


def test_running_seed_twice_creates_no_duplicates(db_session):
    seed_db.seed()
    seed_db.seed()
    assert db_session.query(models.BypassPipeline).count() == 2
    assert db_session.query(models.SPRBuffer).count() == 1


# Day 2 Endpoint Tests

def test_get_contingency_bypass_capacity_endpoint(client):
    res = client.get("/contingency/bypass-capacity")
    assert res.status_code == 200
    data = res.json()
    assert data["lever_type"] == "bypass_pipeline"
    assert data["count"] >= 2
    assert "pipelines" in data

    p1 = data["pipelines"][0]
    assert p1["max_capacity_bpd"] - p1["current_utilization_bpd"] == p1["remaining_capacity_bpd"]
    assert p1["utilization_pct"] == round((p1["current_utilization_bpd"] / p1["max_capacity_bpd"]) * 100.0, 2)
    assert p1["capacity_status"] in ("available", "fully_utilized", "invalid_data")
    assert isinstance(p1["linked_routes"], list)


def test_bypass_capacity_fully_utilized_and_filters(client, db_session):
    pipe = models.BypassPipeline(
        pipeline_code="FULL-PIPE",
        name="Fully Utilized Pipe",
        max_capacity_bpd=100000.0,
        current_utilization_bpd=100000.0,
        transit_days_to_india=4,
        data_source=DataSource.SIMULATED,
        source_note="Full"
    )
    db_session.add(pipe)
    db_session.commit()

    res = client.get("/contingency/bypass-capacity?capacity_status=fully_utilized")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 1
    found = [p for p in data["pipelines"] if p["pipeline_code"] == "FULL-PIPE"]
    assert len(found) == 1
    assert found[0]["remaining_capacity_bpd"] == 0.0
    assert found[0]["capacity_status"] == "fully_utilized"


def test_bypass_capacity_empty_db(client, db_session):
    db_session.query(models.BypassPipeline).delete()
    db_session.commit()
    res = client.get("/contingency/bypass-capacity")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] == 0
    assert data["total_max_capacity_bpd"] == 0.0
    assert data["pipelines"] == []


def test_get_contingency_intransit_endpoint(client):
    res = client.get("/contingency/intransit")
    assert res.status_code == 200
    data = res.json()
    assert data["lever_type"] == "intransit_shipment"
    assert data["count"] >= 1
    assert data["volume_unit"] == "MMT"
    assert "shipments" in data

    shp = data["shipments"][0]
    assert "shipment_id" in shp
    assert "origin_region" in shp
    assert "hormuz_dependent" in shp
    assert shp["data_source"] == "simulated"


def test_intransit_region_filtering_and_unknown_region(client):
    # Case-insensitive match for Middle East / Nigeria / Russia
    res1 = client.get("/contingency/intransit?region=saudi")
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["count"] >= 1

    res_unknown = client.get("/contingency/intransit?region=NonExistentRegion")
    assert res_unknown.status_code == 200
    data_unk = res_unknown.json()
    assert data_unk["count"] == 0
    assert data_unk["total_volume"] == 0.0
    assert data_unk["shipments"] == []


def test_intransit_total_volume_aggregation(client):
    res = client.get("/contingency/intransit")
    data = res.json()
    calc_tot = sum(s["volume"] for s in data["shipments"])
    assert round(calc_tot, 4) == round(data["total_volume"], 4)


def test_get_contingency_spr_buffer_latest(client):
    res = client.get("/contingency/spr-buffer")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["lever_type"] == "spr_buffer"
    assert data["reserve_days_cover"] == 9.0
    assert data["daily_consumption_rate"] == 0.0592
    assert data["implied_reserve_volume"] == round(9.0 * 0.0592, 4)


def test_spr_buffer_as_of_date_lookup(client):
    res = client.get("/contingency/spr-buffer?as_of_date=2026-03-01")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["as_of_date"] == "2026-02-10"


def test_spr_buffer_missing_record(client, db_session):
    db_session.query(models.SPRBuffer).delete()
    db_session.commit()

    res = client.get("/contingency/spr-buffer?as_of_date=2020-01-01")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "insufficient_data"
    assert data["reason"] == "No applicable SPR buffer record"


def test_spr_buffer_malformed_date_returns_422(client):
    res = client.get("/contingency/spr-buffer?as_of_date=invalid-date")
    assert res.status_code == 422


def test_get_contingency_bilateral_arrangements(client):
    res = client.get("/contingency/bilateral-arrangements")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, dict)
    assert "arrangements" in data
    assert isinstance(data["arrangements"], list)


def test_read_only_guarantees(client, db_session):
    c_pipe1 = db_session.query(models.BypassPipeline).count()
    c_it1 = db_session.query(models.InTransitShipment).count()
    c_spr1 = db_session.query(models.SPRBuffer).count()

    client.get("/contingency/bypass-capacity")
    client.get("/contingency/intransit")
    client.get("/contingency/spr-buffer")
    client.get("/contingency/bilateral-arrangements")

    c_pipe2 = db_session.query(models.BypassPipeline).count()
    c_it2 = db_session.query(models.InTransitShipment).count()
    c_spr2 = db_session.query(models.SPRBuffer).count()

    assert c_pipe1 == c_pipe2
    assert c_it1 == c_it2
    assert c_spr1 == c_spr2


# Day 3 Candidate Contract & Unified Read Service Tests

def test_get_contingency_candidates_endpoint_structure(client):
    res = client.get("/contingency/candidates")
    assert res.status_code == 200
    data = res.json()
    assert "count" in data
    assert "candidates" in data
    assert data["count"] == len(data["candidates"])

    for c in data["candidates"]:
        assert c["lever_type"] in ("bypass_pipeline", "intransit_shipment", "dark_fleet_supply", "bilateral_arrangement")
        assert c["available_volume"] >= 0.0
        assert c["volume_unit"] in ("bpd", "MMT")
        assert c["eligibility_status"] in ("available", "unavailable", "insufficient_data")
        assert c["confidence_status"] in ("available", "unavailable", "partial")

        if c["lever_type"] == "bypass_pipeline":
            assert c["volume_unit"] == "bpd"
            assert c["capacity_unit"] == "bpd"
            assert c["origin"]["port_id"] is not None


def test_bypass_pipeline_route_candidates_and_bpd_unit(client):
    res = client.get("/contingency/candidates?lever_type=bypass_pipeline")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 1

    for c in data["candidates"]:
        assert c["lever_type"] == "bypass_pipeline"
        assert c["volume_unit"] == "bpd"
        assert c["capacity_unit"] == "bpd"
        assert c["origin"]["port_id"] is not None


def test_zero_capacity_pipeline_unavailable(client, db_session):
    p_zero = models.BypassPipeline(
        pipeline_code="ZERO-CAP",
        name="Zero Capacity Pipeline",
        max_capacity_bpd=100000.0,
        current_utilization_bpd=100000.0,
        transit_days_to_india=3,
        data_source=DataSource.SIMULATED,
        source_note="Zero"
    )
    db_session.add(p_zero)
    db_session.commit()

    # Default request excludes unavailable
    res_default = client.get("/contingency/candidates?lever_type=bypass_pipeline")
    found_def = [c for c in res_default.json()["candidates"] if c["source_record_id"] == p_zero.id]
    assert len(found_def) == 0

    # Request with include_unavailable=true includes it
    res_inc = client.get("/contingency/candidates?lever_type=bypass_pipeline&include_unavailable=true")
    found_inc = [c for c in res_inc.json()["candidates"] if c["source_record_id"] == p_zero.id]
    assert len(found_inc) >= 1
    assert found_inc[0]["eligibility_status"] == "unavailable"
    assert "No remaining pipeline capacity" in found_inc[0]["blocking_reasons"]


def test_intransit_shipment_route_resolution_and_cancelled_shipment(client, db_session):
    # Add cancelled shipment
    r1 = db_session.query(models.Route).first()
    shp_c = models.Shipment(
        route_id=r1.id,
        volume=0.1,
        departure_date=datetime.date(2026, 2, 1),
        eta=datetime.date(2026, 3, 1),
        status=ShipmentStatus.CANCELLED,
        data_source=DataSource.SIMULATED
    )
    db_session.add(shp_c)
    db_session.commit()

    it_c = models.InTransitShipment(
        shipment_id=shp_c.id,
        origin_region="Persian Gulf",
        commodity=RouteCommodity.CRUDE,
        volume=0.1,
        eta=datetime.date(2026, 3, 1),
        hormuz_dependent=True,
        data_source=DataSource.SIMULATED,
        source_note="Cancelled"
    )
    db_session.add(it_c)
    db_session.commit()

    res_inc = client.get("/contingency/candidates?lever_type=intransit_shipment&include_unavailable=true")
    found_c = [c for c in res_inc.json()["candidates"] if c["source_record_id"] == it_c.id]
    assert len(found_c) == 1
    assert found_c[0]["eligibility_status"] == "unavailable"
    assert "Shipment is cancelled" in found_c[0]["warnings"]


def test_dark_fleet_supply_confidence_preservation(client):
    from app.models import ShipmentStatus
    res = client.get("/contingency/candidates?lever_type=dark_fleet_supply")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 1

    for c in data["candidates"]:
        assert c["lever_type"] == "dark_fleet_supply"
        assert c["volume_unit"] == "MMT"
        if c["supply_confidence"] is not None:
            assert c["confidence_source"] == "Dark Fleet Detection Engine"
            assert c["confidence_status"] in ("available", "partial")
        else:
            assert c["confidence_source"] is None
            assert c["confidence_status"] == "unavailable"


def test_contingency_candidates_deterministic_ordering(client):
    res = client.get("/contingency/candidates?include_unavailable=true")
    cands1 = res.json()["candidates"]

    res2 = client.get("/contingency/candidates?include_unavailable=true")
    cands2 = res2.json()["candidates"]

    assert [c["lever_id"] for c in cands1] == [c["lever_id"] for c in cands2]


def test_contingency_candidates_commodity_and_route_filtering(client):
    res_crude = client.get("/contingency/candidates?commodity=crude")
    assert res_crude.status_code == 200
    for c in res_crude.json()["candidates"]:
        assert c["commodity"] == "crude"

    res_r2 = client.get("/contingency/candidates?route_id=2")
    assert res_r2.status_code == 200
    for c in res_r2.json()["candidates"]:
        assert c["route_id"] == 2


def test_candidates_read_only_guarantee(client, db_session):
    c_pipe1 = db_session.query(models.BypassPipeline).count()
    c_it1 = db_session.query(models.InTransitShipment).count()
    c_df1 = db_session.query(models.DarkFleetSupply).count()

    client.get("/contingency/candidates?include_unavailable=true")

    c_pipe2 = db_session.query(models.BypassPipeline).count()
    c_it2 = db_session.query(models.InTransitShipment).count()
    c_df2 = db_session.query(models.DarkFleetSupply).count()

    assert c_pipe1 == c_pipe2
    assert c_it1 == c_it2
    assert c_df1 == c_df2


# ==============================================================================
# P1 DAY 4 DATA HARDENING TEST SUITE
# ==============================================================================

def test_day4_bypass_overutilized_invalid_data(db_session):
    pipe = models.BypassPipeline(
        id=9999,
        pipeline_code="OVER-UTIL-1",
        name="Overutilized Pipeline",
        max_capacity_bpd=100000.0,
        current_utilization_bpd=150000.0,
        transit_days_to_india=5,
        data_source=DataSource.SIMULATED,
        source_note="Overutilized"
    )

    from app.main import get_bypass_capacity

    class MockQuery:
        def options(self, *args):
            return self

        def filter(self, *args):
            return self

        def order_by(self, *args):
            return self

        def all(self):
            return [pipe]

    class MockDB:
        def query(self, model):
            return MockQuery()

    res = get_bypass_capacity(db=MockDB())
    assert res["invalid_pipeline_count"] == 1
    p_entry = res["pipelines"][0]
    assert p_entry["capacity_status"] == "invalid_data"
    assert p_entry["availability_status"] == "invalid_data"
    assert p_entry["remaining_capacity_bpd"] == 0.0
    assert p_entry["eligible_remaining_capacity_bpd"] == 0.0
    assert "Current utilization exceeds maximum pipeline capacity" in p_entry["blocking_reasons"]


def test_day4_bypass_fully_utilized_zero_eligible_capacity(client, db_session):
    pipe = models.BypassPipeline(
        pipeline_code="ZERO-CAP-1",
        name="Fully Utilized Zero Cap Pipe",
        max_capacity_bpd=200000.0,
        current_utilization_bpd=200000.0,
        transit_days_to_india=3,
        data_source=DataSource.SIMULATED,
        source_note="Full"
    )
    db_session.add(pipe)
    db_session.commit()

    res = client.get("/contingency/bypass-capacity")
    assert res.status_code == 200
    data = res.json()
    p_entry = [p for p in data["pipelines"] if p["pipeline_code"] == "ZERO-CAP-1"][0]
    assert p_entry["capacity_status"] == "fully_utilized"
    assert p_entry["availability_status"] == "unavailable"
    assert p_entry["remaining_capacity_bpd"] == 0.0
    assert p_entry["eligible_remaining_capacity_bpd"] == 0.0
    assert "No remaining pipeline capacity" in p_entry["blocking_reasons"]


def test_day4_bypass_pipeline_count_aggregation(client):
    res = client.get("/contingency/bypass-capacity")
    assert res.status_code == 200
    data = res.json()
    assert "available_pipeline_count" in data
    assert "constrained_pipeline_count" in data
    assert "unavailable_pipeline_count" in data
    assert "invalid_pipeline_count" in data

    tot_counts = data["available_pipeline_count"] + data["constrained_pipeline_count"] + data["unavailable_pipeline_count"] + data["invalid_pipeline_count"]
    assert tot_counts == data["count"]


def test_day4_bilateral_no_activation_precedent(client):
    res = client.get("/contingency/bilateral-arrangements")
    assert res.status_code == 200
    data = res.json()
    assert data["lever_type"] == "bilateral_arrangement"
    assert data["count"] >= 1

    for arr in data["arrangements"]:
        assert arr["activation_precedent_available"] is False
        assert arr["activation_status"] == "not_evaluated"
        assert arr["availability_status"] == "insufficient_data"
        assert "No verified activation precedent is stored" in arr["blocking_reasons"]
        assert any("legal or operational availability" in w for w in arr["warnings"])


def test_day4_bilateral_envelope_shape(client):
    res = client.get("/contingency/bilateral-arrangements")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, dict)
    assert "lever_type" in data
    assert "count" in data
    assert "arrangements" in data
    assert isinstance(data["arrangements"], list)


def test_day4_dark_fleet_only_corridor_status(client, db_session):
    res = client.get("/contingency/candidates?lever_type=dark_fleet_supply&include_unavailable=true")
    assert res.status_code == 200
    data = res.json()
    assert "summary" in data
    summary = data["summary"]
    assert summary["corridor_status"] == "last_resort_only"
    assert "Only last-resort dark-fleet supply is represented for this corridor" in summary["warnings"]


def test_day4_dark_fleet_last_resort_flag(client):
    res = client.get("/contingency/candidates?lever_type=dark_fleet_supply")
    assert res.status_code == 200
    data = res.json()
    for c in data["candidates"]:
        assert c["last_resort"] is True
        assert c["availability_status"] == "last_resort_only"
        assert "Supply originates from dark-fleet shadow inventory" in c["blocking_reasons"]


def test_day4_candidate_summary_structure(client):
    res = client.get("/contingency/candidates?include_unavailable=true")
    assert res.status_code == 200
    data = res.json()
    assert "summary" in data
    s = data["summary"]
    assert "candidate_count" in s
    assert "verified_candidate_count" in s
    assert "partial_confidence_candidate_count" in s
    assert "unverified_candidate_count" in s
    assert "available_candidate_count" in s
    assert "constrained_candidate_count" in s
    assert "unavailable_candidate_count" in s
    assert "last_resort_candidate_count" in s
    assert "corridor_status" in s


def test_day4_data_health_endpoint_healthy(client):
    res = client.get("/contingency/data-health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ("healthy", "degraded", "invalid")
    assert "checked_at" in data
    assert "summary" in data
    assert "issues" in data


def test_day4_data_health_endpoint_degraded_on_overutilization(client, db_session):
    r1 = db_session.query(models.Route).first()
    shp_c = models.Shipment(
        route_id=r1.id,
        volume=0.2,
        departure_date=datetime.date(2026, 2, 1),
        eta=datetime.date(2026, 3, 1),
        status=ShipmentStatus.CANCELLED,
        data_source=DataSource.SIMULATED
    )
    db_session.add(shp_c)
    db_session.commit()

    it_c = models.InTransitShipment(
        shipment_id=shp_c.id,
        origin_region="Persian Gulf",
        commodity=RouteCommodity.CRUDE,
        volume=0.2,
        eta=datetime.date(2026, 3, 1),
        hormuz_dependent=True,
        data_source=DataSource.SIMULATED,
        source_note="Cancelled test for health"
    )
    db_session.add(it_c)
    db_session.commit()

    res = client.get("/contingency/data-health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ("degraded", "invalid")
    assert any(i["code"] == "cancelled_shipment" for i in data["issues"])


def test_day4_cancelled_shipment_in_candidates(client, db_session):
    r1 = db_session.query(models.Route).first()
    shp_c = models.Shipment(
        route_id=r1.id,
        volume=0.2,
        departure_date=datetime.date(2026, 2, 1),
        eta=datetime.date(2026, 3, 1),
        status=ShipmentStatus.CANCELLED,
        data_source=DataSource.SIMULATED
    )
    db_session.add(shp_c)
    db_session.commit()

    it_c = models.InTransitShipment(
        shipment_id=shp_c.id,
        origin_region="Persian Gulf",
        commodity=RouteCommodity.CRUDE,
        volume=0.2,
        eta=datetime.date(2026, 3, 1),
        hormuz_dependent=True,
        data_source=DataSource.SIMULATED,
        source_note="Cancelled test"
    )
    db_session.add(it_c)
    db_session.commit()

    res = client.get("/contingency/candidates?lever_type=intransit_shipment&include_unavailable=true")
    found = [c for c in res.json()["candidates"] if c["source_record_id"] == it_c.id]
    assert len(found) == 1
    assert found[0]["availability_status"] == "unavailable"
    assert found[0]["eligibility_status"] == "unavailable"
    assert "Shipment is cancelled" in found[0]["blocking_reasons"]


def test_day4_delivered_shipment_handling(client, db_session):
    r1 = db_session.query(models.Route).first()
    shp_d = models.Shipment(
        route_id=r1.id,
        volume=0.3,
        departure_date=datetime.date(2026, 1, 1),
        eta=datetime.date(2026, 2, 1),
        status=ShipmentStatus.DELIVERED,
        data_source=DataSource.SIMULATED
    )
    db_session.add(shp_d)
    db_session.commit()

    it_d = models.InTransitShipment(
        shipment_id=shp_d.id,
        origin_region="Red Sea",
        commodity=RouteCommodity.CRUDE,
        volume=0.3,
        eta=datetime.date(2026, 2, 1),
        hormuz_dependent=False,
        data_source=DataSource.SIMULATED,
        source_note="Delivered test"
    )
    db_session.add(it_d)
    db_session.commit()

    res = client.get("/contingency/candidates?lever_type=intransit_shipment&include_unavailable=true")
    found = [c for c in res.json()["candidates"] if c["source_record_id"] == it_d.id]
    assert len(found) == 1
    assert found[0]["availability_status"] == "unavailable"
    assert "Shipment has already been delivered" in found[0]["blocking_reasons"]


def test_day4_unlinked_pipeline_handling(client, db_session):
    pipe_unlinked = models.BypassPipeline(
        pipeline_code="UNLINKED-PIPE",
        name="Unlinked Pipeline",
        max_capacity_bpd=100000.0,
        current_utilization_bpd=20000.0,
        transit_days_to_india=4,
        dest_port_id=None,
        data_source=DataSource.SIMULATED,
        source_note="Unlinked test"
    )
    db_session.add(pipe_unlinked)
    db_session.commit()

    res = client.get("/contingency/candidates?lever_type=bypass_pipeline&include_unavailable=true")
    found = [c for c in res.json()["candidates"] if c["source_record_id"] == pipe_unlinked.id]
    assert len(found) == 1
    assert found[0]["availability_status"] == "insufficient_data"
    assert "No onward maritime route found departing export port" in found[0]["warnings"]


def test_day4_unlinked_dark_fleet_handling(client, db_session):
    corridor_no_routes = models.Corridor(
        name="Isolated Corridor",
        corridor_type="single_chokepoint",
        data_source=DataSource.SIMULATED
    )
    db_session.add(corridor_no_routes)
    db_session.commit()

    df_isolated = models.DarkFleetSupply(
        corridor_id=corridor_no_routes.id,
        commodity="crude",
        estimated_volume=0.5,
        confidence_score_id=None,
        data_source="simulated"
    )
    db_session.add(df_isolated)
    db_session.commit()

    res = client.get("/contingency/candidates?lever_type=dark_fleet_supply&include_unavailable=true")
    found = [c for c in res.json()["candidates"] if c["source_record_id"] == df_isolated.id]
    assert len(found) == 1
    assert found[0]["route_id"] is None
    assert "No verified route for dark fleet corridor" in found[0]["warnings"]


def test_day4_stale_and_freshness_metadata(client):
    res = client.get("/contingency/candidates?include_unavailable=true")
    assert res.status_code == 200
    for c in res.json()["candidates"]:
        assert "data_freshness" in c
        assert c["data_freshness"] in ("current", "stale", "unknown")


def test_day4_confidence_score_penalty_preservation(client):
    res = client.get("/contingency/candidates?lever_type=dark_fleet_supply")
    assert res.status_code == 200
    for c in res.json()["candidates"]:
        if c["confidence_basis"]:
            assert isinstance(c["confidence_basis"], dict)


def test_day4_candidate_blocking_reasons_presence(client):
    res = client.get("/contingency/candidates?include_unavailable=true")
    assert res.status_code == 200
    for c in res.json()["candidates"]:
        assert "blocking_reasons" in c
        assert isinstance(c["blocking_reasons"], list)


def test_day4_candidate_data_completeness_levels(client):
    res = client.get("/contingency/candidates?include_unavailable=true")
    assert res.status_code == 200
    for c in res.json()["candidates"]:
        assert "data_completeness" in c
        assert c["data_completeness"] in ("complete", "partial", "insufficient")


def test_day4_contingency_candidates_read_only_guarantee(client, db_session):
    c1 = db_session.query(models.BypassPipeline).count()
    c2 = db_session.query(models.InTransitShipment).count()
    client.get("/contingency/candidates?include_unavailable=true")
    assert db_session.query(models.BypassPipeline).count() == c1
    assert db_session.query(models.InTransitShipment).count() == c2


def test_day4_data_health_read_only_guarantee(client, db_session):
    c1 = db_session.query(models.BypassPipeline).count()
    client.get("/contingency/data-health")
    assert db_session.query(models.BypassPipeline).count() == c1
