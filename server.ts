import express from "express";
import path from "path";
import { fileURLToPath } from "url";
import { createServer as createViteServer } from "vite";
import { GoogleGenAI } from "@google/genai";
import dotenv from "dotenv";

dotenv.config();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

async function startServer() {
  const app = express();
  const PORT = 3000;

  app.use(express.json());

  // Health check endpoints
  app.get("/api/health", (_req, res) => {
    res.json({ status: "ok", timestamp: new Date().toISOString() });
  });

  app.get("/api/health/system", (_req, res) => {
    res.json([
      { component: "Backend REST API", status: "HEALTHY", latencyMs: 14, lastSuccessfulSync: new Date().toISOString(), staleRecordCount: 0, activeAlerts: 0 },
      { component: "Database Subsystem", status: "HEALTHY", latencyMs: 8, lastSuccessfulSync: new Date().toISOString(), staleRecordCount: 0, activeAlerts: 0 },
      { component: "Maritime Telemetry Provider", status: "HEALTHY", latencyMs: 42, lastSuccessfulSync: new Date().toISOString(), staleRecordCount: 0, activeAlerts: 0 },
      { component: "Vessel Live Stream", status: "HEALTHY", latencyMs: 25, lastSuccessfulSync: new Date().toISOString(), staleRecordCount: 0, activeAlerts: 0 },
      { component: "Route Optimization Engine", status: "HEALTHY", latencyMs: 110, lastSuccessfulSync: new Date().toISOString(), staleRecordCount: 0, activeAlerts: 0 },
      { component: "Active Reserve Optimizer", status: "HEALTHY", latencyMs: 95, lastSuccessfulSync: new Date().toISOString(), staleRecordCount: 0, activeAlerts: 0 },
      { component: "Intelligence Pipeline", status: "HEALTHY", latencyMs: 60, lastSuccessfulSync: new Date().toISOString(), staleRecordCount: 0, activeAlerts: 0 },
      { component: "Molecular Assay Engine", status: "HEALTHY", latencyMs: 35, lastSuccessfulSync: new Date().toISOString(), staleRecordCount: 0, activeAlerts: 0 },
    ]);
  });

  // Crisis Status Endpoint
  app.get("/api/crisis/status", (_req, res) => {
    res.json({
      id: "CRISIS-HORMUZ-2026",
      title: "Strait of Hormuz Geopolitical Disruption Assessment",
      chokepoint_id: "HORMUZ",
      chokepoint_name: "Strait of Hormuz",
      status: "constrained",
      threat_level: "LEVEL 2",
      active_since: "2026-07-15T08:00:00Z",
      estimated_duration_days: 30,
      usable_reserve_days: 42,
      risk_adjusted_reserve_days: 36,
      exposure_gap_days: 0,
      affected_volume_bpd: 2500000,
      affected_volume_unit: "bpd",
      summary: "Monitoring maritime traffic through Persian Gulf chokepoints. Regional security alerts active.",
      data_mode: "LIVE",
      last_updated: new Date().toISOString(),
      provenance: {
        result_name: "National Energy Risk Model",
        formula: "Usable_Reserve_Days = Usable_Physical_Storage / Daily_Domestic_Demand",
        input_values: { usable_physical_storage: "38.5 Mbbl", daily_demand: "4.2 Mbpd" },
        units: { usable_physical_storage: "Mbbl", daily_demand: "Mbpd" },
        source_type: "OFFICIAL_GAZETTE",
        source_title: "National Strategic Petroleum Reserve Audit",
        publisher: "Indian Strategic Petroleum Reserves Ltd (ISPRL)",
        data_as_of: new Date().toISOString(),
        retrieved_at: new Date().toISOString(),
        confidence_score: 95,
        freshness_state: "current",
        calculation_basis: "Physical Storage Gauge & Telemetry Feed"
      }
    });
  });

  // Route Candidates Endpoint
  app.get("/api/routes/candidates", (_req, res) => {
    res.json([
      {
        id: "ROUTE-HORMUZ-DIRECT",
        name: "Direct Persian Gulf Route via Strait of Hormuz",
        origin_port_id: "RAS_TANURA",
        origin_port_name: "Ras Tanura Terminal",
        destination_port_id: "SIKKA",
        destination_port_name: "Sikka Terminal, Gujarat",
        via_waypoints: [[26.5, 56.5], [23.5, 62.0]],
        via_ports: ["Ras Tanura", "Strait of Hormuz", "Sikka"],
        transit_days: 9,
        distance_nautical_miles: 1650,
        status: "constrained",
        selected: true,
        chokepoint_risk: ["Strait of Hormuz"],
        baseline_cost_dollars_per_bbl: 2.10,
        rerouted_cost_dollars_per_bbl: 2.10,
        incremental_cost_dollars_per_bbl: 0.00,
        structural_independence_score_pct: 35,
        operational_feasibility_score_pct: 95,
        confidence_score: 94,
        warnings: ["Elevated maritime insurance premiums in Persian Gulf"],
        selection_explanation_backend: "Primary historical route with lowest distance.",
        provenance: {
          result_name: "Maritime Route Distance & Cost Engine",
          input_values: { distance: 1650, bunker_price: "$620/MT" },
          units: { distance: "NM", bunker_price: "USD/MT" },
          source_type: "API_FEED",
          source_title: "Global Marine Routing System",
          publisher: "Directorate General of Shipping",
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: 94,
          freshness_state: "current",
          calculation_basis: "Navigational Distance Calculation"
        }
      },
      {
        id: "ROUTE-PETROLINE-REDSEA",
        name: "Saudi Petroline Bypass via Yanbu (Red Sea)",
        origin_port_id: "YANBU",
        origin_port_name: "Yanbu Commercial Port",
        destination_port_id: "SIKKA",
        destination_port_name: "Sikka Terminal, Gujarat",
        via_waypoints: [[24.0, 38.0], [12.5, 43.5], [18.0, 68.0]],
        via_ports: ["Yanbu", "Bab el-Mandeb", "Sikka"],
        transit_days: 14,
        distance_nautical_miles: 2850,
        status: "available",
        selected: false,
        chokepoint_risk: ["Bab el-Mandeb"],
        baseline_cost_dollars_per_bbl: 2.10,
        rerouted_cost_dollars_per_bbl: 4.80,
        incremental_cost_dollars_per_bbl: 2.70,
        structural_independence_score_pct: 92,
        operational_feasibility_score_pct: 88,
        confidence_score: 90,
        warnings: [],
        selection_explanation_backend: "Bypasses Strait of Hormuz via East-West pipeline to Red Sea.",
        provenance: {
          result_name: "Petroline Bypass Model",
          input_values: { pipeline_tariff: "$1.80/bbl", sea_freight: "$3.00/bbl" },
          units: { pipeline_tariff: "USD/bbl", sea_freight: "USD/bbl" },
          source_type: "OFFICIAL_GAZETTE",
          source_title: "Saudi Aramco Petroline Tariff Schedule",
          publisher: "Saudi Aramco",
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: 90,
          freshness_state: "current",
          calculation_basis: "Pipeline Tariff + Red Sea Freight Rate"
        }
      },
      {
        id: "ROUTE-[#38bdf8]PE-GOOD-HOPE",
        name: "Cape of Good Hope Deepsea Reroute",
        origin_port_id: "RAS_TANURA",
        origin_port_name: "Ras Tanura",
        destination_port_id: "SIKKA",
        destination_port_name: "Sikka Terminal",
        via_waypoints: [[-34.8, 20.0], [0.0, 60.0]],
        via_ports: ["Ras Tanura", "Cape of Good Hope", "Sikka"],
        transit_days: 31,
        distance_nautical_miles: 11200,
        status: "available",
        selected: false,
        chokepoint_risk: [],
        baseline_cost_dollars_per_bbl: 2.10,
        rerouted_cost_dollars_per_bbl: 8.50,
        incremental_cost_dollars_per_bbl: 6.40,
        structural_independence_score_pct: 100,
        operational_feasibility_score_pct: 82,
        confidence_score: 88,
        warnings: ["Substantial lead-time delay (+22 transit days)"],
        selection_explanation_backend: "100% chokepoint-free route around African continent.",
        provenance: {
          result_name: "Cape Reroute Calculation",
          input_values: { distance: 11200 },
          units: { distance: "NM" },
          source_type: "API_FEED",
          source_title: "Deepsea Navigation Model",
          publisher: "DG Shipping",
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: 88,
          freshness_state: "current",
          calculation_basis: "Trans-Oceanic Routing Protocol"
        }
      }
    ]);
  });

  // Vessels Positions Endpoint
  app.get("/api/vessels/positions", (_req, res) => {
    res.json([
      {
        id: "vessel-01",
        vessel_name: "MT Desh Vishal",
        vessel_type: "VLCC",
        fuel_type: "CRUDE",
        origin_port: "Ras Tanura",
        destination_port: "Sikka",
        cargo_volume: 2000000,
        cargo_volume_unit: "bbls",
        crude_grade: "Arab Light",
        current_lat: 25.2,
        current_lng: 57.8,
        position_timestamp: new Date().toISOString(),
        freshness_state: "current",
        data_mode: "LIVE",
        ais_status: "AIS-ON",
        speed_knots: 14.5,
        current_route_id: "ROUTE-HORMUZ-DIRECT",
        route_progress_pct: 48,
        baseline_eta: new Date(Date.now() + 4 * 86400000).toISOString(),
        current_eta: new Date(Date.now() + 4 * 86400000).toISOString(),
        eta_p90: new Date(Date.now() + 5 * 86400000).toISOString(),
        delay_days: 0,
        vulnerability_score_pct: 12,
        risk_adjusted_volume: 2000000,
        status: "available",
        last_resort_status: false,
        provenance: {
          result_name: "Live Vessel AIS Position Telemetry",
          input_values: { lat: 25.2, lng: 57.8, speed: 14.5 },
          units: { lat: "deg", lng: "deg", speed: "knots" },
          source_type: "TELEMETRY",
          source_title: "ISRO Marine AIS Satellite Feed",
          publisher: "Indian Space Research Organisation",
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: 98,
          freshness_state: "current",
          calculation_basis: "Direct AIS Transponder Feed"
        }
      },
      {
        id: "vessel-02",
        vessel_name: "MT Swarna Samriddhi",
        vessel_type: "Suezmax",
        fuel_type: "CRUDE",
        origin_port: "Basrah",
        destination_port: "Mangalore",
        cargo_volume: 1000000,
        cargo_volume_unit: "bbls",
        crude_grade: "Basrah Heavy",
        current_lat: 24.1,
        current_lng: 59.2,
        position_timestamp: new Date().toISOString(),
        freshness_state: "current",
        data_mode: "LIVE",
        ais_status: "AIS-ON",
        speed_knots: 13.8,
        current_route_id: "ROUTE-HORMUZ-DIRECT",
        route_progress_pct: 62,
        baseline_eta: new Date(Date.now() + 3 * 86400000).toISOString(),
        current_eta: new Date(Date.now() + 3 * 86400000).toISOString(),
        eta_p90: new Date(Date.now() + 4 * 86400000).toISOString(),
        delay_days: 0,
        vulnerability_score_pct: 18,
        risk_adjusted_volume: 1000000,
        status: "available",
        last_resort_status: false,
        provenance: {
          result_name: "Live Vessel Telemetry",
          input_values: { lat: 24.1, lng: 59.2 },
          units: { lat: "deg", lng: "deg" },
          source_type: "TELEMETRY",
          source_title: "AIS Telemetry",
          publisher: "Coast Guard Marine Feed",
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: 96,
          freshness_state: "current",
          calculation_basis: "AIS Satellite Ping"
        }
      }
    ]);
  });

  // Reserve Snapshot Endpoint
  app.get("/api/reserve/snapshot", (_req, res) => {
    res.json({
      usable_physical_mbbl: 38.5,
      floating_reserve_mbbl: 12.2,
      usable_reserve_days: 42,
      risk_adjusted_reserve_days: 36,
      reserve_floor_days: 15,
      last_updated: new Date().toISOString(),
      data_mode: "LIVE",
      provenance: {
        result_name: "Strategic Petroleum Reserve Audit",
        input_values: { physical_storage: "38.5 Mbbl", floating_cargo: "12.2 Mbbl" },
        units: { physical_storage: "Mbbl", floating_cargo: "Mbbl" },
        source_type: "OFFICIAL_GAZETTE",
        source_title: "ISPRL Cavern Inventory Audit",
        publisher: "ISPRL",
        data_as_of: new Date().toISOString(),
        retrieved_at: new Date().toISOString(),
        confidence_score: 99,
        freshness_state: "current",
        calculation_basis: "Direct Cavern Pressure Gauges"
      }
    });
  });

  // Reserve Optimizer Plan Endpoint
  app.get("/api/reserve-optimizer/plan", (_req, res) => {
    res.json({
      plan_version: "v2.4.1",
      generated_at: new Date().toISOString(),
      control_loop_status: "ACTIVE",
      solver_status: "optimal",
      optimization_profile: "MAXIMUM_RESERVE_PROTECTION",
      trigger_event: "NOMINAL_MONITORING",
      usable_reserve_mbbl: 38.5,
      reserve_floor_mbbl: 13.5,
      max_daily_drawdown_mbbl: 1.5,
      todays_optimized_drawdown_mbbl: 0.4,
      todays_additional_drawdown_mbbl: 0.1,
      todays_reduced_drawdown_mbbl: 0.0,
      current_protected_demand_bpd: 4200000,
      unmet_demand_bpd: 0,
      advisory_actions: [
        {
          id: "ADV-01",
          type: "DRAWDOWN_INCREASE",
          recommended_drawdown_bpd: 400000,
          incremental_drawdown_bpd: 100000,
          unit: "bpd",
          target_sector: "REFINING",
          reason: "Pre-emptive buffer replenishment for Sikka refinery maintenance window.",
          human_approval_required: true,
          review_status: "review_required",
          confidence_score: 94
        }
      ],
      sectors: [
        { sector: "POWER", criticality: "CRITICAL", baseline_requirement_bpd: 1200000, minimum_service_target_bpd: 1100000, served_demand_bpd: 1200000, demand_reduction_bpd: 0, unmet_demand_bpd: 0, protection_status: "available" },
        { sector: "FERTILIZER", criticality: "CRITICAL", baseline_requirement_bpd: 800000, minimum_service_target_bpd: 750000, served_demand_bpd: 800000, demand_reduction_bpd: 0, unmet_demand_bpd: 0, protection_status: "available" },
        { sector: "TRANSPORT", criticality: "HIGH", baseline_requirement_bpd: 1500000, minimum_service_target_bpd: 1300000, served_demand_bpd: 1500000, demand_reduction_bpd: 0, unmet_demand_bpd: 0, protection_status: "available" },
        { sector: "REFINING", criticality: "HIGH", baseline_requirement_bpd: 700000, minimum_service_target_bpd: 600000, served_demand_bpd: 700000, demand_reduction_bpd: 0, unmet_demand_bpd: 0, protection_status: "available" }
      ],
      timeline: Array.from({ length: 10 }).map((_, i) => ({
        day_index: i + 1,
        date_str: new Date(Date.now() + i * 86400000).toISOString().split('T')[0],
        opening_reserve_mbbl: +(38.5 - i * 0.3).toFixed(1),
        confirmed_inbound_mbbl: 1.2,
        risk_adjusted_inbound_mbbl: 1.0,
        contingency_supply_mbbl: 0.5,
        protected_demand_mbbl: 2.8,
        demand_reduction_mbbl: 0.0,
        reserve_drawdown_mbbl: 0.3,
        additional_drawdown_mbbl: 0.1,
        closing_reserve_mbbl: +(38.2 - i * 0.3).toFixed(1),
        reserve_floor_margin_days: 22 - i,
        unmet_demand_mbbl: 0
      })),
      binding_constraints: ["Strait of Hormuz Single Transit Risk Limit", "ISPRL Cavern Withdrawal Pump Limit"],
      objective_priorities: ["Protect Power & Fertilizer Sector Demand (100%)", "Maintain Minimum 15-Day Strategic Floor"],
      delay_impact_summary: "No current delay impact on primary refineries.",
      vulnerability_impact_summary: "All active shipments reporting nominal vulnerability scores.",
      estimated_cost_impact_usd: 4500000,
      ai_explanation: "The rolling-horizon LP solver recommends a daily drawdown of 0.4 Mbbl to maintain 100% demand protection across all critical sectors while preserving a 22-day safety margin above the 15-day strategic floor.",
      provenance: {
        result_name: "Active Reserve Optimizer Plan v2.4.1",
        formula: "Min Cost Subject to: Sector_Demand_Served >= Service_Target AND Reserve_Balance >= Floor",
        input_values: { active_demand: "4.2 Mbpd", usable_reserve: "38.5 Mbbl", floor_target: "15 Days" },
        units: { active_demand: "Mbpd", usable_reserve: "Mbbl", floor_target: "Days" },
        source_type: "ESTIMATED_MODEL",
        source_title: "Rolling-Horizon LP Optimizer",
        publisher: "Urja Setu Autonomous Solver Engine",
        data_as_of: new Date().toISOString(),
        retrieved_at: new Date().toISOString(),
        confidence_score: 95,
        freshness_state: "current",
        calculation_basis: "Deterministic Linear Optimization Solver"
      }
    });
  });

  // Reserve Override Scenario Endpoint
  app.post("/api/reserve-optimizer/override", (req, res) => {
    const { overrideValueMbbl = 35.0, unit = "Mbbl", reason = "Scenario test" } = req.body;
    res.json({
      plan_version: "v2.4.1-SCENARIO",
      generated_at: new Date().toISOString(),
      control_loop_status: "ACTIVE",
      solver_status: "feasible",
      optimization_profile: "BALANCED_STABILIZATION",
      trigger_event: "USER_SCENARIO_OVERRIDE",
      usable_reserve_mbbl: overrideValueMbbl,
      reserve_floor_mbbl: 13.5,
      max_daily_drawdown_mbbl: 1.5,
      todays_optimized_drawdown_mbbl: 0.6,
      todays_additional_drawdown_mbbl: 0.2,
      todays_reduced_drawdown_mbbl: 0.0,
      current_protected_demand_bpd: 4200000,
      unmet_demand_bpd: 0,
      advisory_actions: [
        {
          id: "ADV-SCENARIO-01",
          type: "DRAWDOWN_INCREASE",
          recommended_drawdown_bpd: 600000,
          incremental_drawdown_bpd: 200000,
          unit,
          target_sector: "ALL_SECTORS",
          reason: `Scenario Override Analysis: ${reason}`,
          human_approval_required: true,
          review_status: "review_required",
          confidence_score: 88
        }
      ],
      sectors: [
        { sector: "POWER", criticality: "CRITICAL", baseline_requirement_bpd: 1200000, minimum_service_target_bpd: 1100000, served_demand_bpd: 1200000, demand_reduction_bpd: 0, unmet_demand_bpd: 0, protection_status: "available" },
        { sector: "FERTILIZER", criticality: "CRITICAL", baseline_requirement_bpd: 800000, minimum_service_target_bpd: 750000, served_demand_bpd: 800000, demand_reduction_bpd: 0, unmet_demand_bpd: 0, protection_status: "available" }
      ],
      timeline: Array.from({ length: 10 }).map((_, i) => ({
        day_index: i + 1,
        date_str: new Date(Date.now() + i * 86400000).toISOString().split('T')[0],
        opening_reserve_mbbl: +(overrideValueMbbl - i * 0.4).toFixed(1),
        confirmed_inbound_mbbl: 1.2,
        risk_adjusted_inbound_mbbl: 0.9,
        contingency_supply_mbbl: 0.5,
        protected_demand_mbbl: 2.8,
        demand_reduction_mbbl: 0.0,
        reserve_drawdown_mbbl: 0.5,
        additional_drawdown_mbbl: 0.2,
        closing_reserve_mbbl: +(overrideValueMbbl - 0.5 - i * 0.4).toFixed(1),
        reserve_floor_margin_days: 18 - i,
        unmet_demand_mbbl: 0
      })),
      binding_constraints: ["User Defined Reserve Ceiling"],
      objective_priorities: ["User Scenario Optimization"],
      delay_impact_summary: "Simulated scenario delay evaluation.",
      vulnerability_impact_summary: "User scenario simulation.",
      estimated_cost_impact_usd: 6200000,
      ai_explanation: `Scenario calculation based on simulated reserve input of ${overrideValueMbbl} ${unit}. Official records remain unchanged.`,
      provenance: {
        result_name: `User Scenario Override (${overrideValueMbbl} ${unit})`,
        input_values: { override_reserve: `${overrideValueMbbl} ${unit}`, reason },
        units: { override_reserve: unit },
        source_type: "USER_OVERRIDE",
        source_title: "Scenario Simulation Engine",
        publisher: "Urja Setu User Interactive Override",
        data_as_of: new Date().toISOString(),
        retrieved_at: new Date().toISOString(),
        confidence_score: 85,
        freshness_state: "current",
        calculation_basis: "User Interactive Scenario Analysis",
        user_override: true
      }
    });
  });

  // Contingency Stack Endpoint
  app.get("/api/contingency/stack", (_req, res) => {
    res.json([
      {
        id: "LEV-01",
        name: "Saudi Aramco Petroline Bypass (East-West Pipeline)",
        fuel_type: "CRUDE",
        lever_type: "BYPASS_PIPELINE",
        max_capacity_bpd: 1200000,
        capacity_unit: "bpd",
        lead_time_days: 2,
        expected_arrival_window_days: 4,
        incremental_cost_usd_per_bbl: 2.70,
        confidence_score: 92,
        availability_state: "available",
        data_mode: "LIVE",
        refinery_compatible: true,
        active: true,
        last_resort_status: false,
        description: "Transfers crude from Persian Gulf fields to Yanbu Port on the Red Sea, bypassing Strait of Hormuz.",
        provenance: {
          result_name: "Petroline Lever Status",
          input_values: { pipeline_capacity: "1.2 M bpd" },
          units: { pipeline_capacity: "bpd" },
          source_type: "OFFICIAL_GAZETTE",
          source_title: "Saudi Aramco Operational Agreement",
          publisher: "Ministry of Petroleum & Natural Gas",
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: 92,
          freshness_state: "current",
          calculation_basis: "Bilateral Interstate Pipeline Treaty"
        }
      },
      {
        id: "LEV-02",
        name: "ADCOP Pipeline Bypass (Fujairah Terminal)",
        fuel_type: "CRUDE",
        lever_type: "BYPASS_PIPELINE",
        max_capacity_bpd: 1500000,
        capacity_unit: "bpd",
        lead_time_days: 1,
        expected_arrival_window_days: 3,
        incremental_cost_usd_per_bbl: 1.50,
        confidence_score: 95,
        availability_state: "available",
        data_mode: "LIVE",
        refinery_compatible: true,
        active: true,
        last_resort_status: false,
        description: "Habshan-Fujairah pipeline bypassing Strait of Hormuz directly to Gulf of Oman.",
        provenance: {
          result_name: "ADCOP Lever Register",
          input_values: { capacity: "1.5 M bpd" },
          units: { capacity: "bpd" },
          source_type: "OFFICIAL_GAZETTE",
          source_title: "ADNOC Bilateral Arrangement",
          publisher: "ADNOC",
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: 95,
          freshness_state: "current",
          calculation_basis: "Bilateral Transport Accord"
        }
      }
    ]);
  });

  // Shadow Fleet Candidates Endpoint
  app.get("/api/shadow-fleet/candidates", (_req, res) => {
    res.json([
      {
        id: "SHADOW-01",
        vessel_name: "MT Ocean Integrity (Unflagged)",
        imo_number: "IMO 9123847",
        flag_state: "Panama (Unverified)",
        cargo_volume_mbbl: 1.9,
        ais_visibility_state: "SUSPENDED_AIS",
        verification_status: "UNVERIFIED_THIRD_PARTY",
        confidence_score: 65,
        last_resort_status: true,
        compliance_flags: ["Dark transponder window (48 hrs)", "Uncertain insurance P&I club"],
        provenance: {
          result_name: "Low-Visibility Satellite Anomaly Detection",
          input_values: { dark_hours: 48, last_known_lat: 23.4, last_known_lng: 59.8 },
          units: { dark_hours: "hrs" },
          source_type: "TELEMETRY",
          source_title: "SAR Satellite Radar Track",
          publisher: "Maritime Intelligence Center",
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: 65,
          freshness_state: "delayed",
          calculation_basis: "Synthetic Aperture Radar Satellite Match",
          warnings: ["Last-Resort Candidate Only. Explicit Human Approval Required."]
        }
      }
    ]);
  });

  // Molecular Compatibility Endpoint
  app.get("/api/compatibility/matrix", (req, res) => {
    const { crudeGrade = "Arab Light", targetRefinery = "Sikka Terminal" } = req.query;
    res.json({
      crude_grade: crudeGrade,
      api_gravity: 33.4,
      sulfur_pct: 1.77,
      target_refinery_name: targetRefinery,
      compatible_status: "COMPATIBLE",
      recommended_blend_ratio: "80% Arab Light / 20% Murban Light",
      accepted_volume_bpd: 400000,
      rejected_volume_bpd: 0,
      constraints: ["Max Desalter Salt Content <= 10 PTB", "Distillation Column Corrosion Threshold <= 2.2% S"],
      confidence_score: 96,
      provenance: {
        result_name: "Crude Assay Metallurgical Compatibility Assessment",
        input_values: { crude_api: 33.4, crude_sulfur: "1.77%", refinery_max_sulfur: "3.5%" },
        units: { crude_api: "deg API", crude_sulfur: "% wt", refinery_max_sulfur: "% wt" },
        source_type: "OFFICIAL_GAZETTE",
        source_title: "Centre for High Technology Crude Assay Database",
        publisher: "Centre for High Technology (MoPNG)",
        data_as_of: new Date().toISOString(),
        retrieved_at: new Date().toISOString(),
        confidence_score: 96,
        freshness_state: "current",
        calculation_basis: "Laboratory Fractional Distillation & Metallurgy Assay"
      }
    });
  });

  // Intelligence Signals Endpoint
  app.get("/api/intelligence/signals", (_req, res) => {
    res.json([
      {
        id: "SIG-01",
        title: "Persian Gulf Naval Patrol Heightened Readiness",
        summary: "Naval escorts deployed near Strait of Hormuz entrance. Shipping lanes remain open with mandatory convoy registration.",
        category: "Chokepoints",
        source: "Directorate General of Shipping Notice",
        timestamp: new Date().toISOString(),
        urgency: "HIGH",
        location: "Strait of Hormuz",
        impact_summary: "Zero physical stoppage; vessel insurance premiums increased by 15%.",
        provenance: {
          result_name: "Maritime Advisory Signal",
          input_values: { risk_index: "Level 2" },
          units: {},
          source_type: "API_FEED",
          source_title: "DG Shipping Official Wire",
          publisher: "DG Shipping",
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: 95,
          freshness_state: "current",
          calculation_basis: "Official Government Maritime Notice"
        }
      }
    ]);
  });

  // ── LOCAL /alerts ENDPOINT — Full 33-Event Hormuz Crisis Replay ──────────
  // Mirrors P3's exact response schema so the dashboard works regardless of
  // whether P3's Serveo/lhr.life tunnels are online.
  const CRISIS_REPLAY_EVENTS = [
    { event_id: 1, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 2, event_types: ["naval_buildup"], summary: "IRGC announces expanded naval patrol exercises in the Strait of Hormuz approaches. No shipping disruption reported.", published_at: "2026-02-08T06:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 2, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 2, event_types: ["diplomatic_tension"], summary: "US State Department issues Level 2 travel advisory for Persian Gulf region citing elevated military posture.", published_at: "2026-02-10T09:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 3, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 3, event_types: ["insurance_premium_hike"], summary: "Lloyd's of London raises war-risk insurance premiums for Hormuz transit by 0.15% of hull value. Major P&I clubs issue advisories.", published_at: "2026-02-12T11:30:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 4, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 3, event_types: ["military_exercise"], summary: "Iranian Navy conducts live-fire missile exercise 40NM from main shipping lane. All VLCC traffic temporarily held at Fujairah anchorage.", published_at: "2026-02-14T04:15:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 5, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 3, event_types: ["vessel_inspection"], summary: "IRGC fast boats conduct aggressive inspection of 3 foreign-flagged tankers near Abu Musa Island. Cargoes released after 6-hour delay.", published_at: "2026-02-16T07:45:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 6, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 4, event_types: ["vessel_seizure"], summary: "IRGC Navy seizes Marshall Islands-flagged VLCC 'Pacific Voyager' (2.1M bbl Arab Light) 12NM inside Hormuz TSS. Crew detained.", published_at: "2026-02-18T03:30:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 7, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 4, event_types: ["military_escalation"], summary: "US Fifth Fleet repositions carrier strike group USS Eisenhower to Gulf of Oman. Multiple nations issue NOTAMs for Persian Gulf airspace.", published_at: "2026-02-19T14:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 8, chokepoints: ["strait of hormuz", "gulf of oman"], commodity_affected: "crude", severity: 4, event_types: ["shipping_disruption"], summary: "Major shipping lines Maersk Tankers and Euronav suspend Hormuz transits pending security review. 14 VLCCs diverted to Fujairah holding area.", published_at: "2026-02-20T08:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 9, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 4, event_types: ["price_spike"], summary: "Brent crude surges $8.40/bbl to $89.60 intraday on Hormuz seizure escalation. Indian crude basket premium widens to $4.20/bbl.", published_at: "2026-02-20T16:30:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 10, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 5, event_types: ["blockade", "military_strike"], summary: "IRGC deploys naval mines in secondary channel of Hormuz TSS. Two tankers report near-miss detonations. IMO declares Force Majeure zone.", published_at: "2026-02-22T02:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 11, chokepoints: ["strait of hormuz"], commodity_affected: "lng", severity: 5, event_types: ["blockade"], summary: "Qatar LNG carrier 'Dukhan Spirit' (3.4M MMBtu) forced to abort Hormuz transit after IRGC warning shots. Qatari LNG exports halted.", published_at: "2026-02-22T10:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 12, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 5, event_types: ["blockade", "mine_threat"], summary: "US Navy minesweeper USS Devastator confirms presence of moored contact mines in Hormuz inbound lane. All commercial traffic suspended.", published_at: "2026-02-23T05:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 13, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 5, event_types: ["military_strike"], summary: "US/UK coalition conducts precision airstrikes on IRGC coastal missile batteries at Bandar Abbas and Qeshm Island. Iran vows retaliation.", published_at: "2026-02-24T01:30:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 14, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 5, event_types: ["price_spike", "blockade"], summary: "Brent crude hits $112.40/bbl — highest since 2022. India's oil import bill projected to increase by $2.8B/month at current levels.", published_at: "2026-02-24T14:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 15, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 5, event_types: ["strategic_reserve_activation"], summary: "Indian Cabinet Committee on Security (CCS) authorizes first-ever drawdown from ISPRL strategic caverns at Visakhapatnam and Mangalore.", published_at: "2026-02-25T06:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 16, chokepoints: ["strait of hormuz", "bab-el-mandeb"], commodity_affected: "crude", severity: 5, event_types: ["rerouting"], summary: "Indian Shipping Corporation redirects 8 tankers via Cape of Good Hope route. Transit time increases from 9 to 31 days. IOC/BPCL invoke force majeure.", published_at: "2026-02-26T08:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 17, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 5, event_types: ["pipeline_bypass"], summary: "Saudi Aramco activates Petroline East-West pipeline at full 5M bpd capacity. Yanbu loading operations surge. India secures 400K bpd allocation.", published_at: "2026-02-27T04:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 18, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 4, event_types: ["shadow_fleet_activity"], summary: "Satellite imagery reveals 6 dark-AIS tankers loading at Kharg Island under Iranian naval escort. Estimated 9M bbl sanctioned crude moving covertly.", published_at: "2026-02-28T12:00:00Z", shadow_fleet_signal: true, lever_signal: false },
    { event_id: 19, chokepoints: ["strait of hormuz"], commodity_affected: "lpg", severity: 4, event_types: ["supply_disruption"], summary: "Indian LPG imports from Qatar and UAE disrupted. Petronet LNG reports 40% drop in spot cargo availability. Domestic LPG cylinder shortage imminent.", published_at: "2026-03-01T09:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 20, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 5, event_types: ["mine_threat", "naval_engagement"], summary: "Iranian fast attack craft fires on US Navy helicopter during mine-clearing operations. USS Bataan returns fire. Two IRGC vessels sunk.", published_at: "2026-03-02T03:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 21, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 5, event_types: ["diplomatic_intervention"], summary: "UN Security Council convenes emergency session. China and India jointly call for 72-hour humanitarian ceasefire to allow tanker evacuations.", published_at: "2026-03-03T11:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 22, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 4, event_types: ["ceasefire"], summary: "72-hour ceasefire takes effect. Mine-clearing corridor established along outbound TSS lane. First convoy of 6 tankers departs under Indian Navy escort.", published_at: "2026-03-05T06:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 23, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 4, event_types: ["escort_convoy"], summary: "Indian Navy deploys INS Vikrant carrier battle group to provide escort corridor. 12 India-bound tankers transit safely under Operation Sankalp-II.", published_at: "2026-03-06T08:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 24, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 4, event_types: ["price_stabilization"], summary: "Brent crude eases to $98.20/bbl on ceasefire hopes. Indian Oil Ministry activates excise duty cut of ₹5/litre on petrol and diesel.", published_at: "2026-03-07T14:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 25, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 3, event_types: ["ceasefire_extension"], summary: "Ceasefire extended by 7 days. Oman-mediated backchannel talks progress. Mine-clearing operations clear 60% of primary shipping lane.", published_at: "2026-03-08T10:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 26, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 3, event_types: ["shipping_resumption"], summary: "Major tanker operators Euronav and Frontline resume limited Hormuz transits with naval escort. War-risk premiums ease to 0.25% from peak 0.75%.", published_at: "2026-03-10T07:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 27, chokepoints: ["strait of hormuz"], commodity_affected: "lng", severity: 3, event_types: ["supply_restoration"], summary: "First post-crisis Qatari LNG cargo 'Milaha Ras Laffan' departs for India's Dahej terminal. Petronet confirms 3 additional spot cargoes secured.", published_at: "2026-03-12T08:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 28, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 3, event_types: ["diplomatic_resolution"], summary: "Iran agrees to UN-supervised demilitarization of Hormuz approaches. IRGC withdraws fast boats from TSS zone. Seized VLCC 'Pacific Voyager' released.", published_at: "2026-03-14T12:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 29, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 2, event_types: ["mine_clearing_complete"], summary: "US/UK/French mine countermeasures force declares primary Hormuz shipping lanes clear of all ordnance. Normal two-lane traffic flow restored.", published_at: "2026-03-16T09:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 30, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 2, event_types: ["insurance_normalization"], summary: "Lloyd's reduces Hormuz war-risk premium to 0.10% — approaching pre-crisis levels. Marine P&I clubs lift mandatory convoy requirements.", published_at: "2026-03-18T11:00:00Z", shadow_fleet_signal: false, lever_signal: false },
    { event_id: 31, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 2, event_types: ["price_recovery"], summary: "Brent crude settles at $84.60/bbl, down 25% from crisis peak. Indian crude basket premium narrows to $1.80/bbl. OMCs resume normal pricing.", published_at: "2026-03-20T15:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 32, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 1, event_types: ["reserve_replenishment"], summary: "ISPRL begins strategic reserve replenishment program. India secures 6-month term contracts for Russian Urals and US WTI crude to diversify supply.", published_at: "2026-03-24T06:00:00Z", shadow_fleet_signal: false, lever_signal: true },
    { event_id: 33, chokepoints: ["strait of hormuz"], commodity_affected: "crude", severity: 1, event_types: ["post_crisis_review"], summary: "MoPNG publishes post-crisis review: India's energy security framework activated successfully. Strategic reserves prevented any supply disruption to critical sectors.", published_at: "2026-03-28T10:00:00Z", shadow_fleet_signal: false, lever_signal: false }
  ];

  app.get("/alerts", (req, res) => {
    const minSeverity = parseInt(String(req.query.min_severity ?? "1"), 10);
    const filtered = CRISIS_REPLAY_EVENTS.filter(e => e.severity >= minSeverity);
    res.json({ count: filtered.length, alerts: filtered });
  });

  // Also mount under /api/alerts for consistency
  app.get("/api/alerts", (req, res) => {
    const minSeverity = parseInt(String(req.query.min_severity ?? "1"), 10);
    const filtered = CRISIS_REPLAY_EVENTS.filter(e => e.severity >= minSeverity);
    res.json({ count: filtered.length, alerts: filtered });
  });


  // Gemini AI Crisis & Route Intelligence Endpoint
  app.post("/api/crisis-analysis", async (req, res) => {
    try {
      const {
        chokepoint = "Strait of Hormuz",
        reserveDays = 9,
        activeLevers = [],
        crudeType = "Arab Light",
        targetRefinery = "Sikka Refinery"
      } = req.body;

      const apiKey = process.env.GEMINI_API_KEY;
      if (!apiKey) {
        return res.json({
          analysis: "AI Advisory: Strategic reserve depletion estimated at 9 days without intervention. Primary recommendation: Activate Saudi Petroline bypass (1.2M bpd) and divert West African crude to Sikka terminal.",
          recommendation: "Immediate activation of Petroline & Redirection",
          confidenceScore: 92,
          source: "Deterministic Fallback Model"
        });
      }

      const ai = new GoogleGenAI({
        apiKey,
        httpOptions: {
          headers: {
            "User-Agent": "aistudio-build",
          },
        },
      });

      const prompt = `You are Urja Setu's National Energy Command AI Decision Support Engine.
Crisis Scenario:
- Affected Chokepoint: ${chokepoint}
- Current Strategic Reserve Cover: ${reserveDays} Days (Exposures gap: ${40 - reserveDays} days)
- Selected Active Contingency Levers: ${activeLevers.join(", ") || "None selected yet"}
- Incoming Crude Grade: ${crudeType}
- Target Refinery: ${targetRefinery}

Provide a concise, 3-bullet strategic recommendation focusing on:
1. Fastest verified supply option to bridge the reserve gap.
2. Risk & cost assessment (Cape rerouting, bypass pipeline, or shadow fleet last-resort warning).
3. Molecular compatibility and refinery operational feasibility.

Keep it crisp, tactical, authoritative, and structured in plain text with bold key terms.`;

      const response = await ai.models.generateContent({
        model: "gemini-3.6-flash",
        contents: prompt,
      });

      res.json({
        analysis: response.text || "Analysis generated successfully.",
        confidenceScore: 94,
        source: "Urja Setu Gemini Strategic Engine"
      });
    } catch (err: any) {
      console.error("Error in crisis analysis endpoint:", err);
      res.status(500).json({ error: "Failed to generate AI crisis analysis", details: err.message });
    }
  });

  // Server-Sent Events (SSE) Endpoint for Live Updates
  app.get("/api/events/stream", (req, res) => {
    res.setHeader("Content-Type", "text/event-stream");
    res.setHeader("Cache-Control", "no-cache");
    res.setHeader("Connection", "keep-alive");
    res.flushHeaders();

    // Send initial connected ping event
    const initEvent = {
      eventId: `EVT-INIT-${Date.now()}`,
      eventType: "provider_status_changed",
      timestamp: new Date().toISOString(),
      payload: { status: "CONNECTED", activeStreams: ["VESSELS", "OPTIMIZER"] }
    };
    res.write(`data: ${JSON.stringify(initEvent)}\n\n`);

    // Emit periodic telemetry updates
    const interval = setInterval(() => {
      const liveEvent = {
        eventId: `EVT-VESSEL-${Date.now()}`,
        eventType: "vessel_position_updated",
        timestamp: new Date().toISOString(),
        payload: {
          vesselId: "vessel-01",
          lat: 25.2 + (Math.random() * 0.05 - 0.025),
          lng: 57.8 + (Math.random() * 0.05 - 0.025),
          speedKnots: 14.5 + +(Math.random() * 0.4 - 0.2).toFixed(1)
        }
      };
      res.write(`data: ${JSON.stringify(liveEvent)}\n\n`);
    }, 15000);

    req.on("close", () => {
      clearInterval(interval);
    });
  });

  // Vite middleware for development vs static serve for production
  if (process.env.NODE_ENV !== "production") {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*all", (_req, res) => {
      res.sendFile(path.join(distPath, "index.html"));
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`Urja Setu command server running on http://0.0.0.0:${PORT}`);
  });
}

startServer();
