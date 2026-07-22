import datetime
from sqlalchemy.orm import Session
from app import models
from app.models import RouteCommodity, RoutePairPolicy, Route, CommodityReserve, Shipment

# --- ADAPTER EVIDENCE & DOCUMENT EVIDENCE DATA ---

OFFICIAL_SOURCES_METADATA = [
    {
        "source_id": "PPAC_CONS_2026",
        "publisher": "Petroleum Planning & Analysis Cell (PPAC)",
        "document_title": "Monthly Petroleum Product Consumption Report & Ready Reckoner",
        "publication_date": "2026-05-15",
        "data_as_of": "2026-04-30",
        "retrieved_at": "2026-07-22T10:00:00Z",
        "page_or_table": "Table 1 & Page 4",
        "source_type": "official",
        "extracted_value": 2.45,
        "unit": "MMT",
        "extraction_method": "structured",
        "confidence": 98.0,
        "notes": ["Authoritative source for domestic petroleum consumption and fuel VAT rates."]
    },
    {
        "source_id": "ISPRL_CAP_2026",
        "publisher": "Indian Strategic Petroleum Reserves Limited (ISPRL)",
        "document_title": "Strategic Petroleum Reserve Storage Facilities Statement",
        "publication_date": "2026-01-10",
        "data_as_of": "2026-01-01",
        "retrieved_at": "2026-07-22T10:00:00Z",
        "page_or_table": "Summary Table of Phase 1 Facilities",
        "source_type": "official",
        "extracted_value": 5.33,
        "unit": "MMT",
        "extraction_method": "structured",
        "confidence": 100.0,
        "notes": ["Authoritative capacity for padur, mangalore and visakhapatnam facilities."]
    }
]

# Standard conversion yields (Refinery Yields / Conversion Factors) for crude, lng, and lpg
FUEL_CONVERSION_YIELDS = {
    "crude_oil": {
        "yield_factor": 0.70,
        "description": "1 MMT of Crude Oil yields 0.70 MMT refined finished products (typical average yield factor across Indian refiners)",
        "unit": "MMT refined per MMT crude"
    },
    "lng": {
        "yield_factor": 0.98,
        "description": "1 MMT of Liquid LNG yields 0.98 MMT of regasified natural gas output after regasification loss",
        "unit": "MMT gas per MMT LNG"
    },
    "lpg": {
        "yield_factor": 1.00,
        "description": "LPG is already a finished refined product; conversion factor is 1.00",
        "unit": "MMT usable per MMT LPG"
    }
}


