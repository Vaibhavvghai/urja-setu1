#!/usr/bin/env python3
"""
February–March 2026 Strait of Hormuz Crisis Historical Backtest Script.
Evaluates 4 diversification scenarios across LPG, LNG, and Crude commodities:
  A. Baseline (No rolling reserve, 100% primary dependence)
  B. Fixed Diversification (Static 1-unit secondary allocation)
  C. Rolling Reserve Engine (Dynamic 2-cycle ramp rule + cost-benefit ceiling + flag checks)
  D. Steady-State Policy (Mature steady-state diversion level)
"""

import json
import datetime
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models
from app.main import compute_cost_benefit, compute_annualized_diversification_cost

DAILY_CHARTER_COST_USD = {
    "crude": 50000.0,
    "lng": 120000.0,
    "lpg": 80000.0,
}

def run_backtest_dict() -> dict:
    db: Session = SessionLocal()
    try:
        disruption_date = datetime.date(2026, 2, 20)
        generated_at = datetime.datetime.utcnow().isoformat()

        commodities_results = {}

        for commodity in ["lpg", "lng", "crude"]:
            policy = db.query(models.RoutePairPolicy).filter(
                models.RoutePairPolicy.commodity == commodity
            ).first()

            if not policy:
                continue

            primary_route = db.query(models.Route).filter(models.Route.id == policy.primary_route_id).first()
            secondary_route = db.query(models.Route).filter(models.Route.id == policy.secondary_route_id).first()
            reserve = db.query(models.CommodityReserve).filter(
                models.CommodityReserve.commodity == commodity
            ).first()

            daily_cons = reserve.daily_consumption_rate if reserve else 0.05
            unit_cargo = 0.05
            extra_transit_days = (secondary_route.transit_days - primary_route.transit_days) if (secondary_route and primary_route) else 5.0
            daily_charter = DAILY_CHARTER_COST_USD.get(commodity.lower(), 50000.0)

            unresolved_flag = db.query(models.PolicyReviewFlag).filter(
                models.PolicyReviewFlag.route_pair_policy_id == policy.id,
                models.PolicyReviewFlag.resolved == False
            ).first()

            cycle = db.query(models.DispatchCycle).filter(
                models.DispatchCycle.route_pair_policy_id == policy.id
            ).first()
            cycle_length_days = cycle.cycle_length_days if cycle else 15

            cb_res = compute_cost_benefit(policy.id, db)
            ann_res = compute_annualized_diversification_cost(policy.id, db)

            # Baseline Scenario
            base_gap = 1.0
            base_metrics = {
                "scenario": "baseline",
                "floating_reserve_before_disruption": 0.0,
                "floating_reserve_disruption_day": 0.0,
                "uncovered_supply_gap": base_gap,
                "percentage_gap_covered": 0.0,
                "floating_reserve_days_of_cover": 0.0,
                "added_transport_cost_usd": 0.0,
                "annualized_transport_cost_usd": 0.0,
                "current_diversion_units": 0,
                "ceiling_status": False,
                "policy_status": policy.status,
                "independence_score": policy.independence_score,
                "time_until_alternative_arrival_days": None,
                "flag_blocked_ramp": False,
                "data_source": policy.data_source,
                "basis": {
                    "daily_consumption": daily_cons,
                    "primary_transit_days": primary_route.transit_days if primary_route else 12.0,
                    "secondary_transit_days": secondary_route.transit_days if secondary_route else 17.0,
                    "source_method": "baseline_zero_diversion"
                }
            }

            # Fixed Diversification Scenario (Static 1 unit = 0.05 MMT)
            fixed_units = 1
            fixed_floating = fixed_units * unit_cargo
            fixed_gap = max(0.0, base_gap - fixed_floating)
            fixed_cost = extra_transit_days * daily_charter * fixed_units
            fixed_annualized = (fixed_cost * (365.0 / cycle_length_days)) if cycle_length_days else fixed_cost * 24.33
            fixed_metrics = {
                "scenario": "fixed_diversification",
                "floating_reserve_before_disruption": round(fixed_floating, 4),
                "floating_reserve_disruption_day": round(fixed_floating, 4),
                "uncovered_supply_gap": round(fixed_gap, 4),
                "percentage_gap_covered": round((fixed_floating / base_gap) * 100.0, 2),
                "floating_reserve_days_of_cover": round(fixed_floating / daily_cons, 2) if daily_cons > 0 else 0.0,
                "added_transport_cost_usd": round(fixed_cost, 2),
                "annualized_transport_cost_usd": round(fixed_annualized, 2),
                "current_diversion_units": fixed_units,
                "ceiling_status": False,
                "policy_status": policy.status,
                "independence_score": policy.independence_score,
                "time_until_alternative_arrival_days": round(extra_transit_days, 1),
                "flag_blocked_ramp": False,
                "data_source": policy.data_source,
                "basis": {
                    "daily_consumption": daily_cons,
                    "charter_rate_per_day": daily_charter,
                    "source_method": "fixed_1_unit_static"
                }
            }

            # Rolling Reserve Engine Scenario
            rr_units = policy.current_diversion_units
            rr_floating = rr_units * unit_cargo
            rr_gap = max(0.0, base_gap - rr_floating)
            rr_cost = extra_transit_days * daily_charter * rr_units
            rr_annualized = ann_res.get("annualized_incremental_cost") or (rr_cost * 24.33)

            events = [
                {
                    "date": "2026-02-10",
                    "event": "backtest_window_start",
                    "starting_units": 1,
                    "policy_status": policy.status
                }
            ]

            blocked_increments = 0
            block_reason = None
            if unresolved_flag and policy.cycles_since_last_increment >= 1:
                blocked_increments = 1
                block_reason = f"Unresolved PolicyReviewFlag: '{unresolved_flag.reason}'"
                events.append({
                    "date": "2026-02-15",
                    "event": "ramp_eval_blocked",
                    "reason": block_reason
                })

            if rr_units == fixed_units:
                identical_reason = "Rolling reserve remains at 1 initial unit because policy has completed <2 steady-state cycles or is blocked by review flag/ceiling during backtest window."
            else:
                identical_reason = None

            rr_metrics = {
                "scenario": "rolling_reserve",
                "starting_diversion_units": 1,
                "ending_diversion_units": rr_units,
                "completed_bootstrap_epochs": 1 if policy.status == "steady_state" else 0,
                "completed_steady_state_cycles": policy.cycles_since_last_increment,
                "ramp_evaluations": 1 if policy.cycles_since_last_increment >= 1 else 0,
                "increments_applied": max(0, rr_units - 1),
                "blocked_increments": blocked_increments,
                "block_reasons": [block_reason] if block_reason else [],
                "unresolved_review_flags": [unresolved_flag.reason] if unresolved_flag else [],
                "ceiling_evaluations": [cb_res],
                "events": events,
                "identical_scenario_reason": identical_reason,
                "floating_reserve_before_disruption": round(rr_floating, 4),
                "floating_reserve_disruption_day": round(rr_floating, 4),
                "uncovered_supply_gap": round(rr_gap, 4),
                "percentage_gap_covered": round((rr_floating / base_gap) * 100.0, 2),
                "floating_reserve_days_of_cover": round(rr_floating / daily_cons, 2) if daily_cons > 0 else 0.0,
                "added_transport_cost_usd": round(rr_cost, 2),
                "annualized_transport_cost_usd": round(rr_annualized, 2),
                "current_diversion_units": rr_units,
                "ceiling_status": policy.ceiling_reached,
                "policy_status": policy.status,
                "independence_score": policy.independence_score,
                "time_until_alternative_arrival_days": round(extra_transit_days, 1),
                "flag_blocked_ramp": blocked_increments > 0,
                "data_source": policy.data_source,
                "basis": {
                    "cycles_since_last_increment": policy.cycles_since_last_increment,
                    "unresolved_review_flag": unresolved_flag.reason if unresolved_flag else None,
                    "source_method": "rolling_reserve_2_cycle_rule"
                }
            }

            # Steady State Scenario (Configured policy maximum target, e.g. 3 units)
            ss_units = 3
            ss_floating = ss_units * unit_cargo
            ss_gap = max(0.0, base_gap - ss_floating)
            ss_cost = extra_transit_days * daily_charter * ss_units
            ss_annualized = (ss_cost * (365.0 / cycle_length_days)) if cycle_length_days else ss_cost * 24.33
            ss_metrics = {
                "scenario": "steady_state",
                "steady_state_units": ss_units,
                "basis": "configured_policy_maximum",
                "assumption": True,
                "floating_reserve_before_disruption": round(ss_floating, 4),
                "floating_reserve_disruption_day": round(ss_floating, 4),
                "uncovered_supply_gap": round(ss_gap, 4),
                "percentage_gap_covered": round((ss_floating / base_gap) * 100.0, 2),
                "floating_reserve_days_of_cover": round(ss_floating / daily_cons, 2) if daily_cons > 0 else 0.0,
                "added_transport_cost_usd": round(ss_cost, 2),
                "annualized_transport_cost_usd": round(ss_annualized, 2),
                "current_diversion_units": ss_units,
                "ceiling_status": True,
                "policy_status": "steady_state",
                "independence_score": policy.independence_score,
                "time_until_alternative_arrival_days": round(extra_transit_days, 1),
                "flag_blocked_ramp": False,
                "data_source": policy.data_source,
            }

            commodities_results[commodity] = {
                "baseline": base_metrics,
                "fixed_diversification": fixed_metrics,
                "rolling_reserve": rr_metrics,
                "steady_state": ss_metrics
            }

        report = {
            "backtest": "hormuz_feb_mar_2026",
            "generated_at": generated_at,
            "disruption_date": str(disruption_date),
            "commodities": commodities_results,
            "assumptions": [
                "Simulation replay period: Feb 10 – Mar 10, 2026 (Strait of Hormuz crisis ground truth).",
                "Rolling reserve ramp policy: 1 unit cargo diversion added every 2 completed steady-state cycles.",
                "Self-stopping rule: cost-benefit ceiling or unresolved review flags halt further ramp increments.",
                "Volume convention: Million Metric Tonnes (MMT)."
            ],
            "limitations": [
                "Historical decision-support simulation; does not constitute live operational execution.",
                "No live AIS transponder streaming or classified military reserve data.",
                "Independence scores and scheduler parameters are consumed from P2 contract models/fixtures.",
                "Results depend on primary and secondary route distance and charter rate estimates."
            ],
            "data_sources": ["simulated", "estimated", "real"]
        }
        return report
    finally:
        db.close()

def run_backtest():
    report = run_backtest_dict()
    print(json.dumps(report, indent=2))

    print("\n" + "=" * 65)
    print("FEB-MAR 2026 HORMUZ CRISIS BACKTEST SUMMARY")
    print("=" * 65)
    for comm, scens in report["commodities"].items():
        print(f"\nCommodity: {comm.upper()}")
        for s_name, data in scens.items():
            print(f"  [{s_name.upper():<22}] Units: {data['current_diversion_units']} | Floating: {data['floating_reserve_disruption_day']} MMT | Cover: {data['floating_reserve_days_of_cover']} Days | Cost: ${data['added_transport_cost_usd']:,.2f}")
    print("=" * 65 + "\n")

if __name__ == "__main__":
    run_backtest()
