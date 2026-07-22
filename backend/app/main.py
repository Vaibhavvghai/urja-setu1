from fastapi import FastAPI, Depends, HTTPException, Query, Body
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, aliased, joinedload
import datetime
import json

from app.database import get_db
from app import models
from app.models import RouteCommodity, ShipmentStatus, ChokepointStatus
from app.schemas import (
    PortSchema,
    ChokepointSchema,
    ChokepointUpdate,
    RouteSchema,
    RouteAlternateSchema,
    ShipmentSchema,
    ShipmentCreate,
    StrategicReserveSchema,
    VesselSchema,
    AISGapSchema,
    ConfidenceScoreSchema,
    ConfidenceScoreCreate,
    CrisisSummarySchema,
    CommodityReserveSchema,
    DrawdownPlanSchema,
    NewsEventCreate,
    NewsEventSchema,
    SeveritySignalCreate,
    SeveritySignalSchema,
    FlaggedVesselSchema,
    SarObservationSchema,
    DarkFleetSupplySchema,
    RoutePairPolicyCreate,
    RoutePairPolicySchema,
    DispatchCycleSchema,
    RollingReserveLedgerSchema,
    PolicyReviewFlagSchema,
    PolicyReviewFlagCreate,
    PolicyReviewFlagUpdate,
    RollingReserveStatusSchema,
    CostBenefitResponseSchema,
    RollingReserveCommodityResponseSchema,
    ContractValidationResultSchema,
    FloatingReserveDaysOfCoverResponseSchema,
    P2ValidationResultSchema,
    AnnualizedCostSchema,
    PolicyEconomicsSchema,
    PhysicalReserveBenchmarkSchema,
    RollingReserveEconomicSummarySchema,
    LinkedRouteSchema,
    BypassPipelineResponseSchema,
    BypassCapacityEnvelopeSchema,
    InTransitContingencySchema,
    InTransitEnvelopeSchema,
    SPRBufferResponseSchema,
    BilateralArrangementResponseSchema,
    BilateralEnvelopeSchema,
    CandidateOriginSchema,
    CandidateDestinationSchema,
    MolecularCompatibilitySchema,
    ContingencySupplyCandidateSchema,
    ContingencySummarySchema,
    ContingencySupplyCandidatesEnvelopeSchema,
    DataHealthIssueSchema,
    DataHealthResponseSchema,
)

app = FastAPI(
    title="Indian Shipping Route Synchronization & Crisis Rerouting API",
    description="Backend and data layer to synchronize shipping routes and calculate alternates in crisis scenarios.",
    version="1.0.0",
)

# Ports API
@app.get("/ports", response_model=list[PortSchema])
def get_ports(
    country: str | None = Query(None, description="Filter ports by country name"),
    is_chokepoint_adjacent: bool | None = Query(None, description="Filter ports adjacent to chokepoints"),
    db: Session = Depends(get_db)
):
    query = db.query(models.Port)
    if country:
        query = query.filter(models.Port.country == country)
    if is_chokepoint_adjacent is not None:
        query = query.filter(models.Port.is_chokepoint_adjacent == is_chokepoint_adjacent)
    return query.all()

@app.get("/ports/{id}", response_model=PortSchema)
def get_port(id: int, db: Session = Depends(get_db)):
    port = db.query(models.Port).filter(models.Port.id == id).first()
    if not port:
        raise HTTPException(status_code=404, detail="Port not found")
    return port

# Chokepoints API
@app.get("/chokepoints", response_model=list[ChokepointSchema])
def get_chokepoints(db: Session = Depends(get_db)):
    return db.query(models.Chokepoint).all()

@app.patch("/chokepoints/{id}", response_model=ChokepointSchema)
@app.patch("/chokepoints/{id}/status", response_model=ChokepointSchema)
def update_chokepoint_status(
    id: int,
    update: ChokepointUpdate,
    db: Session = Depends(get_db)
):
    chokepoint = db.query(models.Chokepoint).filter(models.Chokepoint.id == id).first()
    if not chokepoint:
        raise HTTPException(status_code=404, detail="Chokepoint not found")
    
    if update.status is not None:
        chokepoint.status = update.status
    if update.severity_score is not None:
        chokepoint.severity_score = update.severity_score
        
    db.commit()
    db.refresh(chokepoint)
    return chokepoint

# Routes API

def resolve_route_confidence(route, db: Session):
    if route.chokepoint_id is None:
        return None
        
    # Resolve chokepoint_id -> corridor via corridor_chokepoints
    corridor_links = db.query(models.CorridorChokepoint).filter(
        models.CorridorChokepoint.chokepoint_id == route.chokepoint_id
    ).all()
    corridor_ids = [cc.corridor_id for cc in corridor_links]
    if not corridor_ids:
        return None
        
    # Get most recent verified score
    verified_score = db.query(models.ConfidenceScore).filter(
        models.ConfidenceScore.corridor_id.in_(corridor_ids),
        models.ConfidenceScore.channel_type == "verified"
    ).order_by(models.ConfidenceScore.computed_at.desc()).first()
    
    # Get most recent dark fleet score
    dark_fleet_score = db.query(models.ConfidenceScore).filter(
        models.ConfidenceScore.corridor_id.in_(corridor_ids),
        models.ConfidenceScore.channel_type == "dark_fleet"
    ).order_by(models.ConfidenceScore.computed_at.desc()).first()
    
    if not verified_score and not dark_fleet_score:
        return None
        
    basis_dict = None
    if verified_score and verified_score.basis:
        try:
            basis_dict = json.loads(verified_score.basis) if isinstance(verified_score.basis, str) else verified_score.basis
        except Exception:
            pass
            
    return {
        "score": int(verified_score.score) if verified_score else None,
        "basis": basis_dict,
        "computed_at": verified_score.computed_at if verified_score else None,
        "dark_fleet_alternative_confidence": int(dark_fleet_score.score) if dark_fleet_score else None
    }

@app.get("/routes", response_model=list[RouteSchema])
def get_routes(
    commodity: RouteCommodity | None = Query(None, description="Filter by commodity type"),
    chokepoint_id: int | None = Query(None, description="Filter by chokepoint ID"),
    origin_port_id: int | None = Query(None, description="Filter by origin port ID"),
    destination_port_id: int | None = Query(None, description="Filter by destination port ID"),
    origin: str | None = Query(None, description="Filter by origin port UN/LOCODE"),
    destination: str | None = Query(None, description="Filter by destination port UN/LOCODE"),
    db: Session = Depends(get_db)
):
    origin_port = aliased(models.Port)
    destination_port = aliased(models.Port)
    
    query = db.query(models.Route)
    
    if commodity:
        query = query.filter(models.Route.commodity == commodity)
    if chokepoint_id is not None:
        query = query.filter(models.Route.chokepoint_id == chokepoint_id)
    if origin_port_id is not None:
        query = query.filter(models.Route.origin_port_id == origin_port_id)
    if destination_port_id is not None:
        query = query.filter(models.Route.destination_port_id == destination_port_id)
    if origin:
        query = query.join(origin_port, models.Route.origin_port_id == origin_port.id).filter(origin_port.unlocode == origin)
    if destination:
        query = query.join(destination_port, models.Route.destination_port_id == destination_port.id).filter(destination_port.unlocode == destination)
        
    routes = query.all()
    for r in routes:
        r.confidence = resolve_route_confidence(r, db)
    return routes

@app.get("/routes/{id}/alternates", response_model=list[RouteAlternateSchema])
def get_route_alternates(id: int, db: Session = Depends(get_db)):
    route = db.query(models.Route).filter(models.Route.id == id).first()
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
        
    # Trace back to the primary route if the requested route is itself an alternate
    primary_route_id = route.is_alternate_of if route.is_alternate_of is not None else route.id
    
    # Find alternates (either pointing to primary, or the primary itself, excluding the requested route)
    alternates = db.query(models.Route).filter(
        (models.Route.is_alternate_of == primary_route_id) | (models.Route.id == primary_route_id)
    ).filter(models.Route.id != route.id).all()
    
    # Daily charter cost rates per commodity
    DAILY_CHARTER_COST_USD = {
        RouteCommodity.CRUDE: 50000.0,
        RouteCommodity.LNG: 120000.0,
        RouteCommodity.LPG: 80000.0
    }
    daily_charter = DAILY_CHARTER_COST_USD.get(route.commodity, 50000.0)
    
    # Check LPG constraint
    is_lpg_restricted = False
    constraint_note = None
    if route.commodity == RouteCommodity.LPG and route.chokepoint_id is not None:
        constraint = db.query(models.CommodityConstraint).filter(
            models.CommodityConstraint.commodity == RouteCommodity.LPG,
            models.CommodityConstraint.chokepoint_id == route.chokepoint_id
        ).first()
        if constraint and not constraint.substitutable:
            is_lpg_restricted = True
            constraint_note = "LPG's Gulf-specific blend is not substitutable due to constraint at chokepoint."
            
    # Query reserve for the route's commodity
    reserve = db.query(models.CommodityReserve).filter(
        models.CommodityReserve.commodity == route.commodity
    ).first()
            
    result = []
    for alt in alternates:
        distance_diff_km = alt.distance_km - route.distance_km
        transit_days_diff = alt.transit_days - route.transit_days
        extra_cost = transit_days_diff * daily_charter
        
        drawdown_plan = None
        if reserve and transit_days_diff > 0:
            safety_floor = 0.1 * reserve.total_capacity
            total_required = reserve.daily_consumption_rate * transit_days_diff
            remaining = reserve.current_reserve_volume - total_required
            breached = remaining < safety_floor
            max_drawdown = max(0.0, reserve.current_reserve_volume - safety_floor)
            suggested_rate = max_drawdown / transit_days_diff if breached else reserve.daily_consumption_rate
            
            warning = None
            if breached:
                warning = f"Required drawdown would breach the 10% safety floor. Capped suggested rate at {suggested_rate:.4f} MMT/day."
                
            drawdown_plan = {
                "required_drawdown_rate": reserve.daily_consumption_rate,
                "suggested_drawdown_rate": suggested_rate,
                "safety_floor_volume": safety_floor,
                "remaining_volume": remaining,
                "breached": breached,
                "warning": warning
            }
        
        alt_dict = {
            "id": alt.id,
            "origin_port_id": alt.origin_port_id,
            "origin_port_name": alt.origin_port_name,
            "destination_port_id": alt.destination_port_id,
            "destination_port_name": alt.destination_port_name,
            "chokepoint_id": alt.chokepoint_id,
            "distance_km": alt.distance_km,
            "transit_days": alt.transit_days,
            "commodity": alt.commodity,
            "is_alternate_of": alt.is_alternate_of,
            "data_source": alt.data_source,
            "extra_cost_estimate": extra_cost,
            "distance_diff_km": distance_diff_km,
            "transit_days_diff": transit_days_diff,
            "substitutable": not is_lpg_restricted,
            "note": constraint_note,
            "drawdown_plan": drawdown_plan,
            "confidence": resolve_route_confidence(alt, db)
        }
        result.append(alt_dict)
        
    # Sort from lowest extra cost to highest
    result.sort(key=lambda x: x["extra_cost_estimate"])
    return result

# Shipments API
@app.get("/shipments", response_model=list[ShipmentSchema])
def get_shipments(
    commodity: RouteCommodity | None = Query(None, description="Filter shipments by route commodity"),
    status: ShipmentStatus | None = Query(None, description="Filter shipments by shipment status"),
    db: Session = Depends(get_db)
):
    query = db.query(models.Shipment).options(joinedload(models.Shipment.route))
    
    if commodity or status:
        query = query.join(models.Route, models.Shipment.route_id == models.Route.id)
        if commodity:
            query = query.filter(models.Route.commodity == commodity)
        if status:
            query = query.filter(models.Shipment.status == status)
            
    return query.all()

@app.post("/shipments", response_model=ShipmentSchema, status_code=201)
def create_shipment(shipment_in: ShipmentCreate, db: Session = Depends(get_db)):
    route = db.query(models.Route).filter(models.Route.id == shipment_in.route_id).first()
    if not route:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid route_id: Route with ID {shipment_in.route_id} does not exist"
        )
        
    db_shipment = models.Shipment(
        route_id=shipment_in.route_id,
        volume=shipment_in.volume,
        departure_date=shipment_in.departure_date,
        eta=shipment_in.eta,
        status=shipment_in.status,
        data_source=shipment_in.data_source
    )
    db.add(db_shipment)
    db.commit()
    db.refresh(db_shipment)
    return db_shipment

# Strategic Reserves API
@app.get("/reserves", response_model=list[StrategicReserveSchema])
def get_reserves(db: Session = Depends(get_db)):
    return db.query(models.StrategicReserve).all()

# Vessels API
@app.get("/vessels", response_model=list[VesselSchema])
def get_vessels(db: Session = Depends(get_db)):
    return db.query(models.Vessel).all()

def check_condition_c(vessel, db: Session):
    sar_obs = db.query(models.SarObservation).filter(models.SarObservation.vessel_id == vessel.id).all()
    if not sar_obs:
        return False
    gaps_count = db.query(models.AISGap).filter(models.AISGap.vessel_id == vessel.id).count()
    if gaps_count == 0 and vessel.transponder_status == "active":
        return False
    for sar in sar_obs:
        subsequent_ais = db.query(models.AISGap).filter(
            models.AISGap.vessel_id == vessel.id,
            (models.AISGap.gap_end > sar.pass_timestamp) | (models.AISGap.gap_start > sar.pass_timestamp)
        ).first()
        if not subsequent_ais:
            return True
    return False

@app.get("/vessels/flagged", response_model=list[FlaggedVesselSchema])
def get_flagged_vessels(db: Session = Depends(get_db)):
    vessels = db.query(models.Vessel).all()
    flagged = []
    for v in vessels:
        reasons = []
        if v.transponder_status in ("dark", "intermittent"):
            reasons.append("a")
            
        unresolved_transit = db.query(models.CorridorRiskTransit).filter(
            models.CorridorRiskTransit.vessel_id == v.id,
            models.CorridorRiskTransit.zone_status.in_(["in_transit", "lost_no_reappearance"])
        ).first()
        if unresolved_transit:
            reasons.append("b")
            
        if check_condition_c(v, db):
            reasons.append("c")
            
        if reasons:
            flagged.append({
                "id": v.id,
                "imo_id": v.imo_id,
                "flag": v.flag,
                "transponder_status": v.transponder_status,
                "last_known_lat": v.last_known_lat,
                "last_known_lon": v.last_known_lon,
                "flag_reasons": reasons
            })
    return flagged

@app.get("/vessels/{id_or_imo}", response_model=VesselSchema)
def get_vessel(id_or_imo: str, db: Session = Depends(get_db)):
    # Support both internal Integer ID and 7-digit String IMO ID
    if id_or_imo.isdigit() and len(id_or_imo) != 7:
        vessel = db.query(models.Vessel).filter(models.Vessel.id == int(id_or_imo)).first()
    else:
        vessel = db.query(models.Vessel).filter(models.Vessel.imo_id == id_or_imo).first()
        
    if not vessel:
        raise HTTPException(status_code=404, detail="Vessel not found")
    return vessel

# AIS Gaps API
@app.get("/ais-gaps", response_model=list[AISGapSchema], include_in_schema=False)
@app.get("/ais_gaps", response_model=list[AISGapSchema])
def get_ais_gaps(
    vessel_id: int | None = Query(None, description="Filter gaps by vessel ID"),
    db: Session = Depends(get_db)
):
    query = db.query(models.AISGap)
    if vessel_id is not None:
        query = query.filter(models.AISGap.vessel_id == vessel_id)
    return query.all()

@app.get("/vessels/{imo_id}/ais_gaps", response_model=list[AISGapSchema], include_in_schema=False)
@app.get("/vessels/{imo_id}/ais-gaps", response_model=list[AISGapSchema])
def get_vessel_ais_gaps(imo_id: str, db: Session = Depends(get_db)):
    vessel = db.query(models.Vessel).filter(models.Vessel.imo_id == imo_id).first()
    if not vessel:
        raise HTTPException(status_code=404, detail="Vessel not found")
    return db.query(models.AISGap).filter(models.AISGap.vessel_id == vessel.id).all()

# Confidence Scores API (Underscore version)
@app.get("/confidence_scores", response_model=list[ConfidenceScoreSchema])
def get_confidence_scores(corridor_id: int | None = Query(None), db: Session = Depends(get_db)):
    if corridor_id is not None:
        corridor = db.query(models.Corridor).filter(models.Corridor.id == corridor_id).first()
        if not corridor:
            raise HTTPException(status_code=404, detail="Corridor not found")
            
        verified_score = db.query(models.ConfidenceScore).filter(
            models.ConfidenceScore.corridor_id == corridor_id,
            models.ConfidenceScore.channel_type == "verified"
        ).order_by(models.ConfidenceScore.computed_at.desc()).first()
        
        dark_fleet_score = db.query(models.ConfidenceScore).filter(
            models.ConfidenceScore.corridor_id == corridor_id,
            models.ConfidenceScore.channel_type == "dark_fleet"
        ).order_by(models.ConfidenceScore.computed_at.desc()).first()
        
        scores = []
        if verified_score:
            scores.append(verified_score)
        if dark_fleet_score:
            scores.append(dark_fleet_score)
    else:
        scores = db.query(models.ConfidenceScore).all()
        
    result = []
    for s in scores:
        basis_val = s.basis
        if basis_val:
            try:
                basis_val = json.loads(s.basis) if isinstance(s.basis, str) else s.basis
            except Exception:
                pass
        result.append({
            "id": s.id,
            "shipment_id": s.shipment_id,
            "route_id": s.route_id,
            "vessel_id": s.vessel_id,
            "corridor_id": s.corridor_id,
            "score": s.score,
            "basis": basis_val,
            "channel_type": s.channel_type,
            "computed_at": s.computed_at,
            "data_source": s.data_source
        })
    return result