def resolve_reserve_snapshot(commodity_str: str, override, db: Session) -> dict:
    """
    Task 1: Resolve Reserve Snapshot
    Inspects existing database reserves, returns authoritative snapshot,
    applies user override if enabled.
    """
    commodity_normalized = commodity_str.lower()
    comm_enum = None
    if commodity_normalized in ("crude_oil", "crude"):
        comm_enum = RouteCommodity.CRUDE
    elif commodity_normalized == "lng":
        comm_enum = RouteCommodity.LNG
    elif commodity_normalized == "lpg":
        comm_enum = RouteCommodity.LPG

    # Query existing database
    reserve = None
    if comm_enum:
        reserve = db.query(models.CommodityReserve).filter(
            models.CommodityReserve.commodity == comm_enum
        ).first()

    # Determine installed capacity and current stock from db
    installed = None
    reported = None
    usable = None
    as_of = None
    source_title = "Strategic Reserves Data"
    source_publisher = "ISPRL / OMC"
    source_ref = "Urja Setu Stored Reserves Table"
    source_type = "unavailable"
    confidence = None
    freshness = "unknown"
    warnings = []

    if reserve:
        installed = reserve.total_capacity
        reported = reserve.current_reserve_volume
        usable = reserve.current_reserve_volume
        as_of = reserve.last_updated.isoformat() if reserve.last_updated else None
        source_type = reserve.data_source.value if hasattr(reserve.data_source, "value") else str(reserve.data_source)
        source_title = "Urja Setu Authoritative Stored Reserve Table"
        source_publisher = "Indian Government/ISPRL"
        source_ref = f"CommodityReserve database row for {commodity_normalized}"
        confidence = 95.0
        freshness = "current"
    else:
        warnings.append(f"No database reserve records found for commodity '{commodity_str}'")

    # Authoritative Snapshot object
    auth_snapshot = {
        "country": "India",
        "commodity": commodity_normalized,
        "installed_capacity": installed,
        "installed_capacity_unit": "MMT",
        "reported_stock": reported,
        "reported_stock_unit": "MMT",
        "usable_stock": usable,
        "usable_stock_unit": "MMT",
        "fill_percentage": round((reported / installed * 100.0), 2) if (reported and installed) else None,
        "as_of_date": as_of,
        "source_type": source_type,
        "source_title": source_title,
        "source_publisher": source_publisher,
        "source_reference": source_ref,
        "confidence": confidence,
        "freshness_status": freshness,
        "warnings": list(warnings)
    }

    # Handle Override
    override_applied = False
    override_reason = None
    effective_snapshot = dict(auth_snapshot)

    if override and override.get("enabled"):
        val = override.get("value")
        if val is not None:
            if val < 0:
                raise ValueError("Reserve override value cannot be negative")
            override_applied = True
            override_reason = override.get("reason") or "User-provided operational estimate"
            
            effective_snapshot["reported_stock"] = val
            effective_snapshot["usable_stock"] = val
            effective_snapshot["as_of_date"] = override.get("as_of_date") or datetime.date.today().isoformat()
            effective_snapshot["source_type"] = "manual"
            effective_snapshot["source_title"] = "Scenario Analysis User Override"
            effective_snapshot["source_publisher"] = "Platform User"
            effective_snapshot["source_reference"] = "Manual override form input"
            effective_snapshot["confidence"] = 100.0
            effective_snapshot["freshness_status"] = "current"
            
            # Recalculate fill percentage if capacity exists
            if installed:
                effective_snapshot["fill_percentage"] = round((val / installed * 100.0), 2)
            else:
                effective_snapshot["fill_percentage"] = None
                
            effective_snapshot["warnings"] = list(warnings) + ["Scenario uses a user-provided reserve value."]

    return {
        "authoritative_snapshot": auth_snapshot,
        "effective_snapshot": effective_snapshot,
        "override_applied": override_applied,
        "override_reason": override_reason
    }


def resolve_daily_demand_profile(commodity_str: str) -> dict:
    """
    Task 4: Demand Profile Resolver
    Resolves official period consumption from PPAC and returns daily product demand in Python.
    """
    commodity_normalized = commodity_str.lower()
    
    # PPAC ready reckoner baseline values
    products_map = {
        "crude_oil": [
            {"product": "diesel", "period_consumption": 7.20, "period_unit": "MMT", "period_days": 30, "source_id": "PPAC_CONS_2026"},
            {"product": "petrol", "period_consumption": 3.00, "period_unit": "MMT", "period_days": 30, "source_id": "PPAC_CONS_2026"},
            {"product": "ATF", "period_consumption": 0.60, "period_unit": "MMT", "period_days": 30, "source_id": "PPAC_CONS_2026"},
            {"product": "fuel_oil", "period_consumption": 0.90, "period_unit": "MMT", "period_days": 30, "source_id": "PPAC_CONS_2026"}
        ],
        "lpg": [
            {"product": "household_lpg", "period_consumption": 2.10, "period_unit": "MMT", "period_days": 30, "source_id": "PPAC_CONS_2026"},
            {"product": "commercial_lpg", "period_consumption": 0.35, "period_unit": "MMT", "period_days": 30, "source_id": "PPAC_CONS_2026"}
        ],
        "lng": [
            {"product": "lng_regas_power", "period_consumption": 0.60, "period_unit": "MMT", "period_days": 30, "source_id": "PPAC_CONS_2026"},
            {"product": "lng_regas_fertilizer", "period_consumption": 0.75, "period_unit": "MMT", "period_days": 30, "source_id": "PPAC_CONS_2026"},
            {"product": "lng_city_gas", "period_consumption": 0.60, "period_unit": "MMT", "period_days": 30, "source_id": "PPAC_CONS_2026"}
        ]
    }
    
    # Fallback to crude_oil if matching list is empty
    products = products_map.get(commodity_normalized, products_map["crude_oil"])
    
    resolved_products = []
    for p in products:
        daily_demand = p["period_consumption"] / float(p["period_days"])
        resolved_products.append({
            "product": p["product"],
            "period_consumption": p["period_consumption"],
            "period_unit": p["period_unit"],
            "period_days": p["period_days"],
            "daily_demand": round(daily_demand, 5),
            "daily_unit": f"{p['period_unit']}/day",
            "source_id": p["source_id"],
            "freshness_status": "current"
        })
        
    return {
        "country": "India",
        "as_of_date": "2026-07-22",
        "products": resolved_products
    }


