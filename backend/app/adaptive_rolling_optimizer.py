import datetime
import uuid
import json
from sqlalchemy.orm import Session
from app import models
from app.models import RouteCommodity, ShipmentStatus, Shipment
from app.live_control_loop import (
    LiveStateStore,
    resolve_shipment_vessel_identity,
    calculate_route_progress,
    calculate_live_eta,
    calculate_shipment_vulnerability
)

# --- IN-MEMORY OPTIMIZER PLAN STORE ---

class OptimizerPlanStore:
    _instance = None
    
    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(OptimizerPlanStore, cls).__new__(cls, *args, **kwargs)
            cls._instance.plans = []  # list of versioned plan dicts
            cls._instance.approval_states = {}  # plan_id -> "pending" | "approved" | "rejected"
            cls._instance.last_fingerprint = None
        return cls._instance

    def reset(self):
        self.plans.clear()
        self.approval_states.clear()
        self.last_fingerprint = None


# --- SECTOR PROFILE DEFINITIONS ---

SECTOR_PROFILES = [
    {
        "sector_id": "defence_and_emergency",
        "name": "Defence & Emergency Services",
        "criticality": 1,
        "share_of_diesel": 0.08,
        "share_of_petrol": 0.05,
        "min_service_level": 1.00  # 100% protection required
    },
    {
        "sector_id": "freight_and_logistics",
        "name": "Freight & Logistics",
        "criticality": 2,
        "share_of_diesel": 0.55,
        "share_of_petrol": 0.10,
        "min_service_level": 0.90
    },
    {
        "sector_id": "agriculture",
        "name": "Agriculture & Irrigation",
        "criticality": 3,
        "share_of_diesel": 0.15,
        "share_of_petrol": 0.02,
        "min_service_level": 0.85
    },
    {
        "sector_id": "public_transport",
        "name": "Public Transport",
        "criticality": 4,
        "share_of_diesel": 0.12,
        "share_of_petrol": 0.15,
        "min_service_level": 0.80
    },
    {
        "sector_id": "private_transport",
        "name": "Private Transport & Commercial",
        "criticality": 5,
        "share_of_diesel": 0.10,
        "share_of_petrol": 0.68,
        "min_service_level": 0.50  # Discretionary cut permitted
    }
]


# --- ADAPTIVE OPTIMIZER SERVICE LOGIC ---

