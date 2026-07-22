#!/usr/bin/env python3
"""
Pitch-Ready Rolling Reserve Economic Summary Generator.
Generates structured economic summary reports and physical reserve comparisons.
"""

import json
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.main import (
    get_rolling_reserve_status,
    compute_floating_reserve_days_of_cover,
    compute_cost_benefit,
    compute_annualized_diversification_cost,
    compare_rolling_reserve_with_physical
)
from app import models

def generate_economic_summary():
    db: Session = SessionLocal()
    try:
        report = {
            "title": "Rolling Reserve Engine Pitch-Ready Economic Summary",
            "commodities": {}
        }

        for commodity in ["lpg", "lng", "crude"]:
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
            prim_cost_tot = 0.0
            sec_cost_tot = 0.0
            policy_summaries = []

            for p in policies:
                cb = compute_cost_benefit(p.id, db)
                ann = compute_annualized_diversification_cost(p.id, db)

                tot_inc_cost += cb["incremental_cost"]
                prim_cost_tot += cb["primary_route_total_cost"]
                sec_cost_tot += cb["secondary_route_total_cost"]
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
            daily_cons = doc_res.get("basis", {}).get("daily_consumption")
            c_res_day = round(tot_inc_cost / (tot_mmt / daily_cons), 2) if (daily_cons and daily_cons > 0 and tot_mmt > 0) else None

            phys_bench = compare_rolling_reserve_with_physical(commodity, tot_mmt, tot_annual_cost)

            comm_summary = {
                "commodity": commodity,
                "floating_reserve_mmt": round(tot_mmt, 4),
                "floating_reserve_tonnes": round(tot_tonnes, 2),
                "days_of_cover": days_cover,
                "primary_route_cost": round(prim_cost_tot, 2),
                "secondary_route_cost": round(sec_cost_tot, 2),
                "incremental_cost_per_dispatch": round(tot_inc_cost, 2),
                "annualized_incremental_cost": round(tot_annual_cost, 2),
                "cost_per_floating_tonne": c_flt_tonne,
                "cost_per_reserve_day": c_res_day,
                "physical_reserve_benchmark": phys_bench,
                "pitch_statement": "Rolling reserves provide an immediately deployable, asset-light layer of resilience that complements physical storage.",
                "limitations": [
                    "Historical simulation and estimated transport cost rates.",
                    "Does not constitute live operational or financial advice.",
                    "Independence scores and schedule cycles are consumed from P2 outputs."
                ],
                "policies": policy_summaries
            }
            report["commodities"][commodity] = comm_summary

        print(json.dumps(report, indent=2))

        print("\n" + "=" * 70)
        print("ROLLING RESERVE ENGINE — PITCH-READY ECONOMIC SUMMARY")
        print("=" * 70)
        for comm, data in report["commodities"].items():
            print(f"\nCOMMODITY: {comm.upper()}")
            print(f"  Floating Reserve: {data['floating_reserve_mmt']} MMT ({data['floating_reserve_tonnes']:,.0f} Tonnes) | Cover: {data['days_of_cover']} Days")
            print(f"  Incremental Cost / Dispatch: ${data['incremental_cost_per_dispatch']:,.2f} | Annualized: ${data['annualized_incremental_cost']:,.2f}")
            if data['physical_reserve_benchmark']['available']:
                pb = data['physical_reserve_benchmark']
                print(f"  Physical Benchmark ({pb['benchmark_name']}):")
                print(f"    Equiv Capital Cost: ${pb['equivalent_capital_cost']:,.2f} | Annualized Capital: ${pb['annualized_equivalent_capital_cost']:,.2f}")
            print(f"  Pitch Statement: \"{data['pitch_statement']}\"")
        print("=" * 70 + "\n")

        return report
    finally:
        db.close()

if __name__ == "__main__":
    generate_economic_summary()