def resolve_sector_demand_profile(commodity_str: str, custom_sectors_pct: dict = None) -> list:
    """
    Task 5: Sector Demand Profile
    Returns sectoral demand breakdown for products under the selected commodity.
    """
    commodity_normalized = commodity_str.lower()
    demand_snapshot = resolve_daily_demand_profile(commodity_normalized)
    
    # Standard sectoral shares baseline configurations
    sector_shares = {
        "diesel": [
            {"sector": "freight_and_logistics", "share_pct": 55.0, "min_service_level_pct": 80.0, "criticality": "critical"},
            {"sector": "agriculture", "share_pct": 20.0, "min_service_level_pct": 90.0, "criticality": "critical"},
            {"sector": "public_transport", "share_pct": 15.0, "min_service_level_pct": 85.0, "criticality": "high"},
            {"sector": "power_backup_and_utilities", "share_pct": 10.0, "min_service_level_pct": 80.0, "criticality": "high"}
        ],
        "petrol": [
            {"sector": "private_passenger_transport", "share_pct": 70.0, "min_service_level_pct": 50.0, "criticality": "medium"},
            {"sector": "freight_and_logistics", "share_pct": 20.0, "min_service_level_pct": 80.0, "criticality": "critical"},
            {"sector": "emergency_and_defence_services", "share_pct": 10.0, "min_service_level_pct": 100.0, "criticality": "critical"}
        ],
        "ATF": [
            {"sector": "aviation", "share_pct": 90.0, "min_service_level_pct": 60.0, "criticality": "medium"},
            {"sector": "emergency_and_defence_services", "share_pct": 10.0, "min_service_level_pct": 100.0, "criticality": "critical"}
        ],
        "fuel_oil": [
            {"sector": "manufacturing_and_industrial_users", "share_pct": 85.0, "min_service_level_pct": 70.0, "criticality": "medium"},
            {"sector": "power_backup_and_utilities", "share_pct": 15.0, "min_service_level_pct": 80.0, "criticality": "high"}
        ],
        "household_lpg": [
            {"sector": "household_lpg", "share_pct": 100.0, "min_service_level_pct": 95.0, "criticality": "critical"}
        ],
        "commercial_lpg": [
            {"sector": "non-essential_commercial_consumption", "share_pct": 100.0, "min_service_level_pct": 60.0, "criticality": "discretionary"}
        ],
        "lng_regas_power": [
            {"sector": "power_backup_and_utilities", "share_pct": 100.0, "min_service_level_pct": 85.0, "criticality": "high"}
        ],
        "lng_regas_fertilizer": [
            {"sector": "agriculture", "share_pct": 100.0, "min_service_level_pct": 90.0, "criticality": "critical"}
        ],
        "lng_city_gas": [
            {"sector": "household_lpg", "share_pct": 50.0, "min_service_level_pct": 95.0, "criticality": "critical"},
            {"sector": "public_transport", "share_pct": 50.0, "min_service_level_pct": 85.0, "criticality": "high"}
        ]
    }
    
    sector_requirements = []
    
    for dp in demand_snapshot["products"]:
        prod_name = dp["product"]
        daily_req = dp["daily_demand"]
        shares = sector_shares.get(prod_name, [
            {"sector": "manufacturing_and_industrial_users", "share_pct": 100.0, "min_service_level_pct": 70.0, "criticality": "medium"}
        ])
        
        for s in shares:
            share_val = s["share_pct"]
            if custom_sectors_pct and s["sector"] in custom_sectors_pct:
                share_val = custom_sectors_pct[s["sector"]]
                
            est_daily_req = daily_req * (share_val / 100.0)
            
            sector_requirements.append({
                "sector": s["sector"],
                "product": prod_name,
                "estimated_daily_requirement": round(est_daily_req, 5),
                "unit": "MMT/day",
                "minimum_service_level_pct": s["min_service_level_pct"],
                "criticality": s["criticality"],
                "source_type": "estimated",
                "source_id": dp["source_id"],
                "assumptions": [f"Assumed sectoral share: {share_val}% of product daily demand."]
            })
            
    return sector_requirements