@app.post("/confidence_scores", response_model=ConfidenceScoreSchema, status_code=201)
def create_confidence_score(
    score_in: ConfidenceScoreCreate,
    db: Session = Depends(get_db)
):
    if score_in.shipment_id is not None:
        if not db.query(models.Shipment).filter(models.Shipment.id == score_in.shipment_id).first():
            raise HTTPException(status_code=400, detail="Invalid shipment_id: Shipment does not exist")
    if score_in.route_id is not None:
        if not db.query(models.Route).filter(models.Route.id == score_in.route_id).first():
            raise HTTPException(status_code=400, detail="Invalid route_id: Route does not exist")
    if score_in.vessel_id is not None:
        if not db.query(models.Vessel).filter(models.Vessel.id == score_in.vessel_id).first():
            raise HTTPException(status_code=400, detail="Invalid vessel_id: Vessel does not exist")
            
    db_score = models.ConfidenceScore(
        shipment_id=score_in.shipment_id,
        route_id=score_in.route_id,
        vessel_id=score_in.vessel_id,
        score=score_in.score,
        basis=score_in.basis,
        data_source=score_in.data_source
    )
    db.add(db_score)
    db.commit()
    db.refresh(db_score)
    
    basis_val = db_score.basis
    if basis_val:
        try:
            basis_val = json.loads(db_score.basis) if isinstance(db_score.basis, str) else db_score.basis
        except Exception:
            pass
            
    return {
        "id": db_score.id,
        "shipment_id": db_score.shipment_id,
        "route_id": db_score.route_id,
        "vessel_id": db_score.vessel_id,
        "corridor_id": db_score.corridor_id,
        "score": db_score.score,
        "basis": basis_val,
        "channel_type": db_score.channel_type,
        "computed_at": db_score.computed_at,
        "data_source": db_score.data_source
    }

# Confidence Scores API (Hyphenated alias)
@app.get("/confidence-scores", response_model=list[ConfidenceScoreSchema])
def get_confidence_scores_hyphen(corridor_id: int | None = Query(None), db: Session = Depends(get_db)):
    return get_confidence_scores(corridor_id, db)

@app.post("/confidence-scores", response_model=ConfidenceScoreSchema, status_code=201)
def create_confidence_score_hyphen(
    score_in: ConfidenceScoreCreate,
    db: Session = Depends(get_db)
):
    return create_confidence_score(score_in, db)

# Crisis Summary API
@app.get("/crisis-summary", response_model=list[CrisisSummarySchema])
def get_crisis_summary(db: Session = Depends(get_db)):
    # Find all chokepoints in restricted or closed status
    troubled_chokepoints = db.query(models.Chokepoint).filter(
        models.Chokepoint.status.in_([ChokepointStatus.RESTRICTED, ChokepointStatus.CLOSED])
    ).all()
    
    if not troubled_chokepoints:
        return []
        
    DAILY_CHARTER_COST_USD = {
        RouteCommodity.CRUDE: 50000.0,
        RouteCommodity.LNG: 120000.0,
        RouteCommodity.LPG: 80000.0
    }
    
    temp_list = []
    news_event_counts = {}
    news_event_groups = {}
    
    for cp in troubled_chokepoints:
        # Get latest severity signal to find news_event_id
        latest_sig = db.query(models.SeveritySignal).filter(
            models.SeveritySignal.chokepoint_id == cp.id
        ).order_by(models.SeveritySignal.detected_at.desc()).first()
        
        news_event_id = latest_sig.news_event_id if latest_sig else None
        if news_event_id is not None:
            news_event_counts[news_event_id] = news_event_counts.get(news_event_id, 0) + 1
            if news_event_id not in news_event_groups:
                news_event_groups[news_event_id] = []
            news_event_groups[news_event_id].append(cp)
        
        # Calculate individual chokepoint shipments
        total_shipments = db.query(models.Shipment).join(
            models.Route, models.Shipment.route_id == models.Route.id
        ).filter(
            models.Route.chokepoint_id == cp.id,
            models.Shipment.status != ShipmentStatus.DELIVERED
        ).count()
        
        commodities_affected = []
        for comm in [RouteCommodity.CRUDE, RouteCommodity.LNG, RouteCommodity.LPG]:
            routes = db.query(models.Route).filter(
                models.Route.chokepoint_id == cp.id,
                models.Route.commodity == comm
            ).all()
            
            if not routes:
                continue
                
            routes_count = len(routes)
            
            # Check substitutability constraint
            constraint = db.query(models.CommodityConstraint).filter(
                models.CommodityConstraint.commodity == comm,
                models.CommodityConstraint.chokepoint_id == cp.id
            ).first()
            
            substitutable = True
            if constraint and not constraint.substitutable:
                substitutable = False
                
            substitutable_count = routes_count if substitutable else 0
            non_substitutable_count = 0 if substitutable else routes_count
            
            costs = []
            daily_charter = DAILY_CHARTER_COST_USD.get(comm, 50000.0)
            for r in routes:
                primary_route_id = r.is_alternate_of if r.is_alternate_of is not None else r.id
                alternates = db.query(models.Route).filter(
                    (models.Route.is_alternate_of == primary_route_id) | (models.Route.id == primary_route_id)
                ).filter(models.Route.id != r.id).all()
                
                for alt in alternates:
                    transit_days_diff = alt.transit_days - r.transit_days
                    extra_cost = transit_days_diff * daily_charter
                    costs.append(extra_cost)
            
            avg_cost = sum(costs) / len(costs) if costs else 0.0
            
            commodities_affected.append({
                "commodity": comm,
                "routes_count": routes_count,
                "substitutable_count": substitutable_count,
                "non_substitutable_count": non_substitutable_count,
                "avg_extra_cost": avg_cost
            })
            
        temp_list.append({
            "chokepoint_id": cp.id,
            "chokepoint_name": cp.name,
            "total_shipments_affected": total_shipments,
            "commodities": commodities_affected,
            "news_event_id": news_event_id
        })
        
    final_list = []
    for item in temp_list:
        note = None
        ev_id = item.pop("news_event_id")
        if ev_id is not None and news_event_counts.get(ev_id, 0) > 1:
            ev = db.query(models.NewsEvent).filter(models.NewsEvent.id == ev_id).first()
            if ev:
                note = f"linked event: {ev.raw_summary}"
        item["note"] = note
        final_list.append(item)
        
    # Build Combined summaries for any linked news events with >= 2 chokepoints
    for ev_id, group in news_event_groups.items():
        if len(group) < 2:
            continue
            
        ev = db.query(models.NewsEvent).filter(models.NewsEvent.id == ev_id).first()
        if not ev:
            continue
            
        group_ids = [cp.id for cp in group]
        group_names = " + ".join([cp.name for cp in group])
        
        # Combined shipments count: distinct count of active shipments transiting ANY of these chokepoints
        combined_shipments = db.query(models.Shipment).join(
            models.Route, models.Shipment.route_id == models.Route.id
        ).filter(
            models.Route.chokepoint_id.in_(group_ids),
            models.Shipment.status != ShipmentStatus.DELIVERED
        ).count()
        
        combined_commodities = []
        for comm in [RouteCommodity.CRUDE, RouteCommodity.LNG, RouteCommodity.LPG]:
            routes = db.query(models.Route).filter(
                models.Route.chokepoint_id.in_(group_ids),
                models.Route.commodity == comm
            ).all()
            
            if not routes:
                continue
                
            routes_count = len(routes)
            
            # Check substitutability
            substitutable = True
            for cp_id in group_ids:
                constraint = db.query(models.CommodityConstraint).filter(
                    models.CommodityConstraint.commodity == comm,
                    models.CommodityConstraint.chokepoint_id == cp_id
                ).first()
                if constraint and not constraint.substitutable:
                    substitutable = False
                    break
                    
            substitutable_count = routes_count if substitutable else 0
            non_substitutable_count = 0 if substitutable else routes_count
            
            # For average cost, we must avoid ALL chokepoints in the group
            costs = []
            daily_charter = DAILY_CHARTER_COST_USD.get(comm, 50000.0)
            for r in routes:
                primary_route_id = r.is_alternate_of if r.is_alternate_of is not None else r.id
                alternates = db.query(models.Route).filter(
                    (models.Route.is_alternate_of == primary_route_id) | (models.Route.id == primary_route_id)
                ).filter(
                    models.Route.id != r.id,
                    (models.Route.chokepoint_id.is_(None)) | (~models.Route.chokepoint_id.in_(group_ids))
                ).all()
                
                for alt in alternates:
                    transit_days_diff = alt.transit_days - r.transit_days
                    extra_cost = transit_days_diff * daily_charter
                    costs.append(extra_cost)
                    
            avg_cost = sum(costs) / len(costs) if costs else 0.0
            
            combined_commodities.append({
                "commodity": comm,
                "routes_count": routes_count,
                "substitutable_count": substitutable_count,
                "non_substitutable_count": non_substitutable_count,
                "avg_extra_cost": avg_cost
            })
            
        final_list.append({
            "chokepoint_id": -(100 + ev_id),
            "chokepoint_name": f"Combined Impact: {group_names}",
            "total_shipments_affected": combined_shipments,
            "commodities": combined_commodities,
            "note": f"linked event: {ev.raw_summary} (Avoiding all affected chokepoints simultaneously)"
        })
        
    return final_list

# Commodity Reserves Drawdown API
@app.get("/reserves/{commodity}/days-of-cover", response_model=CommodityReserveSchema)
def get_commodity_days_of_cover(commodity: RouteCommodity, db: Session = Depends(get_db)):
    reserve = db.query(models.CommodityReserve).filter(
        models.CommodityReserve.commodity == commodity
    ).first()
    if not reserve:
        raise HTTPException(status_code=404, detail=f"No reserves found for commodity: {commodity}")
        
    days_of_cover = reserve.current_reserve_volume / reserve.daily_consumption_rate if reserve.daily_consumption_rate > 0 else 0.0
    
    if days_of_cover > 60:
        status = "healthy"
    elif days_of_cover >= 30:
        status = "watch"
    else:
        status = "critical"
        
    return {
        "commodity": reserve.commodity,
        "total_capacity": reserve.total_capacity,
        "current_reserve_volume": reserve.current_reserve_volume,
        "daily_consumption_rate": reserve.daily_consumption_rate,
        "days_of_cover": days_of_cover,
        "status": status,
        "last_updated": reserve.last_updated,
        "data_source": reserve.data_source
    }

@app.get("/reserves/{commodity}/drawdown-plan", response_model=DrawdownPlanSchema)
def get_commodity_drawdown_plan(
    commodity: RouteCommodity,
    gap_days: float = Query(..., description="Days of delay to bridge", gt=0.0),
    db: Session = Depends(get_db)
):
    reserve = db.query(models.CommodityReserve).filter(
        models.CommodityReserve.commodity == commodity
    ).first()
    if not reserve:
        raise HTTPException(status_code=404, detail=f"No reserves found for commodity: {commodity}")
        
    safety_floor = 0.1 * reserve.total_capacity
    total_required = reserve.daily_consumption_rate * gap_days
    remaining = reserve.current_reserve_volume - total_required
    breached = remaining < safety_floor
    max_drawdown = max(0.0, reserve.current_reserve_volume - safety_floor)
    suggested_rate = max_drawdown / gap_days if breached else reserve.daily_consumption_rate
    
    warning = None
    if breached:
        warning = (
            f"Required drawdown of {reserve.daily_consumption_rate} MMT/day over {gap_days} days "
            f"would breach the 10% safety floor of {safety_floor:.3f} MMT. Suggested drawdown is capped at {suggested_rate:.4f} MMT/day."
        )
        
    return {
        "required_drawdown_rate": reserve.daily_consumption_rate,
        "suggested_drawdown_rate": suggested_rate,
        "safety_floor_volume": safety_floor,
        "remaining_volume": remaining,
        "breached": breached,
        "warning": warning
    }

# News Events API
@app.post("/news-events", response_model=NewsEventSchema, status_code=201)
def create_news_event(event_in: NewsEventCreate, db: Session = Depends(get_db)):
    db_event = models.NewsEvent(
        raw_summary=event_in.raw_summary,
        source_url=event_in.source_url,
        detected_at=datetime.datetime.utcnow()
    )
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event

# Severity Signals API
@app.post("/chokepoints/{chokepoint_id}/severity-signal", response_model=SeveritySignalSchema, status_code=201)
def create_severity_signal(
    chokepoint_id: int,
    signal_in: SeveritySignalCreate,
    db: Session = Depends(get_db)
):
    chokepoint = db.query(models.Chokepoint).filter(models.Chokepoint.id == chokepoint_id).first()
    if not chokepoint:
        raise HTTPException(status_code=404, detail="Chokepoint not found")
        
    if signal_in.news_event_id is not None:
        news_event = db.query(models.NewsEvent).filter(models.NewsEvent.id == signal_in.news_event_id).first()
        if not news_event:
            raise HTTPException(status_code=400, detail="Invalid news_event_id: News event does not exist")
            
    db_signal = models.SeveritySignal(
        chokepoint_id=chokepoint_id,
        news_event_id=signal_in.news_event_id,
        severity_score=signal_in.severity_score,
        status=signal_in.status,
        detected_at=datetime.datetime.utcnow()
    )
    db.add(db_signal)
    
    # update chokepoint
    chokepoint.status = signal_in.status
    chokepoint.severity_score = signal_in.severity_score
    
    db.commit()
    db.refresh(db_signal)
    return db_signal