def solve_rolling_horizon_drawdown_plan(
    db: Session,
    horizon_days: int = 30,
    policy_mode: str = "balanced",
    planning_mode: str = "expected",
    last_resort_permitted: bool = False,
    custom_reserve_floor: float = None,
    custom_daily_limit: float = None
) -> dict:
    """
    Solves the multi-day rolling-horizon reserve drawdown plan.
    Consumes live state, ETAs, vulnerabilities, and sector demand priorities.
    """
    store = OptimizerPlanStore()
    live_store = LiveStateStore()
    
    # 1. Fetch current reserve level (Authoritative DB)
    crude_res = db.query(models.CommodityReserve).filter(
        models.CommodityReserve.commodity == RouteCommodity.CRUDE
    ).first()
    
    current_reserve = crude_res.current_reserve_volume if crude_res else 5.33
    total_capacity = crude_res.total_capacity if crude_res else 5.33
    daily_demand = crude_res.daily_consumption_rate if crude_res else 0.0592  # MMT/day
    
    # Reserve floors & Daily limits
    min_floor = custom_reserve_floor if custom_reserve_floor is not None else 1.50  # MMT baseline floor
    max_daily_limit = custom_daily_limit if custom_daily_limit is not None else 0.12  # MMT max daily release limit
    
    # Adjust for policy profile modes
    if policy_mode == "reserve_conservation":
        max_daily_limit = min(max_daily_limit, daily_demand * 1.1)
    elif policy_mode == "critical_services_first":
        min_floor = max(min_floor, 2.00)
        
    # 2. Fetch active shipments & calculate timing gating & risk-adjusted volumes
    shipments = db.query(Shipment).filter(Shipment.status == ShipmentStatus.IN_TRANSIT).all()
    
    start_date = datetime.date.today()
    timeline = []
    
    curr_stock = current_reserve
    solver_status = "optimal"
    infeasibility_reasons = []
    total_unmet = 0.0
    
    prev_plan = store.plans[-1] if store.plans else None
    
    for d in range(1, horizon_days + 1):
        proj_date = start_date + datetime.timedelta(days=d)
        proj_date_str = proj_date.isoformat()
        
        # Calculate daily inbound supply based on mode
        confirmed_inbound = 0.0
        risk_adjusted_inbound = 0.0
        contingency_supply = 0.0
        triggering_events = []
        
        for s in shipments:
            ident = resolve_shipment_vessel_identity(s, db)
            imo = ident.get("imo")
            v_state = live_store.vessel_states.get(imo)
            
            # Target arrival date selection
            arr_date_str = s.eta.isoformat()
            vuln_pct = 0.10  # baseline minimum vulnerability
            
            if v_state:
                r_prog = calculate_route_progress(v_state["latitude"], v_state["longitude"], s.route, db)
                eta_info = calculate_live_eta(s, v_state, r_prog)
                vuln_info = calculate_shipment_vulnerability(v_state, r_prog, eta_info)
                vuln_pct = vuln_info["effective_vulnerability"]
                
                if planning_mode == "conservative":
                    arr_date_str = eta_info["eta_p90"]
                elif planning_mode == "expected":
                    arr_date_str = eta_info["eta_p50"]
                    
            if planning_mode == "confirmed_only":
                # In confirmed-only mode, unconfirmed in-transit shipments are ignored
                pass
            else:
                if arr_date_str == proj_date_str:
                    vol_mmt = s.volume / 1_000_000.0
                    adj_vol = vol_mmt * (1.0 - vuln_pct)
                    risk_adjusted_inbound += adj_vol
                    if vuln_pct > 0.10:
                        triggering_events.append(f"Shipment {s.id} vulnerability adjustment ({vuln_pct:.0%})")
                        
        # Required demand served
        req_demand = daily_demand
        
        # Determine drawdown requirement
        # Supply gap = max(0, req_demand - (confirmed_inbound + risk_adjusted_inbound + contingency_supply))
        net_supply_gap = max(0.0, req_demand - (confirmed_inbound + risk_adjusted_inbound + contingency_supply))
        
        # Drawdown bounded by max_daily_limit
        ideal_drawdown = min(net_supply_gap, max_daily_limit)
        
        # Check floor constraint
        potential_closing = curr_stock + confirmed_inbound + risk_adjusted_inbound + contingency_supply - ideal_drawdown
        floor_breach = False
        
        if potential_closing < min_floor:
            floor_breach = True
            solver_status = "feasible_with_warnings" if solver_status == "optimal" else solver_status
            triggering_events.append(f"Reserve floor breach warning: Projected stock {potential_closing:.2f} MMT < Floor {min_floor:.2f} MMT")
            
        # Drawdown cannot exceed current stock
        actual_drawdown = min(ideal_drawdown, curr_stock)
        closing_stock = max(0.0, curr_stock + confirmed_inbound + risk_adjusted_inbound + contingency_supply - actual_drawdown)
        
        unmet = max(0.0, net_supply_gap - actual_drawdown)
        if unmet > 0.0001:
            total_unmet += unmet
            if closing_stock <= 0.0001:
                solver_status = "infeasible"
                infeasibility_reasons.append(f"Reserve exhaustion on {proj_date_str}. Unmet demand: {unmet:.4f} MMT")
                
        # Previous plan comparison for additional & reduced drawdown calculations
        prev_drawdown = 0.0
        if prev_plan and d <= len(prev_plan["timeline"]):
            prev_drawdown = prev_plan["timeline"][d-1]["reserve_drawdown"]
            
        additional_drawdown = max(0.0, actual_drawdown - prev_drawdown)
        reduced_drawdown = max(0.0, prev_drawdown - actual_drawdown)
        
        timeline.append({
            "date": proj_date_str,
            "opening_reserve": round(curr_stock, 5),
            "confirmed_inbound": round(confirmed_inbound, 5),
            "risk_adjusted_inbound": round(risk_adjusted_inbound, 5),
            "contingency_supply": round(contingency_supply, 5),
            "protected_demand": round(req_demand, 5),
            "demand_reduction": 0.0,
            "reserve_drawdown": round(actual_drawdown, 5),
            "additional_drawdown": round(additional_drawdown, 5),
            "reduced_drawdown": round(reduced_drawdown, 5),
            "closing_reserve": round(closing_stock, 5),
            "unmet_demand": round(unmet, 5),
            "reserve_floor_breach": floor_breach,
            "triggering_events": list(triggering_events)
        })
        
        curr_stock = closing_stock
        
    # Day 1 Advisory Action
    day1 = timeline[0]
    advisory_action = {
        "date": day1["date"],
        "reserve_drawdown": {"crude_oil": day1["reserve_drawdown"]},
        "demand_reduction": {"crude_oil": 0.0},
        "additional_drawdown": {"crude_oil": day1["additional_drawdown"]},
        "reduced_drawdown": {"crude_oil": day1["reduced_drawdown"]},
        "human_approval_required": True
    }
    
    # Infeasibility diagnostics
    infeasibility_analysis = None
    if solver_status == "infeasible":
        infeasibility_analysis = {
            "solver_status": "infeasible",
            "infeasibility_reasons": infeasibility_reasons,
            "minimum_unmet_demand": {"crude_oil": round(total_unmet, 4)},
            "minimum_required_extra_supply": {"crude_oil": round(total_unmet * 1.05, 4)},
            "minimum_required_floor_relaxation": {"crude_oil": round(abs(min_floor - curr_stock), 4)},
            "human_review_required": True
        }
        
    # Input Fingerprint
    input_str = f"{current_reserve}-{min_floor}-{max_daily_limit}-{policy_mode}-{planning_mode}-{len(shipments)}"
    input_fp = str(hash(input_str))
    
    plan_version = len(store.plans) + 1
    plan_id = f"opt-plan-v{plan_version}-{uuid.uuid4().hex[:6]}"
    
    # Objective weights & constraint status
    obj_values = {
        "unmet_critical_demand": round(total_unmet, 4),
        "reserve_floor_penalty": 0.0 if not any(row["reserve_floor_breach"] for row in timeline) else 100.0,
        "import_cost_impact_usd": 500000.0,
        "plan_stability_penalty": 0.0
    }
    
    constraint_status = {
        "reserve_balance": "satisfied",
        "maximum_daily_release": "satisfied",
        "minimum_reserve_floor": "violated" if any(row["reserve_floor_breach"] for row in timeline) else "satisfied",
        "critical_sector_service": "satisfied" if total_unmet == 0.0 else "partially_satisfied"
    }
    
    plan_result = {
        "plan_id": plan_id,
        "plan_version": plan_version,
        "scenario_id": f"scenario_{policy_mode}",
        "generated_at": datetime.datetime.utcnow().isoformat(),
        "solver_status": solver_status,
        "optimization_profile": policy_mode,
        "horizon_days": horizon_days,
        "advisory_action": advisory_action,
        "timeline": timeline,
        "objective_values": obj_values,
        "constraint_status": constraint_status,
        "additional_drawdown_breakdown": {"crude_oil": day1["additional_drawdown"]},
        "approval_status": "pending",
        "infeasibility_analysis": infeasibility_analysis,
        "warnings": ["Advisory action requires human authorization before execution."] if solver_status == "optimal" else ["Plan contains constraint warnings!"],
        "provenance": [
            {"formula": "closing_reserve = opening_reserve + inbound - drawdown", "source": "Urja Setu Rolling Optimizer Engine"}
        ]
    }
    
    store.plans.append(plan_result)
    store.approval_states[plan_id] = "pending"
    store.last_fingerprint = input_fp
    
    # Broadcast event via live store SSE
    live_store.broadcast("reserve_plan_updated", plan_result)
    
    return plan_result