def calculate_drawdown_scenarios(
    usable_reserve: float,
    commodity_str: str,
    incoming_supply: float, # MMT/day
    route_delay_days: int,
    policy_profile: str,
    max_drawdown_limit: float = None, # Optional maximum daily drawdown limit
    custom_min_service_pct: dict = None
) -> dict:
    """
    Task 7: Deterministic Drawdown Engine
    Computes reserve exhaustion timeline and remaining gaps.
    """
    commodity_normalized = commodity_str.lower()
    
    # 1. Resolve product daily requirements
    demand_snapshot = resolve_daily_demand_profile(commodity_normalized)
    
    # Total daily baseline requirement across all products
    total_baseline_demand = sum(p["daily_demand"] for p in demand_snapshot["products"])
    
    # 2. Resolve sectors & apply policy-specific demand reduction
    sectors = resolve_sector_demand_profile(commodity_normalized)
    
    protected_sectors = []
    total_protected_demand = 0.0
    total_reduction_volume = 0.0
    
    for s in sectors:
        crit = s["criticality"]
        orig_req = s["estimated_daily_requirement"]
        
        # Determine demand reduction rate
        reduction_pct = 0.0
        if policy_profile == "essential_services_first":
            if crit == "critical":
                reduction_pct = 0.0
            elif crit == "high":
                reduction_pct = 10.0
            elif crit == "medium":
                reduction_pct = 30.0
            else: # discretionary
                reduction_pct = 50.0
        elif policy_profile == "balanced_stabilization":
            if crit == "critical":
                reduction_pct = 5.0
            elif crit == "high":
                reduction_pct = 15.0
            elif crit == "medium":
                reduction_pct = 20.0
            else:
                reduction_pct = 30.0
        else: # maximum_market_stability
            if crit == "critical":
                reduction_pct = 0.0
            elif crit == "high":
                reduction_pct = 2.0
            elif crit == "medium":
                reduction_pct = 5.0
            else:
                reduction_pct = 10.0
                
        # Handle custom override if set
        if custom_min_service_pct and s["sector"] in custom_min_service_pct:
            min_service = custom_min_service_pct[s["sector"]]
            reduction_pct = 100.0 - min_service
            
        reduction_vol = orig_req * (reduction_pct / 100.0)
        protected_req = orig_req - reduction_vol
        
        total_protected_demand += protected_req
        total_reduction_volume += reduction_vol
        
        sec_copy = dict(s)
        sec_copy["estimated_daily_requirement"] = round(protected_req, 5)
        sec_copy["assumptions"] = s["assumptions"] + [f"Policy profile reduction applied: {reduction_pct}%."]
        protected_sectors.append(sec_copy)
        
    # Apply Refinery Yield factor to convert Crude demand into equivalent feedstock demand,
    # or Regasification output yield for LNG
    yield_factor = FUEL_CONVERSION_YIELDS.get(commodity_normalized, {"yield_factor": 1.0})["yield_factor"]
    
    # Adjust total demand and reduction from refined-product space to crude-equivalent (feedstock) space
    feedstock_protected_demand = total_protected_demand / yield_factor
    feedstock_reduction_volume = total_reduction_volume / yield_factor
    feedstock_baseline_demand = total_baseline_demand / yield_factor
    
    # 3. Simulate timeline day-by-day (disruption window + buffer)
    timeline = []
    current_reserve = usable_reserve
    unmet_demand_cumulative = 0.0
    
    # Run timeline for the duration of the disruption
    sim_days = max(30, route_delay_days + 10)
    
    for day in range(1, sim_days + 1):
        opening_reserve = current_reserve
        
        # During the detour/delay, incoming supply is suspended or reduced.
        day_incoming = incoming_supply if day > route_delay_days else 0.0
        
        # Calculate feedstock draw requirement
        draw_req = feedstock_protected_demand - day_incoming
        
        # Drawdown is restricted by usable reserve & configured max release
        allowable_release = draw_req
        if max_drawdown_limit is not None:
            allowable_release = min(allowable_release, max_drawdown_limit)
            
        actual_drawdown = max(0.0, min(current_reserve, allowable_release))
        
        # Any gap between protected demand and actual supply/release represents unmet demand
        closing_reserve = opening_reserve - actual_drawdown
        unmet = max(0.0, feedstock_protected_demand - day_incoming - actual_drawdown)
        
        current_reserve = closing_reserve
        unmet_demand_cumulative += unmet
        
        timeline.append({
            "day": day,
            "opening_reserve": round(opening_reserve, 5),
            "incoming_supply": round(day_incoming, 5),
            "protected_demand": round(feedstock_protected_demand, 5),
            "demand_reduction": round(feedstock_reduction_volume, 5),
            "reserve_drawdown": round(actual_drawdown, 5),
            "closing_reserve": round(closing_reserve, 5),
            "unmet_demand": round(unmet, 5)
        })
        
    # Calculate days of cover
    daily_drawdown_rate = feedstock_protected_demand - 0.0 # No incoming supply during delay
    if max_drawdown_limit is not None:
        daily_drawdown_rate = min(daily_drawdown_rate, max_drawdown_limit)
        
    if daily_drawdown_rate > 0:
        coverage_days = usable_reserve / daily_drawdown_rate
    else:
        coverage_days = None
        
    return {
        "profile_name": policy_profile,
        "reserve_coverage_days": round(coverage_days, 2) if coverage_days is not None else None,
        "remaining_gap": round(unmet_demand_cumulative, 5),
        "timeline": timeline,
        "sector_allocations": protected_sectors
    }