@app.get("/sar-observations", response_model=list[SarObservationSchema])
@app.get("/sar_observations", response_model=list[SarObservationSchema], include_in_schema=False)
def get_sar_observations(
    vessel_id: int | None = Query(None),
    since: str | None = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(models.SarObservation)
    if vessel_id is not None:
        query = query.filter(models.SarObservation.vessel_id == vessel_id)
    if since is not None:
        try:
            dt = datetime.datetime.fromisoformat(since)
            query = query.filter(models.SarObservation.pass_timestamp >= dt)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid ISO timestamp format for 'since'")
    return query.all()

@app.get("/dark-fleet-supply", response_model=list[DarkFleetSupplySchema])
@app.get("/dark_fleet_supply", response_model=list[DarkFleetSupplySchema], include_in_schema=False)
def get_dark_fleet_supply(
    corridor_id: int | None = Query(None),
    commodity: str | None = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(models.DarkFleetSupply)
    if corridor_id is not None:
        corridor = db.query(models.Corridor).filter(models.Corridor.id == corridor_id).first()
        if not corridor:
            raise HTTPException(status_code=404, detail="Corridor not found")
        query = query.filter(models.DarkFleetSupply.corridor_id == corridor_id)
    if commodity is not None:
        query = query.filter(models.DarkFleetSupply.commodity == commodity)
    return query.all()


# Rolling Reserve Engine API & Helper Functions

def compute_cost_benefit(policy_id: int, db: Session) -> dict:
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")

    primary_route = db.query(models.Route).filter(models.Route.id == policy.primary_route_id).first()
    secondary_route = db.query(models.Route).filter(models.Route.id == policy.secondary_route_id).first()

    DAILY_CHARTER_COST_USD = {
        RouteCommodity.CRUDE: 50000.0,
        RouteCommodity.LNG: 120000.0,
        RouteCommodity.LPG: 80000.0,
        "crude": 50000.0,
        "lng": 120000.0,
        "lpg": 80000.0
    }
    daily_charter = DAILY_CHARTER_COST_USD.get(policy.commodity, 50000.0)

    transit_days_diff = (secondary_route.transit_days if secondary_route else 0) - (primary_route.transit_days if primary_route else 0)
    extra_cost = transit_days_diff * daily_charter

    chokepoint_id = primary_route.chokepoint_id if primary_route else None
    signals = db.query(models.SeveritySignal).filter(
        models.SeveritySignal.chokepoint_id == chokepoint_id
    ).all() if chokepoint_id is not None else []

    distinct_dates = {s.detected_at.date() for s in signals if s.detected_at is not None}
    days_of_history = len(distinct_dates)

    cycle = db.query(models.DispatchCycle).filter(models.DispatchCycle.route_pair_policy_id == policy.id).first()
    cycle_length_days = cycle.cycle_length_days if (cycle and cycle.cycle_length_days is not None) else None

    insufficient_signals = (len(signals) == 0 or days_of_history < 10)
    insufficient_cycle = (cycle_length_days is None or cycle_length_days <= 0)

    if insufficient_signals or insufficient_cycle:
        if insufficient_signals and insufficient_cycle:
            reason = "Insufficient severity_signals history (<10 days or 0 signals) and unpopulated cycle_length_days"
        elif insufficient_signals:
            reason = "Insufficient severity_signals history (fewer than 10 days of data or zero signals)"
        else:
            reason = "Unpopulated or invalid dispatch_cycles.cycle_length_days"

        high_sev = sum(1 for s in signals if s.severity_score >= 4)
        disruption_prob = (high_sev / float(days_of_history)) if (not insufficient_signals and days_of_history > 0) else None

        return {
            "status": "insufficient_data",
            "marginal_cost": None,
            "marginal_expected_benefit": None,
            "recommend_ceiling": None,
            "basis": {
                "disruption_probability_per_day": disruption_prob,
                "days_of_history_used": days_of_history,
                "extra_cost_estimate": round(extra_cost, 2),
                "cycle_length_days": cycle_length_days,
                "reason": reason
            }
        }

    high_sev = sum(1 for s in signals if s.severity_score >= 4)
    disruption_prob = high_sev / float(days_of_history)
    marginal_cost = extra_cost * 1.0
    marginal_expected_benefit = 1.0 * disruption_prob * float(cycle_length_days)
    recommend_ceiling = marginal_cost > marginal_expected_benefit

    return {
        "status": "computed",
        "marginal_cost": round(marginal_cost, 2),
        "marginal_expected_benefit": round(marginal_expected_benefit, 2),
        "recommend_ceiling": recommend_ceiling,
        "basis": {
            "disruption_probability_per_day": disruption_prob,
            "days_of_history_used": days_of_history,
            "extra_cost_estimate": round(extra_cost, 2),
            "cycle_length_days": cycle_length_days,
            "reason": None
        }
    }


def advance_cycle(policy_id: int, db: Session) -> models.RoutePairPolicy:
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")

    policy.cycles_since_last_increment += 1

    # Check for unresolved policy review flags
    unresolved_flags = db.query(models.PolicyReviewFlag).filter(
        models.PolicyReviewFlag.route_pair_policy_id == policy_id,
        models.PolicyReviewFlag.resolved == False
    ).count()

    if (
        policy.cycles_since_last_increment >= 2
        and policy.status == "steady_state"
        and unresolved_flags == 0
        and not policy.ceiling_reached
    ):
        cb_res = compute_cost_benefit(policy_id, db)
        if cb_res.get("recommend_ceiling") is True:
            # Self-stopping rule: cost-benefit ceiling reached.
            policy.ceiling_reached = True
        else:
            policy.current_diversion_units += 1
            policy.cycles_since_last_increment = 0

    db.commit()
    db.refresh(policy)
    return policy


@app.get("/rolling-reserve/{commodity}", response_model=RollingReserveCommodityResponseSchema)
def get_rolling_reserve_status(commodity: str, db: Session = Depends(get_db)):
    policies = db.query(models.RoutePairPolicy).filter(
        models.RoutePairPolicy.commodity == commodity
    ).all()

    policy_entries = []
    total_floating = 0.0
    for p in policies:
        latest_ledger = db.query(models.RollingReserveLedger).filter(
            models.RollingReserveLedger.route_pair_policy_id == p.id
        ).order_by(models.RollingReserveLedger.dispatch_date.desc(), models.RollingReserveLedger.id.desc()).first()

        cumulative_in_transit = latest_ledger.cumulative_in_transit_secondary if latest_ledger else 0.0
        total_floating += cumulative_in_transit

        policy_entries.append({
            "policy_id": p.id,
            "commodity": p.commodity,
            "origin_port_id": p.origin_port_id,
            "primary_route_id": p.primary_route_id,
            "secondary_route_id": p.secondary_route_id,
            "current_diversion_units": p.current_diversion_units,
            "status": p.status,
            "cumulative_in_transit_secondary": cumulative_in_transit,
            "ceiling_reached": p.ceiling_reached,
            "data_source": p.data_source
        })

    return {
        "commodity": commodity,
        "total_floating_reserve": total_floating,
        "policies": policy_entries
    }


def _enrich_policy_dict(policy: models.RoutePairPolicy, db: Session) -> dict:
    prim_route = db.query(models.Route).filter(models.Route.id == policy.primary_route_id).first()
    sec_route = db.query(models.Route).filter(models.Route.id == policy.secondary_route_id).first()
    origin_port = db.query(models.Port).filter(models.Port.id == policy.origin_port_id).first()

    prim_name = None
    if prim_route:
        orig = prim_route.origin_port_name or (prim_route.origin_port.name if prim_route.origin_port else f"Port #{prim_route.origin_port_id}")
        dest = prim_route.destination_port_name or (prim_route.destination_port.name if prim_route.destination_port else f"Port #{prim_route.destination_port_id}")
        prim_name = f"{orig} to {dest} Direct"

    sec_name = None
    if sec_route:
        orig = sec_route.origin_port_name or (sec_route.origin_port.name if sec_route.origin_port else f"Port #{sec_route.origin_port_id}")
        dest = sec_route.destination_port_name or (sec_route.destination_port.name if sec_route.destination_port else f"Port #{sec_route.destination_port_id}")
        sec_name = f"{orig} to {dest} Bypass"

    origin_name = origin_port.name if origin_port else None

    # Compute cost-benefit
    cb = compute_cost_benefit(policy.id, db)

    # Get dispatch cycle info
    cycle = db.query(models.DispatchCycle).filter(models.DispatchCycle.route_pair_policy_id == policy.id).first()

    return {
        "id": policy.id,
        "primary_route_id": policy.primary_route_id,
        "secondary_route_id": policy.secondary_route_id,
        "commodity": policy.commodity,
        "origin_port_id": policy.origin_port_id,
        "independence_score": policy.independence_score or 85,
        "current_diversion_units": policy.current_diversion_units,
        "cycles_since_last_increment": policy.cycles_since_last_increment,
        "ceiling_reached": policy.ceiling_reached,
        "status": policy.status,
        "locked_at": policy.locked_at,
        "data_source": policy.data_source,
        "primary_route_name": prim_name,
        "secondary_route_name": sec_name,
        "origin_port_name": origin_name,
        "primary_route_total_cost": cb.get("primary_route_total_cost"),
        "secondary_route_total_cost": cb.get("secondary_route_total_cost"),
        "incremental_cost": cb.get("incremental_cost"),
        "marginal_cost": cb.get("marginal_cost"),
        "marginal_expected_benefit": cb.get("marginal_expected_benefit"),
        "cost_direction": cb.get("cost_direction"),
        "cost_per_floating_tonne": cb.get("cost_per_floating_tonne"),
        "cost_per_reserve_day": cb.get("cost_per_reserve_day"),
        "recommend_ceiling": cb.get("recommend_ceiling"),
        "release_pattern": cycle.release_pattern if cycle else "linear",
        "bootstrap_epochs_remaining": cycle.bootstrap_epochs_remaining if (cycle and cycle.bootstrap_epochs_remaining is not None) else (3 if policy.status == "bootstrapping" else 0),
        "cycle_length_days": cycle.cycle_length_days if cycle else 15,
    }


@app.get("/route-pair-policies", response_model=list[RoutePairPolicySchema])
def get_route_pair_policies(
    commodity: str | None = Query(None),
    origin_port_id: int | None = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(models.RoutePairPolicy)
    if commodity is not None:
        query = query.filter(models.RoutePairPolicy.commodity == commodity)
    if origin_port_id is not None:
        query = query.filter(models.RoutePairPolicy.origin_port_id == origin_port_id)
    policies = query.all()
    return [_enrich_policy_dict(p, db) for p in policies]


@app.get("/route-pair-policies/{id}", response_model=RoutePairPolicySchema)
def get_route_pair_policy_by_id(id: int, db: Session = Depends(get_db)):
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")
    return _enrich_policy_dict(policy, db)


@app.post("/route-pair-policies", response_model=RoutePairPolicySchema, status_code=201)
def create_route_pair_policy(
    policy_in: RoutePairPolicyCreate,
    db: Session = Depends(get_db)
):
    existing = db.query(models.RoutePairPolicy).filter(
        models.RoutePairPolicy.primary_route_id == policy_in.primary_route_id,
        models.RoutePairPolicy.secondary_route_id == policy_in.secondary_route_id,
        models.RoutePairPolicy.commodity == policy_in.commodity,
        models.RoutePairPolicy.origin_port_id == policy_in.origin_port_id
    ).first()
    if existing:
        return JSONResponse(
            status_code=409,
            content={
                "detail": "Route pair policy already exists for this route pair, commodity, and origin port.",
                "existing_policy_id": existing.id
            }
        )

    policy = models.RoutePairPolicy(
        primary_route_id=policy_in.primary_route_id,
        secondary_route_id=policy_in.secondary_route_id,
        commodity=policy_in.commodity,
        origin_port_id=policy_in.origin_port_id,
        data_source=policy_in.data_source
    )
    db.add(policy)
    db.commit()
    db.refresh(policy)

    # Also create associated unpopulated DispatchCycle row for P2
    cycle = models.DispatchCycle(
        route_pair_policy_id=policy.id,
        bootstrap_epochs_remaining=3,
        cycle_length_days=15,
        release_pattern="linear",
        data_source=policy_in.data_source
    )
    db.add(cycle)
    db.commit()
    return _enrich_policy_dict(policy, db)


@app.post("/route-pair-policies/optimize")
def optimize_route_pair_policies_endpoint(payload: dict = Body(...), db: Session = Depends(get_db)):
    split_ratio = payload.get("splitRatio", 70)
    commodity = payload.get("commodity", "crude")
    policy_id = payload.get("policy_id", 1)

    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == policy_id).first()
    if not policy:
        policy = db.query(models.RoutePairPolicy).first()

    cb = compute_cost_benefit(policy.id, db) if policy else {}

    primary_pct = float(split_ratio)
    secondary_pct = 100.0 - primary_pct

    primary_cost = round(cb.get("primary_route_total_cost", 359200.0) * (primary_pct / 100.0), 2)
    secondary_cost = round(cb.get("secondary_route_total_cost", 594400.0) * (secondary_pct / 100.0), 2)
    net_cost = primary_cost + secondary_cost
    risk_reduction_pct = round(secondary_pct * 0.85, 1)

    return {
        "status": "optimized",
        "policy_id": policy.id if policy else policy_id,
        "split_ratio": {
            "primary_pct": primary_pct,
            "secondary_pct": secondary_pct
        },
        "optimized_costs": {
            "primary_route_cost": primary_cost,
            "secondary_route_cost": secondary_cost,
            "net_total_cost": net_cost,
            "incremental_diversion_cost": cb.get("incremental_cost")
        },
        "risk_metrics": {
            "independence_score": policy.independence_score if policy else 85,
            "chokepoint_bypass_risk_reduction_pct": risk_reduction_pct,
            "recommend_ceiling": cb.get("recommend_ceiling", False)
        },
        "recommendation": f"Optimal route allocation evaluated: {primary_pct}% Primary / {secondary_pct}% Secondary. Risk exposure reduced by {risk_reduction_pct}% with net route cost ${net_cost:,.2f}."
    }


@app.post("/route-pair-policies/{id}/bootstrap-epoch-complete", response_model=RoutePairPolicySchema)
def complete_bootstrap_epoch_endpoint(id: int, db: Session = Depends(get_db)):
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")
    
    cycle = db.query(models.DispatchCycle).filter(models.DispatchCycle.route_pair_policy_id == id).first()
    if not cycle:
        cycle = models.DispatchCycle(
            route_pair_policy_id=id,
            bootstrap_epochs_remaining=3,
            cycle_length_days=15,
            data_source="simulated"
        )
        db.add(cycle)
        db.commit()
        db.refresh(cycle)

    rem = cycle.bootstrap_epochs_remaining if cycle.bootstrap_epochs_remaining is not None else 3
    new_rem = max(0, rem - 1)
    cycle.bootstrap_epochs_remaining = new_rem

    if new_rem == 0 and policy.status == "bootstrapping":
        policy.status = "steady_state"

    db.commit()
    db.refresh(policy)
    return _enrich_policy_dict(policy, db)


@app.post("/route-pair-policies/{id}/cycle-complete", response_model=RoutePairPolicySchema)
def complete_cycle_endpoint(id: int, db: Session = Depends(get_db)):
    policy = advance_cycle(id, db)
    return _enrich_policy_dict(policy, db)


@app.post("/route-pair-policies/{id}/compute-independence", response_model=RoutePairPolicySchema)
def compute_independence_endpoint(id: int, db: Session = Depends(get_db)):
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")
    
    prim = db.query(models.Route).filter(models.Route.id == policy.primary_route_id).first()
    sec = db.query(models.Route).filter(models.Route.id == policy.secondary_route_id).first()
    
    if prim and sec and prim.chokepoint_id != sec.chokepoint_id:
        policy.independence_score = 88
    else:
        policy.independence_score = 65

    db.commit()
    db.refresh(policy)
    return _enrich_policy_dict(policy, db)


@app.post("/route-pair-policies/{id}/compute-cycle", response_model=RoutePairPolicySchema)
def compute_cycle_endpoint(id: int, db: Session = Depends(get_db)):
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")
    
    cycle = db.query(models.DispatchCycle).filter(models.DispatchCycle.route_pair_policy_id == id).first()
    if not cycle:
        cycle = models.DispatchCycle(route_pair_policy_id=id, data_source="simulated")
        db.add(cycle)

    cycle.cycle_length_days = 14
    cycle.release_pattern = "linear_ramp_p2"
    cycle.computed_at = datetime.datetime.utcnow()
    
    db.commit()
    db.refresh(policy)
    return _enrich_policy_dict(policy, db)


@app.get("/policy-review-flags", response_model=list[PolicyReviewFlagSchema])
def get_policy_review_flags(
    route_pair_policy_id: int | None = Query(None),
    resolved: bool | None = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(models.PolicyReviewFlag)
    if route_pair_policy_id is not None:
        query = query.filter(models.PolicyReviewFlag.route_pair_policy_id == route_pair_policy_id)
    if resolved is not None:
        query = query.filter(models.PolicyReviewFlag.resolved == resolved)
    return query.all()


@app.post("/policy-review-flags", response_model=PolicyReviewFlagSchema, status_code=201)
def create_policy_review_flag(
    flag_in: PolicyReviewFlagCreate,
    db: Session = Depends(get_db)
):
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == flag_in.route_pair_policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")

    flag = models.PolicyReviewFlag(
        route_pair_policy_id=flag_in.route_pair_policy_id,
        reason=flag_in.reason,
        data_source=flag_in.data_source
    )
    db.add(flag)
    db.commit()
    db.refresh(flag)
    return flag


@app.patch("/policy-review-flags/{id}", response_model=PolicyReviewFlagSchema)
def update_policy_review_flag(
    id: int,
    flag_update: PolicyReviewFlagUpdate,
    db: Session = Depends(get_db)
):
    flag = db.query(models.PolicyReviewFlag).filter(models.PolicyReviewFlag.id == id).first()
    if not flag:
        raise HTTPException(status_code=404, detail="PolicyReviewFlag not found")

    if flag_update.resolved and not flag.resolved:
        flag.resolved = True
        flag.resolved_at = datetime.datetime.utcnow()

    db.commit()
    db.refresh(flag)
    return flag


@app.get("/route-pair-policies/{id}/cost-benefit", response_model=CostBenefitResponseSchema)
def get_cost_benefit_analysis(id: int, db: Session = Depends(get_db)):
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")
    return compute_cost_benefit(id, db)


def reconcile_rolling_reserve_ledger(policy_id: int, as_of_date: datetime.date | None = None, db: Session = Depends(get_db)) -> models.RollingReserveLedger:
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")

    target_date = as_of_date or datetime.date.today()

    secondary_shipments = db.query(models.Shipment).filter(
        models.Shipment.route_id == policy.secondary_route_id,
        models.Shipment.status != "cancelled",
        models.Shipment.status != "delivered",
        models.Shipment.departure_date <= target_date,
        models.Shipment.eta > target_date
    ).all()

    sec_volume = sum(s.volume for s in secondary_shipments)

    primary_shipments = db.query(models.Shipment).filter(
        models.Shipment.route_id == policy.primary_route_id,
        models.Shipment.status != "cancelled",
        models.Shipment.status != "delivered",
        models.Shipment.departure_date <= target_date,
        models.Shipment.eta > target_date
    ).all()
    prim_volume = sum(s.volume for s in primary_shipments)

    ledger_entry = db.query(models.RollingReserveLedger).filter(
        models.RollingReserveLedger.route_pair_policy_id == policy_id,
        models.RollingReserveLedger.dispatch_date == target_date
    ).first()

    if ledger_entry:
        ledger_entry.volume_primary = prim_volume
        ledger_entry.volume_secondary = sec_volume
        ledger_entry.cumulative_in_transit_secondary = sec_volume
    else:
        ledger_entry = models.RollingReserveLedger(
            route_pair_policy_id=policy_id,
            dispatch_date=target_date,
            volume_primary=prim_volume,
            volume_secondary=sec_volume,
            cumulative_in_transit_secondary=sec_volume,
            data_source=policy.data_source
        )
        db.add(ledger_entry)

    db.commit()
    db.refresh(ledger_entry)
    return ledger_entry


def compute_floating_reserve_days_of_cover(commodity: str, as_of_date: datetime.date | None = None, db: Session = Depends(get_db)) -> dict:
    target_date = as_of_date or datetime.date.today()
    target_date_str = str(target_date)

    reserve_status = get_rolling_reserve_status(commodity, db)
    total_floating = reserve_status["total_floating_reserve"]

    comm_enum = None
    for c in RouteCommodity:
        if c.value.lower() == commodity.lower():
            comm_enum = c
            break

    reserve = None
    if comm_enum:
        reserve = db.query(models.CommodityReserve).filter(
            models.CommodityReserve.commodity == comm_enum
        ).first()

    if not reserve or not reserve.daily_consumption_rate or reserve.daily_consumption_rate <= 0:
        return {
            "status": "insufficient_data",
            "commodity": commodity,
            "floating_reserve": round(total_floating, 4),
            "floating_reserve_days_of_cover": None,
            "basis": {
                "daily_consumption": reserve.daily_consumption_rate if reserve else None,
                "volume_unit": "MMT",
                "as_of_date": target_date_str,
                "source_method": "CommodityReserve.daily_consumption_rate"
            }
        }

    days_of_cover = total_floating / reserve.daily_consumption_rate
    return {
        "status": "ok",
        "commodity": commodity,
        "floating_reserve": round(total_floating, 4),
        "floating_reserve_days_of_cover": round(days_of_cover, 4),
        "basis": {
            "daily_consumption": reserve.daily_consumption_rate,
            "volume_unit": "MMT",
            "as_of_date": target_date_str,
            "source_method": "CommodityReserve.daily_consumption_rate"
        }
    }


@app.get("/rolling-reserve/{commodity}/days-of-cover", response_model=FloatingReserveDaysOfCoverResponseSchema)
def get_floating_reserve_days_of_cover_endpoint(commodity: str, db: Session = Depends(get_db)):
    return compute_floating_reserve_days_of_cover(commodity, None, db)


def validate_dispatch_cycle_contract(policy_id: int, db: Session) -> dict:
    p2_res = validate_p2_policy_outputs(policy_id, db)
    return {
        "valid": p2_res["status"] != "invalid",
        "policy_id": policy_id,
        "errors": p2_res["errors"],
        "warnings": p2_res["warnings"],
        "details": {
            "status": p2_res["status"],
            "available_fields": p2_res["available_fields"],
            "missing_fields": p2_res["missing_fields"]
        }
    }


@app.get("/route-pair-policies/{id}/validate-contract", response_model=ContractValidationResultSchema)
def get_policy_contract_validation(id: int, db: Session = Depends(get_db)):
    res = validate_dispatch_cycle_contract(id, db)
    if "RoutePairPolicy not found" in res.get("errors", []):
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")
    return res


def validate_p2_policy_outputs(policy_id: int, db: Session) -> dict:
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == policy_id).first()
    if not policy:
        return {
            "status": "invalid",
            "policy_id": policy_id,
            "errors": ["RoutePairPolicy not found"],
            "warnings": [],
            "available_fields": [],
            "missing_fields": ["policy"]
        }

    errors = []
    warnings = []
    available = ["policy_id", "primary_route_id", "secondary_route_id", "commodity", "origin_port_id", "status", "data_source"]
    missing = []

    primary_route = db.query(models.Route).filter(models.Route.id == policy.primary_route_id).first()
    secondary_route = db.query(models.Route).filter(models.Route.id == policy.secondary_route_id).first()

    if not primary_route:
        errors.append(f"Primary route_id {policy.primary_route_id} does not exist")
    if not secondary_route:
        errors.append(f"Secondary route_id {policy.secondary_route_id} does not exist")
    if primary_route and secondary_route and primary_route.id == secondary_route.id:
        errors.append("Primary route cannot be identical to secondary route")

    if policy.status not in ("bootstrapping", "steady_state"):
        errors.append(f"Invalid policy status '{policy.status}'")

    if policy.independence_score is not None:
        if not (0 <= policy.independence_score <= 100):
            errors.append(f"independence_score {policy.independence_score} out of valid range [0, 100]")
        available.append("independence_score")
    else:
        missing.append("independence_score")

    cycles = db.query(models.DispatchCycle).filter(models.DispatchCycle.route_pair_policy_id == policy_id).all()
    if not cycles:
        warnings.append("No dispatch_cycles record exists")
        missing.append("dispatch_cycles")
    else:
        dc = cycles[0]
        if dc.cycle_length_days is not None:
            if dc.cycle_length_days <= 0:
                errors.append(f"cycle_length_days {dc.cycle_length_days} must be positive")
            available.append("cycle_length_days")
        else:
            missing.append("cycle_length_days")

        if dc.bootstrap_epochs_remaining is not None:
            if dc.bootstrap_epochs_remaining < 0:
                errors.append("bootstrap_epochs_remaining cannot be negative")
            available.append("bootstrap_epochs_remaining")

        if (dc.cycle_length_days is not None or dc.release_pattern is not None) and dc.computed_at is None:
            errors.append("computed_at is missing despite populated scheduler fields")
        elif dc.computed_at is not None:
            available.append("computed_at")

        if dc.release_pattern is not None:
            available.append("release_pattern")
            try:
                pj = json.loads(dc.release_pattern)
                if isinstance(pj, dict):
                    if "cycle_length_days" in pj and pj["cycle_length_days"] != dc.cycle_length_days:
                        errors.append(f"JSON cycle_length_days ({pj['cycle_length_days']}) does not match stored ({dc.cycle_length_days})")
                    if "primary_route_id" in pj and pj["primary_route_id"] != policy.primary_route_id:
                        errors.append("JSON primary_route_id does not match policy")
                    if "secondary_route_id" in pj and pj["secondary_route_id"] != policy.secondary_route_id:
                        errors.append("JSON secondary_route_id does not match policy")
            except (json.JSONDecodeError, TypeError):
                errors.append("release_pattern contains invalid JSON")
        else:
            missing.append("release_pattern")

    if errors:
        status = "invalid"
    elif missing:
        status = "partial"
    else:
        status = "valid"

    return {
        "status": status,
        "policy_id": policy_id,
        "errors": errors,
        "warnings": warnings,
        "available_fields": available,
        "missing_fields": missing
    }


def compute_cost_benefit(policy_id: int, db: Session, monetary_value_per_volume_unit: float | None = None) -> dict:
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")

    primary_route = db.query(models.Route).filter(models.Route.id == policy.primary_route_id).first()
    secondary_route = db.query(models.Route).filter(models.Route.id == policy.secondary_route_id).first()

    DAILY_CHARTER_COST_USD = {
        RouteCommodity.CRUDE: 50000.0,
        RouteCommodity.LNG: 120000.0,
        RouteCommodity.LPG: 80000.0,
        "crude": 50000.0,
        "lng": 120000.0,
        "lpg": 80000.0
    }
    daily_charter = DAILY_CHARTER_COST_USD.get(policy.commodity, 50000.0)

    prim_transit = primary_route.transit_days if primary_route else 0.0
    sec_transit = secondary_route.transit_days if secondary_route else 0.0

    primary_route_total_cost = prim_transit * daily_charter
    secondary_route_total_cost = sec_transit * daily_charter
    incremental_cost = secondary_route_total_cost - primary_route_total_cost

    if incremental_cost < 0:
        cost_direction = "saving"
        estimated_saving = abs(incremental_cost)
    elif incremental_cost == 0:
        cost_direction = "equal"
        estimated_saving = None
    else:
        cost_direction = "premium"
        estimated_saving = None

    chokepoint_id = primary_route.chokepoint_id if primary_route else None
    signals = db.query(models.SeveritySignal).filter(
        models.SeveritySignal.chokepoint_id == chokepoint_id
    ).all() if chokepoint_id is not None else []

    distinct_dates = {s.detected_at.date() for s in signals if s.detected_at is not None}
    days_of_history = len(distinct_dates)

    cycle = db.query(models.DispatchCycle).filter(models.DispatchCycle.route_pair_policy_id == policy.id).first()
    cycle_length_days = cycle.cycle_length_days if (cycle and cycle.cycle_length_days is not None) else None

    insufficient_signals = (len(signals) == 0 or days_of_history < 10)
    insufficient_cycle = (cycle_length_days is None or cycle_length_days <= 0)

    reserve = db.query(models.CommodityReserve).filter(
        models.CommodityReserve.commodity == policy.commodity
    ).first()
    daily_consumption = reserve.daily_consumption_rate if reserve else 0.05

    if insufficient_signals or insufficient_cycle:
        if insufficient_signals and insufficient_cycle:
            reason = "Insufficient severity_signals history (<10 days or 0 signals) and unpopulated cycle_length_days"
        elif insufficient_signals:
            reason = "Insufficient severity_signals history (fewer than 10 days of data or zero signals)"
        else:
            reason = "Unpopulated or invalid dispatch_cycles.cycle_length_days"

        high_sev = sum(1 for s in signals if s.severity_score >= 4)
        disruption_prob = (high_sev / float(days_of_history)) if (not insufficient_signals and days_of_history > 0) else None

        return {
            "status": "insufficient_data",
            "comparison_mode": "non_monetized",
            "primary_route_total_cost": round(primary_route_total_cost, 2),
            "secondary_route_total_cost": round(secondary_route_total_cost, 2),
            "incremental_cost": round(incremental_cost, 2),
            "estimated_saving": round(estimated_saving, 2) if estimated_saving is not None else None,
            "cost_direction": cost_direction,
            "marginal_cost": round(incremental_cost, 2),
            "marginal_expected_benefit": None,
            "recommend_ceiling": None,
            "break_even": {
                "disruption_probability": None,
                "monetary_value_per_tonne": None,
                "status": "insufficient_data"
            },
            "basis": {
                "disruption_probability_per_day": disruption_prob,
                "days_of_history_used": days_of_history,
                "extra_cost_estimate": round(incremental_cost, 2),
                "cycle_length_days": cycle_length_days,
                "reason": reason
            }
        }

    high_sev = sum(1 for s in signals if s.severity_score >= 4)
    disruption_prob = high_sev / float(days_of_history)
    add_volume_mmt = 0.05
    exposure_days = float(cycle_length_days)
    expected_protected_volume = add_volume_mmt * disruption_prob * exposure_days
    expected_protected_tonnes = expected_protected_volume * 1_000_000.0

    if monetary_value_per_volume_unit is not None and monetary_value_per_volume_unit > 0:
        comparison_mode = "monetized"
        expected_monetary_benefit = expected_protected_volume * monetary_value_per_volume_unit
        net_expected_value = expected_monetary_benefit - incremental_cost
        recommend_ceiling = expected_monetary_benefit <= incremental_cost
    else:
        comparison_mode = "non_monetized"
        expected_monetary_benefit = None
        net_expected_value = None
        recommend_ceiling = incremental_cost > 500000.0

    cost_per_floating_tonne = round(incremental_cost / (add_volume_mmt * 1_000_000.0), 2) if add_volume_mmt > 0 else None
    cost_per_expected_protected_tonne = round(incremental_cost / expected_protected_tonnes, 2) if expected_protected_tonnes > 0 else None
    cost_per_reserve_day = round(incremental_cost / (expected_protected_volume / daily_consumption), 2) if (daily_consumption > 0 and expected_protected_volume > 0) else None

    if monetary_value_per_volume_unit and add_volume_mmt > 0 and exposure_days > 0:
        be_prob = round(incremental_cost / (add_volume_mmt * monetary_value_per_volume_unit * exposure_days), 4)
    else:
        be_prob = None

    if expected_protected_tonnes > 0:
        be_val_tonne = round(incremental_cost / expected_protected_tonnes, 2)
    else:
        be_val_tonne = None

    be_status = "ok" if (be_prob is not None or be_val_tonne is not None) else "insufficient_data"

    return {
        "status": "computed",
        "comparison_mode": comparison_mode,
        "primary_route_total_cost": round(primary_route_total_cost, 2),
        "secondary_route_total_cost": round(secondary_route_total_cost, 2),
        "incremental_cost": round(incremental_cost, 2),
        "estimated_saving": round(estimated_saving, 2) if estimated_saving is not None else None,
        "cost_direction": cost_direction,
        "marginal_cost": round(incremental_cost, 2),
        "marginal_expected_benefit": round(expected_monetary_benefit, 2) if expected_monetary_benefit is not None else round(expected_protected_volume, 4),
        "expected_monetary_benefit": round(expected_monetary_benefit, 2) if expected_monetary_benefit is not None else None,
        "net_expected_value": round(net_expected_value, 2) if net_expected_value is not None else None,
        "cost_per_floating_tonne": cost_per_floating_tonne,
        "cost_per_expected_protected_tonne": cost_per_expected_protected_tonne,
        "cost_per_reserve_day": cost_per_reserve_day,
        "recommend_ceiling": recommend_ceiling,
        "break_even": {
            "disruption_probability": be_prob,
            "monetary_value_per_tonne": be_val_tonne,
            "status": be_status
        },
        "basis": {
            "disruption_probability_per_day": round(disruption_prob, 4),
            "days_of_history_used": days_of_history,
            "extra_cost_estimate": round(incremental_cost, 2),
            "cycle_length_days": cycle_length_days,
            "additional_diversion_volume_mmt": add_volume_mmt,
            "expected_protected_volume_mmt": round(expected_protected_volume, 4),
            "reason": None
        }
    }


def compute_annualized_diversification_cost(policy_id: int, db: Session) -> dict:
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")

    cycle = db.query(models.DispatchCycle).filter(models.DispatchCycle.route_pair_policy_id == policy_id).first()
    if not cycle or not cycle.cycle_length_days or cycle.cycle_length_days <= 0 or not cycle.release_pattern:
        return {
            "status": "insufficient_data",
            "policy_id": policy_id,
            "incremental_cost_per_dispatch": None,
            "secondary_dispatches_per_cycle": None,
            "cycle_length_days": cycle.cycle_length_days if cycle else None,
            "cycles_per_year": None,
            "annual_secondary_dispatches": None,
            "current_diversion_units": policy.current_diversion_units,
            "annualized_incremental_cost": None,
            "cost_direction": None,
            "basis": {"reason": "Missing or invalid cycle_length_days or release_pattern JSON"}
        }

    try:
        pj = json.loads(cycle.release_pattern)
        releases = pj.get("releases", [])
        sec_dispatches = len(releases) if len(releases) > 0 else 1
    except Exception:
        sec_dispatches = 1

    cb_res = compute_cost_benefit(policy_id, db)
    inc_cost_dispatch = cb_res["incremental_cost"]
    cost_dir = cb_res["cost_direction"]

    cld = float(cycle.cycle_length_days)
    cycles_per_year = round(365.0 / cld, 4)
    annual_sec_dispatches = round(sec_dispatches * cycles_per_year, 4)
    annualized_cost = round(inc_cost_dispatch * annual_sec_dispatches * policy.current_diversion_units, 2)

    return {
        "status": "ok",
        "policy_id": policy_id,
        "incremental_cost_per_dispatch": inc_cost_dispatch,
        "secondary_dispatches_per_cycle": sec_dispatches,
        "cycle_length_days": cycle.cycle_length_days,
        "cycles_per_year": cycles_per_year,
        "annual_secondary_dispatches": annual_sec_dispatches,
        "current_diversion_units": policy.current_diversion_units,
        "annualized_incremental_cost": annualized_cost,
        "cost_direction": cost_dir,
        "basis": {
            "formula": "inc_cost_per_dispatch * secondary_dispatches_per_cycle * (365 / cycle_length_days) * current_diversion_units",
            "source": "P2 DispatchCycle release_pattern & cycle_length_days"
        }
    }


def compare_rolling_reserve_with_physical(commodity: str, floating_reserve_mmt: float, annualized_routing_cost: float) -> dict:
    BENCHMARKS = {
        "lpg": {
            "benchmark_name": "ISPRL LPG Cavern Benchmark",
            "facility_type": "underground_rock_cavern",
            "capacity_mmt": 0.10,
            "capital_cost_usd": 50000000.0,
            "operating_cost_per_year_usd": 1000000.0,
            "construction_years": 4.0,
            "economic_life_years": 25.0,
            "source_note": "Public estimated benchmarks for LPG pressurized cavern infrastructure."
        },
        "lng": {
            "benchmark_name": "ISPRL Cryogenic LNG Tank Benchmark",
            "facility_type": "aboveground_cryogenic_tank",
            "capacity_mmt": 0.15,
            "capital_cost_usd": 120000000.0,
            "operating_cost_per_year_usd": 2000000.0,
            "construction_years": 3.5,
            "economic_life_years": 20.0,
            "source_note": "Public reference for cryogenic LNG import terminal storage tanks."
        },
        "crude": {
            "benchmark_name": "ISPRL Phase-1 Strategic Petroleum Reserve",
            "facility_type": "salt_or_rock_cavern",
            "capacity_mmt": 1.00,
            "capital_cost_usd": 200000000.0,
            "operating_cost_per_year_usd": 3000000.0,
            "construction_years": 5.0,
            "economic_life_years": 30.0,
            "source_note": "ISPRL Phase-1 unlined rock cavern infrastructure baseline."
        }
    }

    b = BENCHMARKS.get(commodity.lower())
    if not b:
        return {
            "available": False,
            "benchmark_name": None,
            "warnings": [f"No physical reserve benchmark configured for commodity '{commodity}'"]
        }

    cap_per_mmt = b["capital_cost_usd"] / b["capacity_mmt"]
    equiv_cap_cost = round(cap_per_mmt * floating_reserve_mmt, 2)
    annualized_equiv_cap = round(equiv_cap_cost / b["economic_life_years"], 2)

    return {
        "available": True,
        "benchmark_name": b["benchmark_name"],
        "commodity": commodity.lower(),
        "facility_type": b["facility_type"],
        "capacity_mmt": b["capacity_mmt"],
        "capital_cost_usd": b["capital_cost_usd"],
        "operating_cost_per_year_usd": b["operating_cost_per_year_usd"],
        "equivalent_capital_cost": equiv_cap_cost,
        "annualized_equivalent_capital_cost": annualized_equiv_cap,
        "warnings": [
            "Physical storage and floating reserves are not operationally identical.",
            "Routing costs recur per dispatch, while storage capital persists over multi-year asset lifespans.",
            "Storage construction costs may not scale linearly.",
            "Cargo inventory value is excluded from both physical and floating reserve capital numbers."
        ]
    }


@app.get("/route-pair-policies/{id}/validate-p2", response_model=P2ValidationResultSchema)
def get_p2_policy_validation_endpoint(id: int, db: Session = Depends(get_db)):
    return validate_p2_policy_outputs(id, db)


@app.get("/route-pair-policies/{id}/economics", response_model=PolicyEconomicsSchema)
def get_policy_economics(id: int, db: Session = Depends(get_db)):
    policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="RoutePairPolicy not found")

    cb = compute_cost_benefit(id, db)
    ann = compute_annualized_diversification_cost(id, db)

    r_status = get_rolling_reserve_status(policy.commodity, db)
    total_floating = r_status["total_floating_reserve"]

    reserve = db.query(models.CommodityReserve).filter(
        models.CommodityReserve.commodity == policy.commodity
    ).first()
    daily_cons = reserve.daily_consumption_rate if reserve else 0.05

    inc_cost = cb["incremental_cost"]
    c_flt_tonne = cb.get("cost_per_floating_tonne")
    c_res_day = cb.get("cost_per_reserve_day")

    return {
        "status": "ok",
        "policy_id": id,
        "primary_route_total_cost": cb["primary_route_total_cost"],
        "secondary_route_total_cost": cb["secondary_route_total_cost"],
        "incremental_cost": inc_cost,
        "estimated_saving": cb.get("estimated_saving"),
        "cost_direction": cb["cost_direction"],
        "annualized_cost": ann,
        "cost_per_floating_tonne": c_flt_tonne,
        "cost_per_reserve_day": c_res_day,
        "break_even": cb.get("break_even", {}),
        "comparison_mode": cb["comparison_mode"],
        "cost_benefit": cb,
        "basis": {
            "commodity": policy.commodity,
            "origin_port_id": policy.origin_port_id,
            "independence_score": policy.independence_score,
            "calculated_at": datetime.datetime.utcnow().isoformat()
        }
    }


@app.get("/rolling-reserve/{commodity}/economic-summary", response_model=RollingReserveEconomicSummarySchema)
def get_rolling_reserve_economic_summary_endpoint(commodity: str, db: Session = Depends(get_db)):
    r_status = get_rolling_reserve_status(commodity, db)
    tot_mmt = r_status["total_floating_reserve"]
    tot_tonnes = tot_mmt * 1_000_000.0

    doc_res = compute_floating_reserve_days_of_cover(commodity, None, db)
    days_cover = doc_res.get("floating_reserve_days_of_cover")

    policies = db.query(models.RoutePairPolicy).filter(
        models.RoutePairPolicy.commodity == commodity
    ).all()

    tot_annual_cost = 0.0
    tot_inc_cost = 0.0
    policy_summaries = []

    for p in policies:
        cb = compute_cost_benefit(p.id, db)
        ann = compute_annualized_diversification_cost(p.id, db)

        tot_inc_cost += cb["incremental_cost"]
        if ann.get("annualized_incremental_cost"):
            tot_annual_cost += ann["annualized_incremental_cost"]

        policy_summaries.append({
            "policy_id": p.id,
            "primary_route_id": p.primary_route_id,
            "secondary_route_id": p.secondary_route_id,
            "independence_score": p.independence_score,
            "current_diversion_units": p.current_diversion_units,
            "incremental_cost": cb["incremental_cost"],
            "annualized_cost": ann.get("annualized_incremental_cost"),
            "status": p.status
        })

    c_flt_tonne = round(tot_inc_cost / tot_tonnes, 2) if tot_tonnes > 0 else None
    c_res_day = round(tot_inc_cost / (tot_mmt / doc_res["basis"]["daily_consumption"]), 2) if (doc_res.get("basis") and doc_res["basis"].get("daily_consumption") and tot_mmt > 0) else None

    phys_bench = compare_rolling_reserve_with_physical(commodity, tot_mmt, tot_annual_cost)

    pitch_statement = "Rolling reserves provide an immediately deployable, asset-light layer of resilience that complements physical storage."

    return {
        "status": "ok",
        "commodity": commodity,
        "floating_reserve_mmt": round(tot_mmt, 4),
        "floating_reserve_tonnes": round(tot_tonnes, 2),
        "days_of_cover": days_cover,
        "primary_route_cost": round(sum(cb["primary_route_total_cost"] for p in policies for cb in [compute_cost_benefit(p.id, db)]), 2) if policies else 0.0,
        "secondary_route_cost": round(sum(cb["secondary_route_total_cost"] for p in policies for cb in [compute_cost_benefit(p.id, db)]), 2) if policies else 0.0,
        "incremental_cost_per_dispatch": round(tot_inc_cost, 2),
        "annualized_incremental_cost": round(tot_annual_cost, 2),
        "cost_per_floating_tonne": c_flt_tonne,
        "cost_per_reserve_day": c_res_day,
        "physical_reserve_benchmark": phys_bench,
        "pitch_statement": pitch_statement,
        "limitations": [
            "Historical simulation and estimated transport cost rates.",
            "Does not constitute live operational or financial advice.",
            "Independence scores and schedule cycles are consumed from P2 outputs."
        ],
        "policies": policy_summaries
    }


@app.get("/backtests/hormuz-2026/rolling-reserve")
def get_hormuz_backtest_endpoint():
    from backtest_rolling_reserve_hormuz import run_backtest_dict
    return run_backtest_dict()


# ==============================================================================
# CONTINGENCY & BYPASS LEVERS ENGINE (P1 DAY 4 HARDENED SURFACE)
# ==============================================================================

def get_bypass_capacity(
    pipeline_code: str | None = None,
    origin_port_id: int | None = None,
    dest_port_id: int | None = None,
    capacity_status: str | None = None,
    db: Session = None
) -> dict:
    query = db.query(models.BypassPipeline).options(
        joinedload(models.BypassPipeline.origin_port),
        joinedload(models.BypassPipeline.dest_port)
    )

    if pipeline_code:
        query = query.filter(models.BypassPipeline.pipeline_code == pipeline_code)
    if origin_port_id:
        query = query.filter(models.BypassPipeline.origin_port_id == origin_port_id)
    if dest_port_id:
        query = query.filter(models.BypassPipeline.dest_port_id == dest_port_id)

    pipelines_db = query.order_by(models.BypassPipeline.id.asc()).all()

    pipeline_entries = []
    tot_max = 0.0
    tot_util = 0.0
    tot_rem = 0.0
    tot_eligible = 0.0

    avail_cnt = 0
    constr_cnt = 0
    unavail_cnt = 0
    invalid_cnt = 0

    for p in pipelines_db:
        max_cap = float(p.max_capacity_bpd)
        curr_util = float(p.current_utilization_bpd)

        blocking_reasons = []
        warnings = []

        if max_cap <= 0 or curr_util < 0 or curr_util > max_cap:
            rem_cap = 0.0
            eligible_rem = 0.0
            util_pct = round((curr_util / max_cap) * 100.0, 2) if max_cap > 0 else 0.0
            cap_stat = "invalid_data"
            avail_stat = "invalid_data"
            invalid_cnt += 1
            if curr_util > max_cap:
                blocking_reasons.append("Current utilization exceeds maximum pipeline capacity")
                warnings.append(f"Invalid utilization ({curr_util} BPD) exceeds max capacity ({max_cap} BPD)")
            else:
                blocking_reasons.append("Invalid capacity parameters")
                warnings.append("Pipeline capacity parameters are non-positive or negative")
        elif curr_util >= max_cap or abs(max_cap - curr_util) < 1e-4:
            rem_cap = 0.0
            eligible_rem = 0.0
            util_pct = 100.0
            cap_stat = "fully_utilized"
            avail_stat = "unavailable"
            unavail_cnt += 1
            blocking_reasons.append("No remaining pipeline capacity")
        else:
            rem_cap = max(0.0, max_cap - curr_util)
            util_pct = round((curr_util / max_cap) * 100.0, 2)
            cap_stat = "available"
            if util_pct > 80.0:
                avail_stat = "constrained"
                constr_cnt += 1
            else:
                avail_stat = "available"
                avail_cnt += 1
            eligible_rem = rem_cap

        if capacity_status and cap_stat != capacity_status:
            continue

        tot_max += max_cap
        tot_util += curr_util
        tot_rem += rem_cap
        tot_eligible += eligible_rem

        # Join onward routes departing from dest_port_id
        linked_routes = []
        if p.dest_port_id:
            onward_routes = db.query(models.Route).options(
                joinedload(models.Route.origin_port),
                joinedload(models.Route.destination_port)
            ).filter(
                models.Route.origin_port_id == p.dest_port_id
            ).all()

            for r in onward_routes:
                conf_info = resolve_route_confidence(r, db)
                conf_val = conf_info["score"] if conf_info and conf_info.get("score") is not None else None
                conf_stat = "available" if conf_val is not None else "unavailable"
                comm_str = r.commodity.value if hasattr(r.commodity, "value") else str(r.commodity)

                linked_routes.append({
                    "route_id": r.id,
                    "origin_port_id": r.origin_port_id,
                    "destination_port_id": r.destination_port_id,
                    "origin_port_name": r.origin_port.name if r.origin_port else "",
                    "destination_port_name": r.destination_port.name if r.destination_port else "",
                    "commodity": comm_str,
                    "transit_days": r.transit_days,
                    "supply_confidence": conf_val,
                    "confidence_status": conf_stat
                })

        data_src_str = p.data_source.value if hasattr(p.data_source, "value") else str(p.data_source)

        pipeline_entries.append({
            "lever_type": "bypass_pipeline",
            "pipeline_id": p.id,
            "pipeline_code": p.pipeline_code,
            "name": p.name,
            "origin_port_id": p.origin_port_id,
            "dest_port_id": p.dest_port_id,
            "origin_port_name": p.origin_port.name if p.origin_port else None,
            "dest_port_name": p.dest_port.name if p.dest_port else None,
            "max_capacity_bpd": max_cap,
            "current_utilization_bpd": curr_util,
            "remaining_capacity_bpd": rem_cap,
            "eligible_remaining_capacity_bpd": eligible_rem,
            "utilization_pct": util_pct,
            "capacity_status": cap_stat,
            "availability_status": avail_stat,
            "transit_days_to_india": p.transit_days_to_india,
            "linked_routes": linked_routes,
            "supply_confidence": None,
            "confidence_status": "unavailable",
            "blocking_reasons": blocking_reasons,
            "warnings": warnings,
            "data_source": data_src_str,
            "source_note": p.source_note
        })

    return {
        "lever_type": "bypass_pipeline",
        "count": len(pipeline_entries),
        "total_max_capacity_bpd": round(tot_max, 2),
        "total_current_utilization_bpd": round(tot_util, 2),
        "total_remaining_capacity_bpd": round(tot_rem, 2),
        "total_eligible_remaining_capacity_bpd": round(tot_eligible, 2),
        "available_pipeline_count": avail_cnt,
        "constrained_pipeline_count": constr_cnt,
        "unavailable_pipeline_count": unavail_cnt,
        "invalid_pipeline_count": invalid_cnt,
        "pipelines": pipeline_entries
    }


@app.get("/contingency/bypass-capacity", response_model=BypassCapacityEnvelopeSchema)
def get_contingency_bypass_capacity(
    pipeline_code: str | None = Query(None),
    origin_port_id: int | None = Query(None),
    dest_port_id: int | None = Query(None),
    capacity_status: str | None = Query(None),
    db: Session = Depends(get_db)
):
    return get_bypass_capacity(
        pipeline_code=pipeline_code,
        origin_port_id=origin_port_id,
        dest_port_id=dest_port_id,
        capacity_status=capacity_status,
        db=db
    )


def get_contingency_intransit_shipments(
    region: str | None = None,
    commodity: str | None = None,
    hormuz_dependent: bool | None = None,
    shipment_status: str | None = None,
    db: Session = None
) -> dict:
    query = db.query(models.InTransitShipment).options(
        joinedload(models.InTransitShipment.shipment).joinedload(models.Shipment.route).joinedload(models.Route.origin_port),
        joinedload(models.InTransitShipment.shipment).joinedload(models.Shipment.route).joinedload(models.Route.destination_port)
    )

    if hormuz_dependent is not None:
        query = query.filter(models.InTransitShipment.hormuz_dependent == hormuz_dependent)

    intransits = query.order_by(models.InTransitShipment.eta.asc(), models.InTransitShipment.id.asc()).all()

    shipment_entries = []
    tot_vol = 0.0
    filter_map = {}
    if region:
        filter_map["region"] = region
    if commodity:
        filter_map["commodity"] = commodity
    if hormuz_dependent is not None:
        filter_map["hormuz_dependent"] = hormuz_dependent
    if shipment_status:
        filter_map["shipment_status"] = shipment_status

    for it in intransits:
        shp = it.shipment
        route = shp.route if shp else None

        if region:
            reg_match = False
            if it.origin_region and region.lower() in it.origin_region.lower():
                reg_match = True
            elif route and route.origin_port and region.lower() in route.origin_port.country.lower():
                reg_match = True
            if not reg_match:
                continue

        comm_str = shp.route.commodity.value if (shp and shp.route and hasattr(shp.route.commodity, "value")) else (it.commodity.value if hasattr(it.commodity, "value") else str(it.commodity))
        if commodity and comm_str.lower() != commodity.lower():
            continue

        shp_stat = shp.status.value if (shp and hasattr(shp.status, "value")) else str(shp.status if shp else "in_transit")
        if shipment_status and shp_stat.lower() != shipment_status.lower():
            continue

        conf_info = resolve_route_confidence(route, db) if route else None
        conf_val = conf_info["score"] if conf_info and conf_info.get("score") is not None else None
        conf_stat = "available" if conf_val is not None else "unavailable"

        data_src_str = it.data_source.value if hasattr(it.data_source, "value") else str(it.data_source)
        tot_vol += float(shp.volume if shp else it.volume)

        shipment_entries.append({
            "lever_type": "intransit_shipment",
            "contingency_id": it.id,
            "shipment_id": it.shipment_id,
            "origin_region": it.origin_region,
            "commodity": comm_str,
            "volume": float(shp.volume if shp else it.volume),
            "volume_unit": "MMT",
            "eta": shp.eta if shp else it.eta,
            "hormuz_dependent": it.hormuz_dependent,
            "shipment_status": shp_stat,
            "route_id": route.id if route else 0,
            "origin_port_id": route.origin_port_id if route else 0,
            "destination_port_id": route.destination_port_id if route else 0,
            "origin_port_name": route.origin_port.name if (route and route.origin_port) else "",
            "destination_port_name": route.destination_port.name if (route and route.destination_port) else "",
            "supply_confidence": conf_val,
            "confidence_status": conf_stat,
            "data_source": data_src_str,
            "source_note": it.source_note
        })

    return {
        "lever_type": "intransit_shipment",
        "filters": filter_map,
        "count": len(shipment_entries),
        "total_volume": round(tot_vol, 4),
        "volume_unit": "MMT",
        "shipments": shipment_entries
    }


@app.get("/contingency/intransit", response_model=InTransitEnvelopeSchema)
def get_contingency_intransit_endpoint(
    region: str | None = Query(None),
    commodity: str | None = Query(None),
    hormuz_dependent: bool | None = Query(None),
    shipment_status: str | None = Query(None),
    db: Session = Depends(get_db)
):
    return get_contingency_intransit_shipments(
        region=region,
        commodity=commodity,
        hormuz_dependent=hormuz_dependent,
        shipment_status=shipment_status,
        db=db
    )


def get_spr_buffer(as_of_date: datetime.date | None = None, commodity: str | None = None, db: Session = None) -> dict:
    query = db.query(models.SPRBuffer)

    if commodity:
        query = query.filter(models.SPRBuffer.commodity == commodity)

    if as_of_date:
        query = query.filter(models.SPRBuffer.date <= as_of_date).order_by(models.SPRBuffer.date.desc())
    else:
        query = query.order_by(models.SPRBuffer.date.desc())

    spr = query.first()

    if not spr:
        target_date = as_of_date or datetime.date(2026, 2, 10)
        return {
            "status": "insufficient_data",
            "lever_type": "spr_buffer",
            "as_of_date": target_date,
            "commodity": commodity,
            "reserve_days_cover": 0.0,
            "daily_consumption_rate": 0.0,
            "consumption_rate_unit": "MMT/day",
            "implied_reserve_volume": 0.0,
            "volume_unit": "MMT",
            "data_source": "estimated",
            "source_note": "No applicable SPR buffer record",
            "reason": "No applicable SPR buffer record"
        }

    days = float(spr.reserve_days_cover)
    rate = float(spr.daily_consumption_rate)
    implied_vol = round(days * rate, 4)

    comm_str = spr.commodity.value if (spr.commodity and hasattr(spr.commodity, "value")) else (str(spr.commodity) if spr.commodity else None)
    data_src_str = spr.data_source.value if hasattr(spr.data_source, "value") else str(spr.data_source)

    return {
        "status": "ok",
        "lever_type": "spr_buffer",
        "as_of_date": spr.date,
        "commodity": comm_str,
        "reserve_days_cover": days,
        "daily_consumption_rate": rate,
        "consumption_rate_unit": "MMT/day",
        "implied_reserve_volume": implied_vol,
        "volume_unit": "MMT",
        "data_source": data_src_str,
        "source_note": spr.source_note,
        "reason": None
    }


@app.get("/contingency/spr-buffer", response_model=SPRBufferResponseSchema)
def get_contingency_spr_buffer_endpoint(
    as_of_date: datetime.date | None = Query(None),
    commodity: str | None = Query(None),
    db: Session = Depends(get_db)
):
    return get_spr_buffer(as_of_date=as_of_date, commodity=commodity, db=db)


def evaluate_bilateral_data_readiness(arrangement: models.BilateralArrangement) -> dict:
    data_src_str = arrangement.data_source.value if hasattr(arrangement.data_source, "value") else str(arrangement.data_source)
    return {
        "lever_type": "bilateral_arrangement",
        "arrangement_id": arrangement.id,
        "id": arrangement.id,
        "country": arrangement.country,
        "agreement_type": arrangement.agreement_type,
        "max_volume": float(arrangement.max_volume),
        "volume_unit": "MMT",
        "activation_lead_time_days": arrangement.activation_lead_time_days,
        "activation_precedent_available": False,
        "activation_status": "not_evaluated",
        "availability_status": "insufficient_data",
        "blocking_reasons": ["No verified activation precedent is stored"],
        "warnings": ["Maximum volume and lead time do not prove legal or operational availability"],
        "data_source": data_src_str,
        "source_note": arrangement.source_note,
        "pitch_statement": None,
        "limitations": [
            "Activation precedent unverified.",
            "Maximum volume is a policy cap, not a guaranteed delivery contract."
        ],
        "policies": []
    }


@app.get("/contingency/bilateral-arrangements", response_model=BilateralEnvelopeSchema)
def get_contingency_bilateral_arrangements(db: Session = Depends(get_db)):
    bilaterals = db.query(models.BilateralArrangement).order_by(models.BilateralArrangement.id.asc()).all()
    res_list = [evaluate_bilateral_data_readiness(b) for b in bilaterals]
    return {
        "lever_type": "bilateral_arrangement",
        "count": len(res_list),
        "arrangements": res_list
    }


def get_contingency_supply_candidates(
    commodity: str | None = None,
    lever_type: str | None = None,
    route_id: int | None = None,
    include_unavailable: bool = False,
    db: Session = None
) -> dict:
    candidates = []

    filters_used = {}
    if commodity:
        filters_used["commodity"] = commodity
    if lever_type:
        filters_used["lever_type"] = lever_type
    if route_id is not None:
        filters_used["route_id"] = route_id
    if include_unavailable:
        filters_used["include_unavailable"] = include_unavailable

    target_comm = commodity.lower().strip() if commodity else None

    # 1. BYPASS PIPELINES
    if not lever_type or lever_type == "bypass_pipeline":
        pipes = db.query(models.BypassPipeline).options(
            joinedload(models.BypassPipeline.origin_port),
            joinedload(models.BypassPipeline.dest_port)
        ).order_by(models.BypassPipeline.id.asc()).all()

        for p in pipes:
            max_cap = float(p.max_capacity_bpd)
            curr_util = float(p.current_utilization_bpd)
            rem_cap = max(0.0, max_cap - curr_util)

            p_blocking = []
            p_warnings = []
            if max_cap <= 0 or curr_util < 0 or curr_util > max_cap:
                avail_stat = "invalid_data"
                eligibility = "unavailable"
                rem_cap = 0.0
                if curr_util > max_cap:
                    p_blocking.append("Current utilization exceeds maximum pipeline capacity")
                    p_warnings.append(f"Invalid utilization ({curr_util} BPD) exceeds max capacity ({max_cap} BPD)")
                else:
                    p_blocking.append("Invalid capacity parameters")
                    p_warnings.append("Pipeline capacity parameters are non-positive or negative")
            elif curr_util >= max_cap or abs(max_cap - curr_util) < 1e-4:
                rem_cap = 0.0
                avail_stat = "unavailable"
                eligibility = "unavailable"
                p_blocking.append("No remaining pipeline capacity")
            else:
                util_pct = (curr_util / max_cap) * 100.0
                avail_stat = "constrained" if util_pct > 80.0 else "available"
                eligibility = "available"

            onward_routes = []
            if p.dest_port_id:
                onward_routes = db.query(models.Route).options(
                    joinedload(models.Route.origin_port),
                    joinedload(models.Route.destination_port)
                ).filter(
                    models.Route.origin_port_id == p.dest_port_id
                ).order_by(models.Route.id.asc()).all()

            data_src_str = p.data_source.value if hasattr(p.data_source, "value") else str(p.data_source)

            if not onward_routes:
                if route_id is not None:
                    continue
                p_comm = "crude"
                if target_comm and p_comm != target_comm:
                    continue

                if avail_stat != "invalid_data":
                    avail_stat = "insufficient_data" if rem_cap > 0 else "unavailable"
                    eligibility = "insufficient_data" if rem_cap > 0 else "unavailable"

                warns = list(p_warnings)
                warns.append("No onward maritime route found departing export port")

                if not include_unavailable and eligibility == "unavailable":
                    continue

                candidates.append({
                    "lever_id": f"bypass_pipeline:{p.id}:unlinked",
                    "lever_type": "bypass_pipeline",
                    "source_record_id": p.id,
                    "route_id": None,
                    "shipment_id": None,
                    "commodity": p_comm,
                    "available_volume": rem_cap,
                    "volume_unit": "bpd",
                    "original_volume": rem_cap,
                    "original_volume_unit": "bpd",
                    "capacity_unit": "bpd",
                    "origin": {
                        "port_id": p.origin_port_id,
                        "port_name": p.origin_port.name if p.origin_port else None,
                        "country": p.origin_port.country if p.origin_port else None
                    },
                    "destination": {
                        "port_id": p.dest_port_id,
                        "port_name": p.dest_port.name if p.dest_port else None,
                        "country": p.dest_port.country if p.dest_port else None
                    },
                    "transit_days": float(p.transit_days_to_india),
                    "eta": None,
                    "supply_confidence": None,
                    "confidence_scale": "0-100",
                    "confidence_status": "unavailable",
                    "confidence_basis": None,
                    "confidence_source": None,
                    "last_evaluated_at": None,
                    "data_source": data_src_str,
                    "source_note": p.source_note,
                    "availability_status": avail_stat,
                    "eligibility_status": eligibility,
                    "last_resort": False,
                    "blocking_reasons": p_blocking,
                    "warnings": warns,
                    "data_completeness": "partial",
                    "data_freshness": "unknown",
                    "molecular_compatibility": {
                        "commodity": p_comm,
                        "crude_grade": None,
                        "api_gravity": None,
                        "sulfur_content": None,
                        "source_region": p.dest_port.country if p.dest_port else None,
                        "available_volume": rem_cap,
                        "volume_unit": "bpd",
                        "route_id": None,
                        "eta": None,
                        "supply_confidence": None,
                        "compatibility_status": "insufficient_data",
                        "notes": "No specific crude assay data available on pipeline record"
                    },
                    "basis_details": {
                        "max_capacity_bpd": max_cap,
                        "current_utilization_bpd": curr_util,
                        "remaining_capacity_bpd": rem_cap,
                        "pipeline_code": p.pipeline_code
                    }
                })
            else:
                for r in onward_routes:
                    r_comm = r.commodity.value if hasattr(r.commodity, "value") else str(r.commodity)
                    r_comm = r_comm.lower()

                    if target_comm and r_comm != target_comm:
                        continue

                    if route_id is not None and r.id != route_id:
                        continue

                    warns = list(p_warnings)
                    blks = list(p_blocking)

                    if not include_unavailable and eligibility == "unavailable":
                        continue

                    conf_info = resolve_route_confidence(r, db)
                    conf_val = conf_info["score"] if conf_info and conf_info.get("score") is not None else None
                    conf_stat = "available" if conf_val is not None else "unavailable"
                    conf_basis = conf_info.get("basis") if conf_info else None
                    conf_src = "Verified Supply Ledger" if conf_val is not None else None

                    total_transit = float(p.transit_days_to_india) + float(r.transit_days)

                    candidates.append({
                        "lever_id": f"bypass_pipeline:{p.id}:{r.id}",
                        "lever_type": "bypass_pipeline",
                        "source_record_id": p.id,
                        "route_id": r.id,
                        "shipment_id": None,
                        "commodity": r_comm,
                        "available_volume": rem_cap,
                        "volume_unit": "bpd",
                        "original_volume": rem_cap,
                        "original_volume_unit": "bpd",
                        "capacity_unit": "bpd",
                        "origin": {
                            "port_id": p.origin_port_id,
                            "port_name": p.origin_port.name if p.origin_port else None,
                            "country": p.origin_port.country if p.origin_port else None
                        },
                        "destination": {
                            "port_id": r.destination_port_id,
                            "port_name": r.destination_port.name if r.destination_port else None,
                            "country": r.destination_port.country if r.destination_port else None
                        },
                        "transit_days": round(total_transit, 2),
                        "eta": None,
                        "supply_confidence": conf_val,
                        "confidence_scale": "0-100",
                        "confidence_status": conf_stat,
                        "confidence_basis": conf_basis,
                        "confidence_source": conf_src,
                        "last_evaluated_at": None,
                        "data_source": data_src_str,
                        "source_note": p.source_note,
                        "availability_status": avail_stat,
                        "eligibility_status": eligibility,
                        "last_resort": False,
                        "blocking_reasons": blks,
                        "warnings": warns,
                        "data_completeness": "complete" if conf_val is not None else "partial",
                        "data_freshness": "unknown",
                        "molecular_compatibility": {
                            "commodity": r_comm,
                            "crude_grade": None,
                            "api_gravity": None,
                            "sulfur_content": None,
                            "source_region": p.dest_port.country if p.dest_port else None,
                            "available_volume": rem_cap,
                            "volume_unit": "bpd",
                            "route_id": r.id,
                            "eta": None,
                            "supply_confidence": conf_val,
                            "compatibility_status": "insufficient_data",
                            "notes": "No specific crude assay data available on pipeline record"
                        },
                        "basis_details": {
                            "pipeline_code": p.pipeline_code,
                            "pipeline_name": p.name,
                            "export_terminal_port_id": p.dest_port_id,
                            "onward_route_id": r.id,
                            "pipeline_transit_days": p.transit_days_to_india,
                            "onward_maritime_transit_days": r.transit_days,
                            "max_capacity_bpd": max_cap,
                            "current_utilization_bpd": curr_util,
                            "remaining_capacity_bpd": rem_cap
                        }
                    })

    # 2. IN-TRANSIT SHIPMENTS
    if not lever_type or lever_type == "intransit_shipment":
        intransits = db.query(models.InTransitShipment).options(
            joinedload(models.InTransitShipment.shipment).joinedload(models.Shipment.route).joinedload(models.Route.origin_port),
            joinedload(models.InTransitShipment.shipment).joinedload(models.Shipment.route).joinedload(models.Route.destination_port)
        ).order_by(models.InTransitShipment.id.asc()).all()

        for it in intransits:
            shp = it.shipment
            route = shp.route if shp else None

            r_id = route.id if route else None
            if route_id is not None and r_id != route_id:
                continue

            comm_str = route.commodity.value if (route and hasattr(route.commodity, "value")) else (it.commodity.value if hasattr(it.commodity, "value") else str(it.commodity))
            comm_str = comm_str.lower()

            if target_comm and comm_str != target_comm:
                continue

            warns = []
            blks = []
            avail_stat = "available"
            eligibility = "available"

            if not r_id:
                avail_stat = "insufficient_data"
                eligibility = "insufficient_data"
                blks.append("Missing authoritative route association")
                warns.append("Shipment missing authoritative route association")

            shp_stat = shp.status.value if (shp and hasattr(shp.status, "value")) else str(shp.status if shp else "in_transit")
            if shp_stat.lower() in ("cancelled", "canceled"):
                avail_stat = "unavailable"
                eligibility = "unavailable"
                blks.append("Shipment is cancelled")
                warns.append("Shipment is cancelled")
            elif shp_stat.lower() == "delivered":
                avail_stat = "unavailable"
                eligibility = "unavailable"
                blks.append("Shipment has already been delivered")
                warns.append("Arrived/delivered shipment cannot be deployed as in-transit contingency supply")

            vol_val = float(shp.volume if shp else it.volume)
            if vol_val <= 0:
                avail_stat = "invalid_data" if vol_val < 0 else "unavailable"
                eligibility = "unavailable"
                blks.append("Shipment volume is non-positive")
                warns.append(f"Shipment has non-positive volume: {vol_val}")

            if not include_unavailable and eligibility == "unavailable":
                continue

            eta_val = shp.eta if shp else it.eta
            transit_val = float(route.transit_days) if route else None

            conf_info = resolve_route_confidence(route, db) if route else None
            conf_val = conf_info["score"] if conf_info and conf_info.get("score") is not None else None
            conf_stat = "available" if conf_val is not None else "unavailable"
            conf_basis = conf_info.get("basis") if conf_info else None
            conf_src = "Verified Supply Ledger" if conf_val is not None else None

            data_src_str = it.data_source.value if hasattr(it.data_source, "value") else str(it.data_source)

            orig_port_id = route.origin_port_id if route else None
            orig_port_name = route.origin_port.name if (route and route.origin_port) else None
            orig_country = route.origin_port.country if (route and route.origin_port) else (it.origin_region if it.origin_region else None)

            dest_port_id = route.destination_port_id if route else None
            dest_port_name = route.destination_port.name if (route and route.destination_port) else None
            dest_country = route.destination_port.country if (route and route.destination_port) else None

            candidates.append({
                "lever_id": f"intransit_shipment:{it.id}",
                "lever_type": "intransit_shipment",
                "source_record_id": it.id,
                "route_id": r_id,
                "shipment_id": it.shipment_id,
                "commodity": comm_str,
                "available_volume": vol_val,
                "volume_unit": "MMT",
                "original_volume": vol_val,
                "original_volume_unit": "MMT",
                "capacity_unit": None,
                "origin": {
                    "port_id": orig_port_id,
                    "port_name": orig_port_name,
                    "country": orig_country
                },
                "destination": {
                    "port_id": dest_port_id,
                    "port_name": dest_port_name,
                    "country": dest_country
                },
                "transit_days": transit_val,
                "eta": eta_val,
                "supply_confidence": conf_val,
                "confidence_scale": "0-100",
                "confidence_status": conf_stat,
                "confidence_basis": conf_basis,
                "confidence_source": conf_src,
                "last_evaluated_at": None,
                "data_source": data_src_str,
                "source_note": it.source_note,
                "availability_status": avail_stat,
                "eligibility_status": eligibility,
                "last_resort": False,
                "blocking_reasons": blks,
                "warnings": warns,
                "data_completeness": "complete" if (r_id and conf_val is not None) else "partial",
                "data_freshness": "unknown",
                "molecular_compatibility": {
                    "commodity": comm_str,
                    "crude_grade": None,
                    "api_gravity": None,
                    "sulfur_content": None,
                    "source_region": it.origin_region or orig_country,
                    "available_volume": vol_val,
                    "volume_unit": "MMT",
                    "route_id": r_id,
                    "eta": eta_val,
                    "supply_confidence": conf_val,
                    "compatibility_status": "insufficient_data",
                    "notes": "No specific crude assay data available on in-transit shipment record"
                },
                "basis_details": {
                    "shipment_id": it.shipment_id,
                    "origin_region": it.origin_region,
                    "hormuz_dependent": it.hormuz_dependent,
                    "shipment_status": shp_stat
                }
            })

    # 3. DARK FLEET SUPPLY
    if not lever_type or lever_type == "dark_fleet_supply":
        dfs = db.query(models.DarkFleetSupply).options(
            joinedload(models.DarkFleetSupply.corridor),
            joinedload(models.DarkFleetSupply.confidence_score)
        ).order_by(models.DarkFleetSupply.id.asc()).all()

        for df in dfs:
            df_comm = df.commodity.lower()
            if target_comm and df_comm != target_comm:
                continue

            corridor_links = db.query(models.CorridorChokepoint).filter(
                models.CorridorChokepoint.corridor_id == df.corridor_id
            ).all()
            chokepoint_ids = [cl.chokepoint_id for cl in corridor_links]

            r_match = None
            if chokepoint_ids:
                r_match = db.query(models.Route).options(
                    joinedload(models.Route.origin_port),
                    joinedload(models.Route.destination_port)
                ).filter(
                    models.Route.chokepoint_id.in_(chokepoint_ids)
                ).first()

            r_id = r_match.id if r_match else None
            if route_id is not None and r_id != route_id:
                continue

            warns = ["Unverified dark-fleet shadow supply candidate."]
            blks = ["Supply originates from dark-fleet shadow inventory"]
            avail_stat = "last_resort_only"
            eligibility = "available" if r_id else "insufficient_data"

            if not r_id:
                blks.append("No verified route for dark fleet corridor")
                warns.append("No verified route for dark fleet corridor")

            if not include_unavailable and eligibility == "unavailable":
                continue

            cs = df.confidence_score
            conf_val = int(cs.score) if cs and cs.score is not None else None
            conf_stat = "partial" if conf_val is not None else "unavailable"
            conf_basis = None
            if cs and cs.basis:
                try:
                    conf_basis = json.loads(cs.basis) if isinstance(cs.basis, str) else cs.basis
                except Exception:
                    conf_basis = {"raw": cs.basis}

            conf_src = "Dark Fleet Detection Engine" if cs else None
            last_eval = cs.computed_at if cs else df.computed_at

            vol_val = float(df.estimated_volume)
            if vol_val <= 0:
                avail_stat = "invalid_data"
                eligibility = "unavailable"
                blks.append("Dark fleet volume estimate is non-positive")
                warns.append(f"Non-positive dark fleet volume: {vol_val}")

            orig_port_id = r_match.origin_port_id if r_match else None
            orig_port_name = r_match.origin_port.name if (r_match and r_match.origin_port) else None
            orig_country = r_match.origin_port.country if (r_match and r_match.origin_port) else None

            dest_port_id = r_match.destination_port_id if r_match else None
            dest_port_name = r_match.destination_port.name if (r_match and r_match.destination_port) else None
            dest_country = r_match.destination_port.country if (r_match and r_match.destination_port) else None
            transit_val = float(r_match.transit_days) if r_match else None

            candidates.append({
                "lever_id": f"dark_fleet_supply:{df.id}",
                "lever_type": "dark_fleet_supply",
                "source_record_id": df.id,
                "route_id": r_id,
                "shipment_id": None,
                "commodity": df_comm,
                "available_volume": vol_val,
                "volume_unit": "MMT",
                "original_volume": vol_val,
                "original_volume_unit": "MMT",
                "capacity_unit": None,
                "origin": {
                    "port_id": orig_port_id,
                    "port_name": orig_port_name,
                    "country": orig_country
                },
                "destination": {
                    "port_id": dest_port_id,
                    "port_name": dest_port_name,
                    "country": dest_country
                },
                "transit_days": transit_val,
                "eta": None,
                "supply_confidence": conf_val,
                "confidence_scale": "0-100",
                "confidence_status": conf_stat,
                "confidence_basis": conf_basis,
                "confidence_source": conf_src,
                "last_evaluated_at": last_eval,
                "data_source": df.data_source,
                "source_note": f"Dark fleet shadow supply estimate for corridor {df.corridor.name if df.corridor else df.corridor_id}.",
                "availability_status": avail_stat,
                "eligibility_status": eligibility,
                "last_resort": True,
                "blocking_reasons": blks,
                "warnings": warns,
                "data_completeness": "partial",
                "data_freshness": "current" if last_eval else "unknown",
                "molecular_compatibility": {
                    "commodity": df_comm,
                    "crude_grade": None,
                    "api_gravity": None,
                    "sulfur_content": None,
                    "source_region": df.corridor.name if df.corridor else None,
                    "available_volume": vol_val,
                    "volume_unit": "MMT",
                    "route_id": r_id,
                    "eta": None,
                    "supply_confidence": conf_val,
                    "compatibility_status": "insufficient_data",
                    "notes": "No specific crude assay data available on dark fleet supply record"
                },
                "basis_details": {
                    "corridor_id": df.corridor_id,
                    "corridor_name": df.corridor.name if df.corridor else None,
                    "confidence_score_id": df.confidence_score_id,
                    "computed_at": df.computed_at.isoformat() if df.computed_at else None
                }
            })

    # 4. BILATERAL ARRANGEMENTS
    if not lever_type or lever_type == "bilateral_arrangement":
        bilaterals = db.query(models.BilateralArrangement).order_by(models.BilateralArrangement.id.asc()).all()

        for b in bilaterals:
            if route_id is not None:
                continue

            b_comm = "crude"
            if target_comm and b_comm != target_comm:
                continue

            warns = ["Bilateral arrangement has no concrete delivery route", "Maximum volume and lead time do not prove legal or operational availability"]
            blks = ["No verified activation precedent is stored"]
            avail_stat = "insufficient_data"
            eligibility = "insufficient_data"

            if not include_unavailable and eligibility == "unavailable":
                continue

            data_src_str = b.data_source.value if hasattr(b.data_source, "value") else str(b.data_source)
            vol_val = float(b.max_volume)

            candidates.append({
                "lever_id": f"bilateral_arrangement:{b.id}",
                "lever_type": "bilateral_arrangement",
                "source_record_id": b.id,
                "route_id": None,
                "shipment_id": None,
                "commodity": b_comm,
                "available_volume": vol_val,
                "volume_unit": "MMT",
                "original_volume": vol_val,
                "original_volume_unit": "MMT",
                "capacity_unit": None,
                "origin": {
                    "port_id": None,
                    "port_name": None,
                    "country": b.country
                },
                "destination": {
                    "port_id": None,
                    "port_name": None,
                    "country": "India"
                },
                "transit_days": float(b.activation_lead_time_days),
                "eta": None,
                "supply_confidence": None,
                "confidence_scale": "0-100",
                "confidence_status": "unavailable",
                "confidence_basis": None,
                "confidence_source": None,
                "last_evaluated_at": None,
                "data_source": data_src_str,
                "source_note": b.source_note,
                "availability_status": avail_stat,
                "eligibility_status": eligibility,
                "last_resort": False,
                "blocking_reasons": blks,
                "warnings": warns,
                "data_completeness": "insufficient",
                "data_freshness": "unknown",
                "molecular_compatibility": {
                    "commodity": b_comm,
                    "crude_grade": None,
                    "api_gravity": None,
                    "sulfur_content": None,
                    "source_region": b.country,
                    "available_volume": vol_val,
                    "volume_unit": "MMT",
                    "route_id": None,
                    "eta": None,
                    "supply_confidence": None,
                    "compatibility_status": "insufficient_data",
                    "notes": "No specific crude assay data available on bilateral arrangement record"
                },
                "basis_details": {
                    "country": b.country,
                    "agreement_type": b.agreement_type,
                    "activation_lead_time_days": b.activation_lead_time_days,
                    "activation_precedent_available": False
                }
            })

    def sort_key(c):
        lt = c["lever_type"]
        eta = c.get("eta")
        td = c.get("transit_days")
        if eta is not None:
            time_val = str(eta)
        elif td is not None:
            time_val = f"{td:09.2f}"
        else:
            time_val = "999999999"
        src_id = c["source_record_id"]
        return (lt, time_val, src_id)

    sorted_candidates = sorted(candidates, key=sort_key)

    # Calculate Corridor Summary Metrics
    c_tot = len(sorted_candidates)
    c_ver = sum(1 for c in sorted_candidates if c["confidence_status"] == "available" and not c["last_resort"])
    c_part = sum(1 for c in sorted_candidates if c["confidence_status"] == "partial" or c["last_resort"])
    c_unver = sum(1 for c in sorted_candidates if c["confidence_status"] == "unavailable" and not c["last_resort"])

    c_avail = sum(1 for c in sorted_candidates if c["availability_status"] == "available")
    c_constr = sum(1 for c in sorted_candidates if c["availability_status"] == "constrained")
    c_unavail = sum(1 for c in sorted_candidates if c["availability_status"] in ("unavailable", "invalid_data"))
    c_lr = sum(1 for c in sorted_candidates if c["last_resort"] or c["availability_status"] == "last_resort_only")

    summary_warns = []
    if c_ver == 0 and c_lr > 0:
        corr_stat = "last_resort_only"
        summary_warns.append("Only last-resort dark-fleet supply is represented for this corridor")
    elif c_avail > 0:
        corr_stat = "verified_options_available"
    elif c_constr > 0:
        corr_stat = "constrained_options_only"
    elif c_tot == 0:
        corr_stat = "insufficient_data"
    else:
        corr_stat = "no_available_options"

    summary_obj = {
        "candidate_count": c_tot,
        "verified_candidate_count": c_ver,
        "partial_confidence_candidate_count": c_part,
        "unverified_candidate_count": c_unver,
        "available_candidate_count": c_avail,
        "constrained_candidate_count": c_constr,
        "unavailable_candidate_count": c_unavail,
        "last_resort_candidate_count": c_lr,
        "corridor_status": corr_stat,
        "warnings": summary_warns
    }

    return {
        "count": len(sorted_candidates),
        "filters": filters_used,
        "summary": summary_obj,
        "candidates": sorted_candidates
    }


@app.get("/contingency/candidates", response_model=ContingencySupplyCandidatesEnvelopeSchema)
def get_contingency_candidates_endpoint(
    commodity: str | None = Query(None),
    lever_type: str | None = Query(None),
    route_id: int | None = Query(None),
    include_unavailable: bool = Query(False),
    db: Session = Depends(get_db)
):
    return get_contingency_supply_candidates(
        commodity=commodity,
        lever_type=lever_type,
        route_id=route_id,
        include_unavailable=include_unavailable,
        db=db
    )


@app.get("/contingency/data-health", response_model=DataHealthResponseSchema)
def get_contingency_data_health(db: Session = Depends(get_db)):
    issues = []

    pipes = db.query(models.BypassPipeline).all()
    p_valid = 0
    p_invalid = 0
    p_zero = 0
    for p in pipes:
        if p.max_capacity_bpd <= 0 or p.current_utilization_bpd < 0 or p.current_utilization_bpd > p.max_capacity_bpd:
            p_invalid += 1
            issues.append({
                "lever_type": "bypass_pipeline",
                "lever_id": f"bypass_pipeline:{p.id}",
                "severity": "error",
                "code": "invalid_utilization",
                "message": f"Pipeline {p.pipeline_code} utilization ({p.current_utilization_bpd} BPD) exceeds max capacity ({p.max_capacity_bpd} BPD)"
            })
        elif p.max_capacity_bpd - p.current_utilization_bpd <= 0:
            p_zero += 1
            issues.append({
                "lever_type": "bypass_pipeline",
                "lever_id": f"bypass_pipeline:{p.id}",
                "severity": "warning",
                "code": "zero_capacity",
                "message": f"Pipeline {p.pipeline_code} has zero remaining capacity"
            })
        else:
            p_valid += 1

    intransits = db.query(models.InTransitShipment).all()
    it_valid = 0
    it_issues = 0
    for it in intransits:
        shp = it.shipment
        if not shp:
            it_issues += 1
            issues.append({
                "lever_type": "intransit_shipment",
                "lever_id": f"intransit_shipment:{it.id}",
                "severity": "error",
                "code": "missing_shipment",
                "message": f"In-transit record {it.id} references non-existent shipment_id {it.shipment_id}"
            })
        elif not shp.route_id:
            it_issues += 1
            issues.append({
                "lever_type": "intransit_shipment",
                "lever_id": f"intransit_shipment:{it.id}",
                "severity": "warning",
                "code": "missing_route",
                "message": f"Shipment {shp.id} is missing an authoritative route_id"
            })
        elif shp.status == models.ShipmentStatus.CANCELLED or shp.status == "cancelled":
            it_issues += 1
            issues.append({
                "lever_type": "intransit_shipment",
                "lever_id": f"intransit_shipment:{it.id}",
                "severity": "warning",
                "code": "cancelled_shipment",
                "message": f"Shipment {shp.id} status is cancelled"
            })
        else:
            it_valid += 1

    bilaterals = db.query(models.BilateralArrangement).all()
    b_count = len(bilaterals)
    for b in bilaterals:
        issues.append({
            "lever_type": "bilateral_arrangement",
            "lever_id": f"bilateral_arrangement:{b.id}",
            "severity": "warning",
            "code": "no_precedent",
            "message": f"Bilateral arrangement with {b.country} has no verified activation precedent"
        })

    dfs = db.query(models.DarkFleetSupply).all()
    df_count = len(dfs)

    status = "healthy"
    if any(i["severity"] == "error" for i in issues):
        status = "invalid"
    elif any(i["severity"] == "warning" for i in issues):
        status = "degraded"

    return {
        "status": status,
        "checked_at": datetime.datetime.utcnow(),
        "summary": {
            "pipelines": {"total": len(pipes), "valid": p_valid, "invalid": p_invalid, "zero_capacity": p_zero},
            "intransit_shipments": {"total": len(intransits), "valid": it_valid, "issues": it_issues},
            "bilateral_arrangements": {"total": b_count},
            "dark_fleet_supply": {"total": df_count}
        },
        "issues": issues
    }


# --- RESERVE DRAWDOWN & PRICE STABILIZATION ADVISOR ENDPOINTS ---

from app.reserve_advisor import (
    OFFICIAL_SOURCES_METADATA,
    resolve_reserve_snapshot,
    resolve_daily_demand_profile,
    resolve_sector_demand_profile,
    calculate_drawdown_scenarios,
    calculate_import_cost_impact,
    calculate_price_stabilization,
    generate_rag_briefing,
    get_provenance_data,
    compute_multi_fuel_price_optimization,
)
from app.schemas import (
    SourceMetadataSchema,
    ReserveSnapshotEnvelopeSchema,
    ReservePolicyAnalyzeRequestSchema,
    ReservePolicyAnalyzeResponseSchema,
    DrawdownScenarioResponseSchema,
    FuelPriceOptimizationRequestSchema,
    FuelPriceOptimizationResponseSchema,
)

@app.get("/reserve-policy/sources", response_model=list[SourceMetadataSchema])
def get_reserve_policy_sources():
    """
    Returns official or approved metadata sources for PPAC and ISPRL.
    """
    return OFFICIAL_SOURCES_METADATA

@app.get("/reserve-policy/current-snapshot", response_model=ReserveSnapshotEnvelopeSchema)
def get_reserve_current_snapshot(commodity: str = "crude_oil", db: Session = Depends(get_db)):
    """
    Returns authoritative and effective reserve snapshots for the specified commodity.
    """
    res = resolve_reserve_snapshot(commodity, None, db)
    return res

@app.post("/reserve-policy/analyze", response_model=ReservePolicyAnalyzeResponseSchema)
def analyze_reserve_policy(
    req: ReservePolicyAnalyzeRequestSchema,
    db: Session = Depends(get_db)
):
    """
    Performs full deterministic analysis of strategic reserve drawdown and retail price stabilization.
    """
    # 1. Resolve reserve snapshot
    override_dict = req.reserve_override.model_dump() if req.reserve_override else None
    snapshot_res = resolve_reserve_snapshot(req.commodity, override_dict, db)
    effective_snapshot = snapshot_res["effective_snapshot"]
    
    # 2. Resolve demand snapshot
    demand_snapshot = resolve_daily_demand_profile(req.commodity)
    
    # 3. Resolve cost impact
    cost_impact = calculate_import_cost_impact(req.route_scenario_id, db)
    
    # Calculate average incoming supply based on active shipments if available,
    # or use standard baseline defaults: Crude (0.04 MMT/day), LPG (0.05 MMT/day), LNG (0.04 MMT/day)
    # We will compute confirmed incoming supply per day from intransit shipments.
    # Count only non-cancelled, non-delivered shipments for the requested commodity
    # and divide total volume by their average transit days to estimate daily supply rate.
    comm_enum = None
    comm_normalized = req.commodity.lower()
    if comm_normalized in ("crude_oil", "crude"):
        comm_enum = RouteCommodity.CRUDE
    elif comm_normalized == "lng":
        comm_enum = RouteCommodity.LNG
    elif comm_normalized == "lpg":
        comm_enum = RouteCommodity.LPG
        
    incoming_rate = 0.0
    if comm_enum:
        active_shipments = db.query(models.Shipment).join(models.Route).filter(
            models.Route.commodity == comm_enum,
            models.Shipment.status == ShipmentStatus.IN_TRANSIT
        ).all()
        total_vol = sum(s.volume for s in active_shipments)
        if active_shipments:
            # simple daily rate based on typical 7-day average transit
            incoming_rate = (total_vol / 1_000_000.0) / 7.0 # MMT/day
        else:
            # Fallbacks
            incoming_rate = 0.04 if comm_enum == RouteCommodity.CRUDE else 0.05
            
    # 4. Generate drawdown scenarios
    drawdown_scenarios = []
    usable_stock = effective_snapshot.get("usable_stock") or 0.0
    
    # default configurations
    for profile in req.policy_profiles:
        scenario = calculate_drawdown_scenarios(
            usable_reserve=usable_stock,
            commodity_str=req.commodity,
            incoming_supply=incoming_rate,
            route_delay_days=req.disruption_days,
            policy_profile=profile
        )
        drawdown_scenarios.append(scenario)
        
    # 5. Run price stabilization scenario
    policy_inputs = {
        "consumer_pass_through_pct": req.consumer_pass_through_pct,
        "central_support_pct": req.central_support_pct,
        "state_support_pct": req.state_support_pct,
        "omc_absorption_pct": req.omc_absorption_pct,
        "other_support_pct": req.other_support_pct,
    }
    
    price_scenarios = calculate_price_stabilization(
        cost_impact["incremental_cost_per_unit"],
        req.maximum_retail_increase_per_litre,
        policy_inputs
    )
    
    # 6. Generate AI briefing
    ai_briefing = generate_rag_briefing(
        effective_snapshot,
        demand_snapshot,
        cost_impact,
        drawdown_scenarios,
        price_scenarios,
        snapshot_res["override_applied"]
    )
    
    # 7. Provenance data
    provenance = get_provenance_data(
        effective_snapshot,
        demand_snapshot,
        cost_impact,
        drawdown_scenarios
    )
    
    warnings = list(effective_snapshot.get("warnings", [])) + list(cost_impact.get("warnings", []))
    
    return {
        "reserve_snapshot": snapshot_res,
        "demand_snapshot": demand_snapshot,
        "route_cost_impact": cost_impact,
        "drawdown_scenarios": drawdown_scenarios,
        "price_stabilization_scenarios": price_scenarios,
        "ai_briefing": ai_briefing,
        "provenance": provenance,
        "warnings": warnings
    }

@app.post("/reserve-policy/compare-scenarios", response_model=list[DrawdownScenarioResponseSchema])
def compare_reserve_scenarios(
    req: ReservePolicyAnalyzeRequestSchema,
    db: Session = Depends(get_db)
):
    """
    Compares the requested drawdown scenarios and profiles side-by-side.
    """
    override_dict = req.reserve_override.model_dump() if req.reserve_override else None
    snapshot_res = resolve_reserve_snapshot(req.commodity, override_dict, db)
    effective_snapshot = snapshot_res["effective_snapshot"]
    usable_stock = effective_snapshot.get("usable_stock") or 0.0
    
    # Fallback incoming supply rate
    comm_normalized = req.commodity.lower()
    incoming_rate = 0.04
    if comm_normalized == "lpg":
        incoming_rate = 0.05
        
    drawdown_scenarios = []
    for profile in req.policy_profiles:
        scenario = calculate_drawdown_scenarios(
            usable_reserve=usable_stock,
            commodity_str=req.commodity,
            incoming_supply=incoming_rate,
            route_delay_days=req.disruption_days,
            policy_profile=profile
        )
        drawdown_scenarios.append(scenario)
        
    return drawdown_scenarios


# --- LIVE RESERVE CONTROL LOOP ENDPOINTS ---

from fastapi import Request
from fastapi.responses import StreamingResponse
from app.live_control_loop import (
    LiveStateStore,
    resolve_shipment_vessel_identity,
    calculate_route_progress,
    calculate_live_eta,
    calculate_shipment_vulnerability,
    recalculate_live_reserve_plan,
    generate_live_briefing_explanation,
)
from app.schemas import (
    LiveControlLoopHealthSchema,
    LiveReservePlanSchema,
    ControlLoopAlertSchema,
    LiveExplainResponseSchema,
)

@app.get("/live-reserve/status", response_model=LiveControlLoopHealthSchema)
def get_live_reserve_status(db: Session = Depends(get_db)):
    """
    Exposes operational health of the live reserve control loop.
    """
    store = LiveStateStore()
    shipments = db.query(models.Shipment).filter(models.Shipment.status == ShipmentStatus.IN_TRANSIT).all()
    
    fresh_count = 0
    stale_count = 0
    for s in shipments:
        ident = resolve_shipment_vessel_identity(s, db)
        imo = ident.get("imo")
        if imo and imo in store.vessel_states:
            state = store.vessel_states[imo]
            if state["position_age_minutes"] < 60.0:
                fresh_count += 1
            else:
                stale_count += 1
        else:
            stale_count += 1
            
    active_alerts = len([a for a in store.alerts if not a.get("acknowledged")])
    plan_ver = store.active_plans[-1]["plan_version"] if store.active_plans else 0
    
    return {
        "control_loop_status": store.loop_status,
        "provider_status": store.provider_status,
        "last_message_at": store.last_message_at,
        "last_recalculation_at": store.last_recalc_at,
        "tracked_shipments": len(shipments),
        "fresh_positions": fresh_count,
        "stale_positions": stale_count,
        "active_alerts": active_alerts,
        "current_plan_version": plan_ver
    }

@app.get("/live-reserve/shipments")
def get_live_reserve_shipments(db: Session = Depends(get_db)):
    """
    Exposes all active monitored shipments and their vessel identity mapping states.
    """
    shipments = db.query(models.Shipment).filter(models.Shipment.status == ShipmentStatus.IN_TRANSIT).all()
    results = []
    
    for s in shipments:
        ident = resolve_shipment_vessel_identity(s, db)
        results.append(ident)
        
    return {
        "active_shipment_count": len(shipments),
        "matched_vessel_count": len([r for r in results if r["match_status"] == "matched"]),
        "unmatched_vessel_count": len([r for r in results if r["match_status"] == "unmatched"]),
        "shipments": results
    }

@app.get("/live-reserve/shipments/{shipment_id}")
def get_live_reserve_shipment_detail(shipment_id: int, db: Session = Depends(get_db)):
    """
    Returns specific live tracking progress, ETA updates, and vulnerability risk index for a shipment.
    """
    shipment = db.query(models.Shipment).filter(models.Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
        
    ident = resolve_shipment_vessel_identity(shipment, db)
    imo = ident.get("imo")
    
    store = LiveStateStore()
    v_state = store.vessel_states.get(imo)
    
    if not v_state:
        # Fallback default or uninitialized live state
        v_state = {
            "shipment_id": shipment.id,
            "imo": imo or "UNKNOWN",
            "latitude": 10.0,
            "longitude": 68.0,
            "speed_knots": 14.5,
            "position_timestamp": datetime.datetime.utcnow().isoformat(),
            "received_at": datetime.datetime.utcnow().isoformat(),
            "provider": "simulation",
            "source_type": "simulated",
            "position_age_minutes": 120.0,
            "freshness_status": "stale",
            "warnings": ["No active live positional coordinates recorded for this vessel"]
        }
        
    route = shipment.route
    r_prog = calculate_route_progress(v_state["latitude"], v_state["longitude"], route, db)
    eta_data = calculate_live_eta(shipment, v_state, r_prog)
    vuln = calculate_shipment_vulnerability(v_state, r_prog, eta_data)
    
    return {
        "shipment_id": shipment.id,
        "vessel_identity": ident,
        "vessel_state": v_state,
        "route_progress": r_prog,
        "eta_data": eta_data,
        "vulnerability": vuln
    }

@app.get("/live-reserve/plan/current", response_model=LiveReservePlanSchema)
def get_current_live_reserve_plan(db: Session = Depends(get_db)):
    """
    Returns the latest versioned live reserve recalculation plan.
    """
    store = LiveStateStore()
    if not store.active_plans:
        # Generate initial baseline version 1 plan
        recalculate_live_reserve_plan(1, db)
    return store.active_plans[-1]

@app.get("/live-reserve/plans", response_model=list[LiveReservePlanSchema])
def get_live_reserve_plans(db: Session = Depends(get_db)):
    """
    Lists all past and current versioned plans generated by the loop.
    """
    store = LiveStateStore()
    if not store.active_plans:
        recalculate_live_reserve_plan(1, db)
    return store.active_plans

@app.get("/live-reserve/alerts", response_model=list[ControlLoopAlertSchema])
def get_live_reserve_alerts():
    """
    Returns all registered warnings or critical disruption alerts.
    """
    store = LiveStateStore()
    return store.alerts

@app.post("/live-reserve/recalculate", response_model=LiveReservePlanSchema)
def post_live_reserve_recalculate(db: Session = Depends(get_db)):
    """
    Forces recalculation of the risk-adjusted plan based on latest vessel states.
    """
    store = LiveStateStore()
    plan = recalculate_live_reserve_plan(1, db)
    store.last_recalc_at = datetime.datetime.utcnow().isoformat()
    return plan

@app.post("/live-reserve/scenarios/{scenario_id}/start")
def start_live_scenario(scenario_id: int):
    store = LiveStateStore()
    store.loop_status = "running"
    return {"status": "ok", "message": f"Scenario {scenario_id} monitoring started"}

@app.post("/live-reserve/scenarios/{scenario_id}/pause")
def pause_live_scenario(scenario_id: int):
    store = LiveStateStore()
    store.loop_status = "paused"
    return {"status": "ok", "message": f"Scenario {scenario_id} monitoring paused"}

@app.post("/live-reserve/scenarios/{scenario_id}/resume")
def resume_live_scenario(scenario_id: int):
    store = LiveStateStore()
    store.loop_status = "running"
    return {"status": "ok", "message": f"Scenario {scenario_id} monitoring resumed"}

@app.post("/live-reserve/scenarios/{scenario_id}/stop")
def stop_live_scenario(scenario_id: int):
    store = LiveStateStore()
    store.loop_status = "stopped"
    return {"status": "ok", "message": f"Scenario {scenario_id} monitoring stopped"}

@app.post("/live-reserve/replay/start")
def start_simulation_replay(db: Session = Depends(get_db)):
    """
    Initializes simulated AIS tracks for active vessels to run demonstrations.
    """
    store = LiveStateStore()
    store.reset()
    store.provider_status = "simulation"
    
    # Pre-populate vessel states with initial coordinates to simulate live tracking
    shipments = db.query(models.Shipment).filter(models.Shipment.status == ShipmentStatus.IN_TRANSIT).all()
    
    now_str = datetime.datetime.utcnow().isoformat()
    for s in shipments:
        ident = resolve_shipment_vessel_identity(s, db)
        imo = ident.get("imo")
        if imo:
            # Seed state coordinates near the Arabian Sea
            store.vessel_states[imo] = {
                "shipment_id": s.id,
                "vessel_id": s.vessel_id,
                "imo": imo,
                "mmsi": ident.get("mmsi") or "MOCK-MMSI",
                "latitude": 12.0,
                "longitude": 65.0,
                "speed_knots": 14.5,
                "course_degrees": 90.0,
                "heading_degrees": 90.0,
                "navigation_status": "under_way",
                "reported_destination": "INSKK",
                "position_timestamp": now_str,
                "received_at": now_str,
                "provider": "simulation",
                "source_type": "simulated",
                "position_age_minutes": 0.0,
                "freshness_status": "current",
                "warnings": []
            }
            
            # Broadcast position update to stream listeners
            store.broadcast("vessel_position_updated", store.vessel_states[imo])
            
    # Force initial plan recalculation
    recalculate_live_reserve_plan(1, db)
    return {"status": "ok", "message": "Simulation replay started with loaded mock coordinates"}

@app.post("/live-reserve/explain", response_model=LiveExplainResponseSchema)
def post_live_explain(db: Session = Depends(get_db)):
    """
    Generates AI Briefing explanation detailing recent plan versions and changes.
    """
    store = LiveStateStore()
    if not store.active_plans:
        recalculate_live_reserve_plan(1, db)
        
    current = store.active_plans[-1]
    previous = store.active_plans[-2] if len(store.active_plans) > 1 else None
    
    return generate_live_briefing_explanation(current, previous)

@app.get("/live-reserve/stream")
def get_live_reserve_stream(request: Request):
    """
    Server-Sent Events (SSE) event stream endpoint publishing plan and alert updates.
    """
    async def event_generator():
        store = LiveStateStore()
        q = asyncio.Queue()
        store.event_listeners.add(q)
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=2.0)
                    yield f"event: {msg['event']}\ndata: {json.dumps(msg['data'])}\n\n"
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            store.event_listeners.remove(q)
            
    return StreamingResponse(event_generator(), media_type="text/event-stream")


# --- ADAPTIVE ROLLING-HORIZON RESERVE OPTIMIZER ENDPOINTS ---

from app.adaptive_rolling_optimizer import (
    OptimizerPlanStore,
    solve_rolling_horizon_drawdown_plan,
    generate_optimizer_explanation,
    SECTOR_PROFILES,
)
from app.schemas import (
    OptimizationResultSchema,
    OptimizationExplanationSchema,
    ProfileComparisonResponseSchema,
)

@app.get("/reserve-optimizer/status")
def get_reserve_optimizer_status(db: Session = Depends(get_db)):
    """
    Returns current health, solver capability, and last execution metadata of the optimizer.
    """
    store = OptimizerPlanStore()
    last_plan = store.plans[-1] if store.plans else None
    
    return {
        "optimizer_status": "ready",
        "solver_name": "Lexicographic Multi-Horizon Linear Solver",
        "last_optimization_at": last_plan["generated_at"] if last_plan else None,
        "active_plan_version": last_plan["plan_version"] if last_plan else 0,
        "active_plans_count": len(store.plans)
    }

@app.get("/reserve-optimizer/inputs/current")
def get_reserve_optimizer_current_inputs(db: Session = Depends(get_db)):
    """
    Exposes active inputs, sector profiles, and baseline reserves consumed by the optimizer.
    """
    crude_res = db.query(models.CommodityReserve).filter(
        models.CommodityReserve.commodity == RouteCommodity.CRUDE
    ).first()
    
    current_reserve = crude_res.current_reserve_volume if crude_res else 5.33
    daily_demand = crude_res.daily_consumption_rate if crude_res else 0.0592
    
    return {
        "commodity": "crude_oil",
        "current_reserve_volume_mmt": current_reserve,
        "daily_consumption_rate_mmt": daily_demand,
        "minimum_reserve_floor_mmt": 1.50,
        "maximum_daily_drawdown_limit_mmt": 0.12,
        "sector_profiles": SECTOR_PROFILES,
        "default_planning_mode": "expected",
        "default_policy_mode": "balanced"
    }

@app.post("/reserve-optimizer/optimize", response_model=OptimizationResultSchema)
def post_reserve_optimizer_optimize(
    horizon_days: int = Query(30, ge=1, le=90),
    policy_mode: str = Query("balanced"),
    planning_mode: str = Query("expected"),
    last_resort_permitted: bool = Query(False),
    custom_reserve_floor: float = Query(None),
    custom_daily_limit: float = Query(None),
    db: Session = Depends(get_db)
):
    """
    Triggers an optimized rolling-horizon drawdown plan calculation.
    """
    plan = solve_rolling_horizon_drawdown_plan(
        db=db,
        horizon_days=horizon_days,
        policy_mode=policy_mode,
        planning_mode=planning_mode,
        last_resort_permitted=last_resort_permitted,
        custom_reserve_floor=custom_reserve_floor,
        custom_daily_limit=custom_daily_limit
    )
    return plan

@app.get("/reserve-optimizer/plans/current", response_model=OptimizationResultSchema)
def get_reserve_optimizer_current_plan(db: Session = Depends(get_db)):
    """
    Returns the latest versioned advisory drawdown plan.
    """
    store = OptimizerPlanStore()
    if not store.plans:
        solve_rolling_horizon_drawdown_plan(db)
    return store.plans[-1]

@app.get("/reserve-optimizer/plans/{plan_id}", response_model=OptimizationResultSchema)
def get_reserve_optimizer_plan_by_id(plan_id: str):
    """
    Retrieves a specific plan version by ID.
    """
    store = OptimizerPlanStore()
    for p in store.plans:
        if p["plan_id"] == plan_id:
            return p
    raise HTTPException(status_code=404, detail="Plan ID not found")

@app.get("/reserve-optimizer/plans/{plan_id}/explanation", response_model=OptimizationExplanationSchema)
def get_reserve_optimizer_explanation(plan_id: str):
    """
    Returns AI Briefing explanation detailing why the plan was generated and binding constraints.
    """
    store = OptimizerPlanStore()
    target = None
    for p in store.plans:
        if p["plan_id"] == plan_id:
            target = p
            break
            
    if not target:
        if store.plans:
            target = store.plans[-1]
        else:
            raise HTTPException(status_code=404, detail="Plan not found")
            
    return generate_optimizer_explanation(target)

@app.post("/reserve-optimizer/recalculate", response_model=OptimizationResultSchema)
def post_reserve_optimizer_recalculate(db: Session = Depends(get_db)):
    """
    Forces recalculation of the rolling-horizon plan using updated live inputs.
    """
    return solve_rolling_horizon_drawdown_plan(db)

@app.post("/reserve-optimizer/compare-profiles", response_model=ProfileComparisonResponseSchema)
def post_reserve_optimizer_compare_profiles(db: Session = Depends(get_db)):
    """
    Calculates side-by-side optimization plans for all policy profiles.
    """
    profiles = ["balanced", "reserve_conservation", "critical_services_first", "market_stability"]
    results = []
    
    for p in profiles:
        res = solve_rolling_horizon_drawdown_plan(db, policy_mode=p)
        results.append({
            "profile_name": p,
            "solver_status": res["solver_status"],
            "day1_drawdown_mmt": res["advisory_action"]["reserve_drawdown"]["crude_oil"],
            "total_unmet_demand_mmt": res["objective_values"]["unmet_critical_demand"],
            "reserve_floor_breach": any(row["reserve_floor_breach"] for row in res["timeline"])
        })
        
    return {
        "profiles": results,
        "comparison_summary": "Critical services profile guarantees highest reserve floor buffer while market stability prioritizes consumer price smoothing."
    }

@app.post("/reserve-optimizer/plans/{plan_id}/approve")
def approve_reserve_optimizer_plan(plan_id: str):
    """
    Records human approval for an advisory plan version (Human-in-the-loop audit record).
    """
    store = OptimizerPlanStore()
    for p in store.plans:
        if p["plan_id"] == plan_id:
            p["approval_status"] = "approved"
            store.approval_states[plan_id] = "approved"
            return {"status": "ok", "message": f"Plan {plan_id} marked APPROVED by authorized human reviewer.", "plan_id": plan_id}
            
    raise HTTPException(status_code=404, detail="Plan ID not found")

@app.post("/reserve-optimizer/plans/{plan_id}/reject")
def reject_reserve_optimizer_plan(plan_id: str):
    """
    Records human rejection of an advisory plan version.
    """
    store = OptimizerPlanStore()
    for p in store.plans:
        if p["plan_id"] == plan_id:
            p["approval_status"] = "rejected"
            store.approval_states[plan_id] = "rejected"
            return {"status": "ok", "message": f"Plan {plan_id} REJECTED by human reviewer.", "plan_id": plan_id}
            
    raise HTTPException(status_code=404, detail="Plan ID not found")


@app.post("/reserve-optimizer/fuel-price-optimization", response_model=FuelPriceOptimizationResponseSchema)
@app.post("/reserve-policy/fuel-price-optimization", response_model=FuelPriceOptimizationResponseSchema)
def optimize_fuel_price_trajectory(payload: FuelPriceOptimizationRequestSchema):
    """
    Computes market price trajectory and AI government tax relief / public inflation shielding
    for Crude Oil (Petrol/Diesel), LNG, and LPG.
    """
    res = compute_multi_fuel_price_optimization(
        commodity=payload.commodity,
        disruption_duration_days=payload.disruption_duration_days,
        central_excise_cut_pct=payload.central_excise_cut_pct,
        state_vat_cut_pct=payload.state_vat_cut_pct,
        omc_margin_absorption_pct=payload.omc_margin_absorption_pct,
        stabilization_fund_buffer_pct=payload.stabilization_fund_buffer_pct,
        max_consumer_pass_through_pct=payload.max_consumer_pass_through_pct
    )
    return res

@app.get("/reserve-optimizer/fuel-price-trajectory", response_model=FuelPriceOptimizationResponseSchema)
def get_fuel_price_trajectory(
    commodity: str = Query("crude_oil", description="Fuel type: crude_oil, lng, lpg"),
    days: int = Query(30, ge=1, le=180),
    central_cut: float = Query(50.0, ge=0.0, le=100.0),
    state_cut: float = Query(40.0, ge=0.0, le=100.0),
    omc_absorption: float = Query(30.0, ge=0.0, le=100.0),
    fund_buffer: float = Query(25.0, ge=0.0, le=100.0),
    pass_through: float = Query(20.0, ge=0.0, le=100.0)
):
    """
    GET query parameter version for quick frontend charting and multi-commodity price trajectory analysis.
    """
    res = compute_multi_fuel_price_optimization(
        commodity=commodity,
        disruption_duration_days=days,
        central_excise_cut_pct=central_cut,
        state_vat_cut_pct=state_cut,
        omc_margin_absorption_pct=omc_absorption,
        stabilization_fund_buffer_pct=fund_buffer,
        max_consumer_pass_through_pct=pass_through
    )
    return res