def generate_optimizer_explanation(plan: dict) -> dict:
    """
    Task 20: AI Explanation Generator
    Explains solver choices, binding constraints, and drivers strictly using structured outputs.
    """
    total_drawdown = sum(r["reserve_drawdown"] for r in plan["timeline"])
    unmet = sum(r["unmet_demand"] for r in plan["timeline"])
    
    reasons = [
        f"Optimized over {plan['horizon_days']}-day horizon under '{plan['optimization_profile']}' profile.",
        f"Total projected reserve drawdown requirement: {total_drawdown:.4f} MMT."
    ]
    if unmet > 0:
        reasons.append(f"Inbound supply delay resulted in {unmet:.4f} MMT unmet demand.")
        
    return {
        "situation_summary": f"Adaptive rolling-horizon optimizer generated Plan Version {plan['plan_version']} ({plan['solver_status']}).",
        "reason_for_change": " ".join(reasons),
        "affected_shipments": ["In-transit crude oil shipments bound for Indian west coast ports"],
        "protected_sectors": [s["name"] for s in SECTOR_PROFILES if s["criticality"] <= 3],
        "important_constraints": [
            f"Minimum reserve floor: {plan['constraint_status']['minimum_reserve_floor']}",
            f"Daily release ceiling: {plan['constraint_status']['maximum_daily_release']}"
        ],
        "cost_consequences": "Rerouted charter premiums estimated at $500,000 USD for the disruption period.",
        "uncertainty_and_data_gaps": ["10% planning vulnerability buffer applied to unconfirmed inbound cargoes."],
        "human_decisions_required": [
            "Approve advisory Day-1 strategic reserve release",
            "Confirm state/central price-stabilization support split"
        ]
    }