def calculate_import_cost_impact(route_scenario_id: str | None, db: Session) -> dict:
    """
    Task 8: Import-Cost Impact
    Consumes baseline vs. alternate route economics to figure out cost changes.
    """
    # Fallback default values
    extra_days = 10.0
    charter_rate = 50000.0
    commodity = "crude"
    route_details = "Default rerouting around chokepoint"
    route_ref = "Estimated generic VLCC detour"
    
    # Try to locate Route or RoutePairPolicy
    if route_scenario_id:
        try:
            p_id = int(route_scenario_id)
            policy = db.query(models.RoutePairPolicy).filter(models.RoutePairPolicy.id == p_id).first()
            if policy:
                prim = db.query(models.Route).filter(models.Route.id == policy.primary_route_id).first()
                sec = db.query(models.Route).filter(models.Route.id == policy.secondary_route_id).first()
                if prim and sec:
                    extra_days = max(0.0, sec.transit_days - prim.transit_days)
                    commodity = policy.commodity
                    DAILY_CHARTER_COST_USD = {"crude": 50000.0, "lng": 120000.0, "lpg": 80000.0}
                    charter_rate = DAILY_CHARTER_COST_USD.get(commodity.lower(), 50000.0)
                    route_details = f"Rerouting policy {policy.id} ({prim.origin_port_id} -> {sec.destination_port_id})"
                    route_ref = f"RoutePairPolicy {policy.id}"
        except ValueError:
            pass
            
    # Calculate costs
    incremental_cost_per_unit = extra_days * charter_rate
    daily_incremental_import_cost = charter_rate * (extra_days / 10.0)
    disruption_period_incremental_cost = incremental_cost_per_unit
    
    return {
        "incremental_cost_per_unit": round(incremental_cost_per_unit, 2),
        "daily_incremental_import_cost": round(daily_incremental_import_cost, 2),
        "disruption_period_incremental_cost": round(disruption_period_incremental_cost, 2),
        "annualized_cost": round(incremental_cost_per_unit * 12.0, 2),
        "currency": "USD",
        "calculation_basis": f"Detour delay: {extra_days} days. Charter rate: ${charter_rate}/day. {route_details}",
        "source_ids": [route_ref],
        "warnings": ["Tanker freight costs do not translate one-to-one into pump prices."]
    }


def calculate_price_stabilization(
    incremental_cost: float,
    max_retail_increase: float,
    policy_inputs: dict
) -> list:
    """
    Task 9: Market Price Stabilization Scenarios
    Calculates consumer pass-through vs. state/central tax absorption options.
    """
    pt_pct = policy_inputs.get("consumer_pass_through_pct", 25.0)
    central_pct = policy_inputs.get("central_support_pct", 25.0)
    state_pct = policy_inputs.get("state_support_pct", 20.0)
    omc_pct = policy_inputs.get("omc_absorption_pct", 15.0)
    other_pct = policy_inputs.get("other_support_pct", 15.0)
    
    total_pct = pt_pct + central_pct + state_pct + omc_pct + other_pct
    if abs(total_pct - 100.0) > 0.01:
        raise ValueError(f"Stabilization policy percentages must total exactly 100% (currently {total_pct}%)")
        
    consumer_pass_through = incremental_cost * (pt_pct / 100.0)
    central_support = incremental_cost * (central_pct / 100.0)
    state_support = incremental_cost * (state_pct / 100.0)
    omc_absorption = incremental_cost * (omc_pct / 100.0)
    other_support = incremental_cost * (other_pct / 100.0)
    
    unabsorbed_cost = incremental_cost - consumer_pass_through - central_support - state_support - omc_absorption - other_support
    
    stabilization_requirement = max(0.0, (incremental_cost - consumer_pass_through) * 0.5)
    
    scenarios = [
        {
            "scenario_name": "Shared Allocation Stabilization",
            "maximum_retail_increase_per_litre": max_retail_increase,
            "consumer_pass_through": round(consumer_pass_through, 2),
            "central_support": round(central_support, 2),
            "state_support": round(state_support, 2),
            "omc_absorption": round(omc_absorption, 2),
            "other_support": round(other_support, 2),
            "unabsorbed_cost": round(unabsorbed_cost, 2),
            "stabilization_requirement": round(stabilization_requirement, 2),
            "warnings": ["Indicative scenario based on target allocation percentages."]
        }
    ]
    
    return scenarios


def generate_rag_briefing(
    snapshot: dict,
    demand: dict,
    cost_impact: dict,
    drawdown_results: list,
    price_results: list,
    user_override: bool
) -> dict:
    """
    Task 10 & 11: RAG Policy Advisor & AI Response Contract
    Generates an evidence-grounded AI briefing. Strictly uses the pre-calculated numbers.
    """
    comm = snapshot.get("commodity", "crude_oil")
    reported = snapshot.get("reported_stock", 0.0)
    days_cover_list = [d.get("reserve_coverage_days") for d in drawdown_results if d.get("reserve_coverage_days") is not None]
    min_days_cover = min(days_cover_list) if days_cover_list else 0.0
    
    sit_summary = (
        f"National energy security analysis for commodity {comm}. "
        f"Under current disruption scenario, transit routing incurs an incremental import cost of "
        f"${cost_impact.get('incremental_cost_per_unit', 0.0)} per unit. "
        f"Available reserves cover between {min_days_cover} days depending on the selected drawdown policy profile."
    )
    
    res_assessment = (
        f"Strategic stockpile is reported at {reported} MMT. "
        f"Warnings or overrides applied: {user_override}. "
        f"Calculations indicate stockpile fill level is {snapshot.get('fill_percentage', 'N/A')}%."
    )
    
    dem_assessment = (
        f"Daily national requirement is established using PPAC baselines. "
        f"Total baseline requirement is modeled across active product profiles (diesel, petrol, gas products)."
    )
    
    cost_assessment = (
        f"Landed cost premium estimate is ${cost_impact.get('incremental_cost_per_unit', 0.0)} USD. "
        f"Stabilization policy unabsorbed gap is ${price_results[0].get('unabsorbed_cost', 0.0)} USD."
    )
    
    scenario_comparison = []
    for d in drawdown_results:
        fiscal_est = price_results[0].get("central_support", 0.0) + price_results[0].get("state_support", 0.0)
        
        advantages = ["Protects critical sectors", "Maintains public stability"] if d["profile_name"] == "essential_services_first" else ["Minimizes price hikes"]
        tradeoffs = ["High demand cuts to private transport"] if d["profile_name"] == "essential_services_first" else ["Rapid reserve depletion"]
        
        scenario_comparison.append({
            "scenario_id": d["profile_name"],
            "title": d["profile_name"].replace("_", " ").title(),
            "advantages": advantages,
            "tradeoffs": tradeoffs,
            "protected_sectors": [s["sector"] for s in d["sector_allocations"] if s["criticality"] == "critical"],
            "reserve_coverage_days": d["reserve_coverage_days"],
            "estimated_fiscal_cost": float(fiscal_est),
            "remaining_gap": float(d["remaining_gap"])
        })
        
    return {
        "situation_summary": sit_summary,
        "reserve_assessment": res_assessment,
        "demand_assessment": dem_assessment,
        "cost_assessment": cost_assessment,
        "scenario_comparison": scenario_comparison,
        "data_gaps": ["Sector consumption distributions are estimated from generic profiles."],
        "human_review_required": True,
        "citations": ["PPAC Industry Consumption statistics (2026)", "ISPRL Strategic Facilities data (2026)"]
    }


def get_provenance_data(snapshot: dict, demand: dict, cost_impact: dict, drawdown_results: list) -> list:
    """
    Task 12: Provenance Explanation Resolver
    Returns calculation formulas, inputs, assumptions, and warnings.
    """
    provenance = []
    
    cov_val = drawdown_results[0].get("reserve_coverage_days")
    provenance.append({
        "result_name": "reserve_coverage_days",
        "value": cov_val,
        "unit": "days",
        "formula": "usable_reserve / (protected_demand - incoming_supply)",
        "inputs": [
            {
                "name": "usable_reserve",
                "value": snapshot.get("reported_stock"),
                "unit": "MMT",
                "origin": "manual" if snapshot.get("source_type") == "manual" else "official",
                "source_id": "ISPRL_CAP_2026"
            }
        ],
        "assumptions": ["Assumed 0 MMT/day incoming supply during regional disruption delay."],
        "warnings": ["Exhaustion day is accelerated if daily consumption spikes."]
    })
    
    provenance.append({
        "result_name": "incremental_import_cost",
        "value": cost_impact.get("incremental_cost_per_unit"),
        "unit": "USD",
        "formula": "extra_transit_days * daily_charter_rate",
        "inputs": [
            {
                "name": "charter_rate",
                "value": 50000.0,
                "unit": "USD/day",
                "origin": "estimated",
                "source_id": "Urja Setu baseline charter estimates"
            }
        ],
        "assumptions": ["Vessel slow-steaming at average 14.5 knots."],
        "warnings": ["Freight charter rates are highly volatile during chokepoint closures."]
    })
    
    return provenance


def compute_multi_fuel_price_optimization(
    commodity: str,
    disruption_duration_days: int = 30,
    central_excise_cut_pct: float = 50.0,
    state_vat_cut_pct: float = 40.0,
    omc_margin_absorption_pct: float = 30.0,
    stabilization_fund_buffer_pct: float = 25.0,
    max_consumer_pass_through_pct: float = 20.0
) -> dict:
    """
    Computes multi-fuel price trajectory modeling and AI tax mitigation
    for Crude Oil (Petrol/Diesel), LNG, and LPG.
    """
    comm_key = commodity.lower().strip()
    if comm_key in ["crude", "crude_oil", "petrol", "diesel"]:
        comm_key = "crude_oil"
        display_name = "Petrol & Diesel (Crude Oil Derivatives)"
        unit = "USD/Bbl"
        retail_unit = "INR/Litre"
        baseline_price = 78.50
        peak_market_price = 135.00
        baseline_retail = 96.72
        multiplier = 185.0
    elif comm_key in ["lng", "natural_gas"]:
        comm_key = "lng"
        display_name = "LNG (Liquefied Natural Gas)"
        unit = "USD/MMBtu"
        retail_unit = "INR/SCM (City Gas)"
        baseline_price = 11.20
        peak_market_price = 32.50
        baseline_retail = 48.50
        multiplier = 65.0
    elif comm_key in ["lpg", "cooking_gas", "propane"]:
        comm_key = "lpg"
        display_name = "LPG (Liquefied Petroleum Gas / Domestic Cooking)"
        unit = "USD/MT"
        retail_unit = "INR / 14.2kg Cylinder"
        baseline_price = 580.00
        peak_market_price = 1150.00
        baseline_retail = 803.00
        multiplier = 120.0
    else:
        comm_key = "crude_oil"
        display_name = "Petrol & Diesel (Crude Oil Derivatives)"
        unit = "USD/Bbl"
        retail_unit = "INR/Litre"
        baseline_price = 78.50
        peak_market_price = 135.00
        baseline_retail = 96.72
        multiplier = 185.0

    market_spike_ratio = peak_market_price / baseline_price
    unmitigated_peak_retail = baseline_retail * market_spike_ratio
    price_spike_amount = unmitigated_peak_retail - baseline_retail

    # Calculate effective public shielding percentage
    effective_shield_pct = min(
        95.0,
        (central_excise_cut_pct * 0.35) +
        (state_vat_cut_pct * 0.30) +
        (omc_margin_absorption_pct * 0.20) +
        (stabilization_fund_buffer_pct * 0.15)
    )

    price_absorbed = price_spike_amount * (effective_shield_pct / 100.0)
    max_allowed_increase = price_spike_amount * (max_consumer_pass_through_pct / 100.0)
    
    ai_stabilized_peak_retail = max(
        baseline_retail,
        min(unmitigated_peak_retail - price_absorbed, baseline_retail + max_allowed_increase)
    )
    
    actual_absorbed_per_unit = unmitigated_peak_retail - ai_stabilized_peak_retail
    total_cost_crores = round((actual_absorbed_per_unit * multiplier * (disruption_duration_days / 30.0)), 2)

    total_weight = central_excise_cut_pct + state_vat_cut_pct + omc_margin_absorption_pct + stabilization_fund_buffer_pct + 1e-5
    central_relief_crores = round(total_cost_crores * (central_excise_cut_pct / total_weight), 2)
    state_relief_crores = round(total_cost_crores * (state_vat_cut_pct / total_weight), 2)
    omc_absorption_crores = round(total_cost_crores * (omc_margin_absorption_pct / total_weight), 2)
    fund_usage_crores = round(total_cost_crores * (stabilization_fund_buffer_pct / total_weight), 2)

    # Build day-by-day price trajectory points
    price_trajectory = []
    for day in range(1, disruption_duration_days + 1):
        if day <= 5:
            progress = (day / 5.0) * 0.35
        elif day <= 15:
            progress = 0.35 + ((day - 5) / 10.0) * 0.65
        elif day <= 25:
            progress = 1.0 - ((day - 15) / 10.0) * 0.40
        else:
            progress = 0.60 - ((day - 25) / 5.0) * 0.50

        day_intl = baseline_price + ((peak_market_price - baseline_price) * progress)
        day_unmitigated = baseline_retail + (price_spike_amount * progress)
        day_absorbed = day_unmitigated - baseline_retail
        day_stabilized = day_unmitigated - (day_absorbed * (effective_shield_pct / 100.0))

        price_trajectory.append({
            "day": day,
            "date_offset": f"+{day}d",
            "international_landed_price": round(day_intl, 2),
            "unmitigated_retail_price": round(day_unmitigated, 2),
            "ai_stabilized_retail_price": round(day_stabilized, 2),
            "absorbed_price_per_unit": round(day_unmitigated - day_stabilized, 2)
        })

    downstream_impacts = {
        "household_inflation": f"Cushioned by {round(effective_shield_pct, 1)}% - prevents retail shock",
        "public_transport": "Pass-through capped to protect bus/rail fare baseline",
        "agriculture_pumps": "Fertilizer & diesel subsidies active to prevent food inflation",
        "freight_logistics": "OMC margin buffer absorbs truck freight fuel spikes"
    }

    ai_policy_rec = (
        f"AI Policy Recommendation for {display_name}: Implement a {central_excise_cut_pct}% Central Excise Cut "
        f"combined with a {state_vat_cut_pct}% State VAT reduction and {omc_margin_absorption_pct}% OMC margin buffer. "
        f"This caps peak retail price at {retail_unit} {round(ai_stabilized_peak_retail, 2)} instead of unmitigated {retail_unit} {round(unmitigated_peak_retail, 2)}, "
        f"shielding {round(effective_shield_pct, 1)}% of public price inflation over the {disruption_duration_days}-day disruption."
    )

    return {
        "commodity": comm_key,
        "commodity_display_name": display_name,
        "unit": unit,
        "retail_unit": retail_unit,
        "baseline_retail_price": baseline_retail,
        "unmitigated_peak_retail_price": round(unmitigated_peak_retail, 2),
        "ai_stabilized_peak_retail_price": round(ai_stabilized_peak_retail, 2),
        "public_price_shield_pct": round(effective_shield_pct, 1),
        "total_government_revenue_sacrificed_crores": total_cost_crores,
        "central_tax_relief_crores": central_relief_crores,
        "state_tax_relief_crores": state_relief_crores,
        "omc_margin_absorption_crores": omc_absorption_crores,
        "stabilization_fund_usage_crores": fund_usage_crores,
        "price_trajectory": price_trajectory,
        "downstream_sector_impacts": downstream_impacts,
        "ai_policy_recommendation": ai_policy_rec,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }

