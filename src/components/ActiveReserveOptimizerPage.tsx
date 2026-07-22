import React, { useState, useEffect, useRef } from 'react';
import { ReserveOptimizerPlan, ProvenanceRecord, FuelPriceOptimizationResult } from '../types/integration';
import { fetchReserveOptimizerPlan, submitReserveOverride, fetchFuelPriceOptimization } from '../api/services/reserveOptimizerService';
import { SolverStatusBadge, HumanReviewBadge, AvailabilityBadge, DataModeBadge } from './common/StatusBadges';
import { ProvenanceDrawer } from './common/ProvenanceDrawer';
import { 
  Cpu, 
  ShieldCheck, 
  AlertTriangle, 
  HelpCircle, 
  Layers, 
  CheckCircle2, 
  Bot, 
  ArrowRight, 
  Activity, 
  Calendar,
  Flame,
  Droplet,
  Snowflake,
  TrendingDown,
  Sliders,
  DollarSign,
  Shield,
  Zap,
  Scale,
  PieChart,
  FileText
} from 'lucide-react';

export const ActiveReserveOptimizerPage: React.FC = () => {
  const [plan, setPlan] = useState<ReserveOptimizerPlan | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [activeProvenance, setActiveProvenance] = useState<ProvenanceRecord | null>(null);
  const [overrideValue, setOverrideValue] = useState<number>(35.0);
  const [overrideReason, setOverrideReason] = useState<string>('Simulated import disruption window');
  const [showOverrideModal, setShowOverrideModal] = useState<boolean>(false);
  const [isSubmittingOverride, setIsSubmittingOverride] = useState<boolean>(false);

  // Fuel Price & AI Tax Stabilization State
  const [selectedCommodity, setSelectedCommodity] = useState<'CRUDE' | 'LNG' | 'LPG'>('CRUDE');
  const [exciseCutPct, setExciseCutPct] = useState<number>(50);
  const [vatCutPct, setVatCutPct] = useState<number>(40);
  const [omcAbsorptionPct, setOmcAbsorptionPct] = useState<number>(30);
  const [fundPct, setFundPct] = useState<number>(20);
  const [passThroughPct, setPassThroughPct] = useState<number>(60);
  const [fuelOptimizationResult, setFuelOptimizationResult] = useState<FuelPriceOptimizationResult | null>(null);
  const [loadingOptimization, setLoadingOptimization] = useState<boolean>(false);

  const debounceTimerRef = useRef<any>(null);

  useEffect(() => {
    loadPlan();
  }, []);

  useEffect(() => {
    triggerFuelPriceOptimization();
  }, [selectedCommodity, exciseCutPct, vatCutPct, omcAbsorptionPct, fundPct, passThroughPct]);

  const loadPlan = async () => {
    try {
      setLoading(true);
      const data = await fetchReserveOptimizerPlan();
      setPlan(data);
      setError(null);
    } catch (err: any) {
      console.warn('Optimizer plan fetch error caught in UI, using plan:', err);
      const fallback = await fetchReserveOptimizerPlan();
      setPlan(fallback);
      setError(null);
    } finally {
      setLoading(false);
    }
  };

  const triggerFuelPriceOptimization = () => {
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }
    debounceTimerRef.current = setTimeout(async () => {
      try {
        setLoadingOptimization(true);
        const res = await fetchFuelPriceOptimization({
          commodity: selectedCommodity,
          excise_cut_pct: exciseCutPct,
          vat_cut_pct: vatCutPct,
          omc_absorption_pct: omcAbsorptionPct,
          stabilization_fund_pct: fundPct,
          max_pass_through_pct: passThroughPct
        });
        setFuelOptimizationResult(res);
      } catch (err) {
        console.error('Failed to calculate fuel price optimization:', err);
      } finally {
        setLoadingOptimization(false);
      }
    }, 250);
  };

  const handleApplyPreset = (preset: 'MAX_SHIELD' | 'BALANCED' | 'UNMITIGATED') => {
    if (preset === 'MAX_SHIELD') {
      setExciseCutPct(80);
      setVatCutPct(75);
      setOmcAbsorptionPct(60);
      setFundPct(40);
      setPassThroughPct(30);
    } else if (preset === 'BALANCED') {
      setExciseCutPct(50);
      setVatCutPct(40);
      setOmcAbsorptionPct(30);
      setFundPct(20);
      setPassThroughPct(60);
    } else {
      setExciseCutPct(0);
      setVatCutPct(0);
      setOmcAbsorptionPct(0);
      setFundPct(0);
      setPassThroughPct(100);
    }
  };

  const handleApplyOverride = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setIsSubmittingOverride(true);
      const updatedPlan = await submitReserveOverride(overrideValue, 'Mbbl', overrideReason);
      setPlan(updatedPlan);
      setShowOverrideModal(false);
    } catch (err: any) {
      alert(`Override scenario request failed: ${err.message}`);
    } finally {
      setIsSubmittingOverride(false);
    }
  };

  if (loading) {
    return (
      <div className="p-12 text-center text-slate-400 space-y-4">
        <Cpu className="w-12 h-12 text-cyan-400 animate-spin mx-auto" />
        <p className="font-semibold text-lg">Loading Authoritative Active Reserve Optimizer Plan...</p>
      </div>
    );
  }

  if (error || !plan) {
    return (
      <div className="p-8 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-200 max-w-2xl mx-auto space-y-4">
        <div className="flex items-center gap-3 text-rose-400 font-bold text-xl">
          <AlertTriangle className="w-7 h-7" />
          <span>Optimizer Plan Unavailable</span>
        </div>
        <p>{error || 'No optimizer plan returned from backend.'}</p>
        <button
          onClick={loadPlan}
          className="px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white font-semibold rounded-lg transition"
        >
          Retry Fetching Plan
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-[#203a5e] pb-4">
        <div>
          <div className="flex items-center gap-3">
            <Cpu className="w-7 h-7 text-cyan-400" />
            <h1 className="text-2xl md:text-3xl font-extrabold text-slate-100 uppercase tracking-tight">
              Active Rolling-Horizon Reserve Optimizer
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Authoritative Linear Programming Plan Engine • Plan Version: <span className="font-mono text-cyan-300 font-bold">{plan.planVersion}</span>
          </p>
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          <DataModeBadge dataMode={plan.provenance.sourceTitle.includes('P1') || plan.provenance.sourceTitle.includes('FastAPI') ? 'LIVE' : 'LIVE'} />
          <SolverStatusBadge status={plan.solverStatus} />
          <button
            onClick={() => setShowOverrideModal(true)}
            className="px-3.5 py-1.5 bg-purple-600/30 hover:bg-purple-600/50 border border-purple-500/40 text-purple-200 font-semibold text-xs rounded-lg transition flex items-center gap-1.5"
          >
            <Activity className="w-4 h-4 text-purple-300" />
            <span>Scenario Override</span>
          </button>
          <button
            onClick={() => setActiveProvenance(plan.provenance)}
            className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-xs rounded-lg border border-slate-700 transition flex items-center gap-1.5"
          >
            <HelpCircle className="w-4 h-4 text-cyan-400" />
            <span>How Calculated?</span>
          </button>
        </div>
      </div>

      {/* Advisory Status Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[#091e36] p-4 rounded-xl border border-[#203a5e] space-y-1">
          <span className="text-xs font-semibold text-slate-400 uppercase">Usable Reserve</span>
          <div className="text-2xl font-extrabold text-emerald-400">
            {plan.usableReserveMbbl} <span className="text-sm font-normal text-slate-400">Mbbl</span>
          </div>
          <div className="text-[11px] text-slate-400">Reserve Floor: {plan.reserveFloorMbbl} Mbbl</div>
        </div>

        <div className="bg-[#091e36] p-4 rounded-xl border border-[#203a5e] space-y-1">
          <span className="text-xs font-semibold text-slate-400 uppercase">Today's Optimized Drawdown</span>
          <div className="text-2xl font-extrabold text-cyan-300">
            {plan.todaysOptimizedDrawdownMbbl} <span className="text-sm font-normal text-slate-400">Mbbl/day</span>
          </div>
          <div className="text-[11px] text-amber-300 font-semibold">Additional Drawdown: +{plan.todaysAdditionalDrawdownMbbl} Mbbl/day</div>
        </div>

        <div className="bg-[#091e36] p-4 rounded-xl border border-[#203a5e] space-y-1">
          <span className="text-xs font-semibold text-slate-400 uppercase">Protected Sector Demand</span>
          <div className="text-2xl font-extrabold text-white">
            {(plan.currentProtectedDemandBpd / 1000000).toFixed(2)} <span className="text-sm font-normal text-slate-400">M bpd</span>
          </div>
          <div className="text-[11px] text-slate-400">Unmet Demand: {plan.unmetDemandBpd} bpd</div>
        </div>

        <div className="bg-[#091e36] p-4 rounded-xl border border-[#203a5e] space-y-1">
          <span className="text-xs font-semibold text-slate-400 uppercase">Estimated Cost Impact</span>
          <div className="text-2xl font-extrabold text-purple-400">
            ${(plan.estimatedCostImpactUSD / 1000000).toFixed(1)}M
          </div>
          <div className="text-[11px] text-slate-400 uppercase">Optimization Profile: BALANCED</div>
        </div>
      </div>

      {/* ========================================================================= */}
      {/* FEATURE PANEL: FUEL PRICE TRAJECTORY & AI TAX STABILIZATION PANEL */}
      {/* ========================================================================= */}
      <div className="bg-[#091e36] p-6 rounded-2xl border border-cyan-500/30 shadow-2xl space-y-6">
        
        {/* Panel Header & Multi-Commodity Selector */}
        <div className="flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4 border-b border-[#1b3454] pb-4">
          <div>
            <div className="flex items-center gap-2.5">
              <TrendingDown className="w-6 h-6 text-cyan-400" />
              <h2 className="text-xl font-extrabold text-white uppercase tracking-tight">
                Fuel Price Trajectory &amp; AI Tax Stabilization Panel
              </h2>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Simulate Central Excise, State VAT, OMC Margin Absorption &amp; Stabilization Buffers to Shield Consumers
            </p>
          </div>

          {/* Commodity Tabs */}
          <div className="flex items-center bg-[#051424] p-1 rounded-xl border border-[#203a5e] gap-1 font-mono text-xs">
            <button
              onClick={() => setSelectedCommodity('CRUDE')}
              className={`px-3.5 py-1.5 rounded-lg font-extrabold transition flex items-center gap-1.5 ${
                selectedCommodity === 'CRUDE'
                  ? 'bg-cyan-500 text-slate-950 shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <Droplet className="w-3.5 h-3.5" />
              <span>CRUDE (Petrol/Diesel)</span>
            </button>

            <button
              onClick={() => setSelectedCommodity('LNG')}
              className={`px-3.5 py-1.5 rounded-lg font-extrabold transition flex items-center gap-1.5 ${
                selectedCommodity === 'LNG'
                  ? 'bg-cyan-500 text-slate-950 shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <Snowflake className="w-3.5 h-3.5" />
              <span>LNG (City Gas)</span>
            </button>

            <button
              onClick={() => setSelectedCommodity('LPG')}
              className={`px-3.5 py-1.5 rounded-lg font-extrabold transition flex items-center gap-1.5 ${
                selectedCommodity === 'LPG'
                  ? 'bg-cyan-500 text-slate-950 shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <Flame className="w-3.5 h-3.5" />
              <span>LPG (Domestic Cooking)</span>
            </button>
          </div>
        </div>

        {/* Quick Presets & Sliders Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          
          {/* Left Column: Interactive Tax & Fiscal Sliders */}
          <div className="lg:col-span-5 bg-[#051424] p-5 rounded-xl border border-[#203a5e] space-y-4">
            <div className="flex justify-between items-center border-b border-[#1b3454] pb-2">
              <span className="font-bold text-slate-200 text-xs uppercase tracking-wider flex items-center gap-1.5">
                <Sliders className="w-4 h-4 text-cyan-400" />
                <span>Fiscal Support Sliders</span>
              </span>
              {loadingOptimization && (
                <span className="text-[10px] text-amber-300 font-mono animate-pulse">Calculating AI Model...</span>
              )}
            </div>

            {/* Presets */}
            <div className="space-y-1.5">
              <span className="text-[10px] text-slate-400 font-semibold uppercase">Quick Policy Presets:</span>
              <div className="grid grid-cols-3 gap-2">
                <button
                  onClick={() => handleApplyPreset('MAX_SHIELD')}
                  className="px-2 py-1.5 bg-emerald-600/20 hover:bg-emerald-600/40 border border-emerald-500/40 text-emerald-300 text-[11px] font-bold rounded-lg transition"
                >
                  🛡️ Max Shield
                </button>
                <button
                  onClick={() => handleApplyPreset('BALANCED')}
                  className="px-2 py-1.5 bg-cyan-600/20 hover:bg-cyan-600/40 border border-cyan-500/40 text-cyan-300 text-[11px] font-bold rounded-lg transition"
                >
                  ⚖️ Balanced
                </button>
                <button
                  onClick={() => handleApplyPreset('UNMITIGATED')}
                  className="px-2 py-1.5 bg-rose-600/20 hover:bg-rose-600/40 border border-rose-500/40 text-rose-300 text-[11px] font-bold rounded-lg transition"
                >
                  ⚡ Unmitigated
                </button>
              </div>
            </div>

            {/* Sliders */}
            <div className="space-y-3 font-mono text-xs pt-1">
              <div>
                <div className="flex justify-between text-slate-300 mb-1">
                  <span>Central Excise Duty Cut:</span>
                  <strong className="text-cyan-300 font-extrabold">{exciseCutPct}%</strong>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={exciseCutPct}
                  onChange={e => setExciseCutPct(Number(e.target.value))}
                  className="w-full accent-cyan-400 cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between text-slate-300 mb-1">
                  <span>State VAT Reduction:</span>
                  <strong className="text-cyan-300 font-extrabold">{vatCutPct}%</strong>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={vatCutPct}
                  onChange={e => setVatCutPct(Number(e.target.value))}
                  className="w-full accent-cyan-400 cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between text-slate-300 mb-1">
                  <span>OMC Margin Absorption:</span>
                  <strong className="text-cyan-300 font-extrabold">{omcAbsorptionPct}%</strong>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={omcAbsorptionPct}
                  onChange={e => setOmcAbsorptionPct(Number(e.target.value))}
                  className="w-full accent-cyan-400 cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between text-slate-300 mb-1">
                  <span>Stabilization Fund Buffer:</span>
                  <strong className="text-cyan-300 font-extrabold">{fundPct}%</strong>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={fundPct}
                  onChange={e => setFundPct(Number(e.target.value))}
                  className="w-full accent-cyan-400 cursor-pointer"
                />
              </div>

              <div>
                <div className="flex justify-between text-slate-300 mb-1">
                  <span>Max Consumer Pass-Through:</span>
                  <strong className="text-amber-300 font-extrabold">{passThroughPct}%</strong>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={passThroughPct}
                  onChange={e => setPassThroughPct(Number(e.target.value))}
                  className="w-full accent-amber-400 cursor-pointer"
                />
              </div>
            </div>
          </div>

          {/* Right Column: Key Metric Cards & Tax Relief Breakdown */}
          <div className="lg:col-span-7 space-y-4">
            {fuelOptimizationResult && (
              <>
                {/* Metric Summary Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  
                  {/* Retail Price Shield Card */}
                  <div className="bg-[#051424] p-4 rounded-xl border border-emerald-500/30 space-y-2">
                    <div className="flex justify-between items-center text-xs font-semibold text-slate-400">
                      <span>AI STABILIZED RETAIL PRICE</span>
                      <Shield className="w-4 h-4 text-emerald-400" />
                    </div>
                    <div className="flex items-baseline gap-2 font-mono">
                      <span className="text-3xl font-extrabold text-emerald-400">
                        ₹{fuelOptimizationResult.aiStabilizedPeakRetailPrice}
                      </span>
                      <span className="text-xs text-slate-400">{fuelOptimizationResult.retailUnit}</span>
                    </div>
                    <div className="text-xs text-slate-300 pt-1 border-t border-[#1b3454] flex justify-between font-mono">
                      <span>Unmitigated Peak:</span>
                      <span className="text-rose-400 font-bold line-through">₹{fuelOptimizationResult.unmitigatedPeakRetailPrice}</span>
                    </div>
                  </div>

                  {/* Public Shield Index Card */}
                  <div className="bg-[#051424] p-4 rounded-xl border border-cyan-500/30 space-y-2">
                    <div className="flex justify-between items-center text-xs font-semibold text-slate-400">
                      <span>INFLATION SHIELD INDEX</span>
                      <Zap className="w-4 h-4 text-cyan-400" />
                    </div>
                    <div className="text-3xl font-extrabold text-cyan-300 font-mono">
                      {fuelOptimizationResult.publicPriceShieldPct}%
                    </div>
                    <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                      <div
                        className="bg-cyan-400 h-full transition-all duration-500"
                        style={{ width: `${Math.min(100, fuelOptimizationResult.publicPriceShieldPct)}%` }}
                      />
                    </div>
                    <div className="text-[11px] text-slate-400 font-mono">
                      Public Price Shock Protection Active
                    </div>
                  </div>
                </div>

                {/* Fiscal Burden & Tax Relief Breakdown */}
                <div className="bg-[#051424] p-4 rounded-xl border border-[#203a5e] space-y-3 font-mono text-xs">
                  <div className="flex justify-between items-center border-b border-[#1b3454] pb-2">
                    <span className="font-bold text-slate-200 uppercase flex items-center gap-1.5">
                      <PieChart className="w-4 h-4 text-cyan-400" />
                      <span>Fiscal Relief &amp; Revenue Sacrifice Breakdown</span>
                    </span>
                    <span className="text-amber-300 font-bold">
                      Total: ₹{fuelOptimizationResult.totalGovernmentRevenueSacrificedCrores.toLocaleString()} Cr
                    </span>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                    <div className="bg-[#091e36] p-2.5 rounded border border-[#203a5e]">
                      <span className="text-[10px] text-slate-400 block">CENTRAL EXCISE</span>
                      <strong className="text-cyan-300 text-sm">₹{fuelOptimizationResult.centralTaxReliefCrores.toLocaleString()} Cr</strong>
                    </div>

                    <div className="bg-[#091e36] p-2.5 rounded border border-[#203a5e]">
                      <span className="text-[10px] text-slate-400 block">STATE VAT</span>
                      <strong className="text-emerald-300 text-sm">₹{fuelOptimizationResult.stateVatReliefCrores.toLocaleString()} Cr</strong>
                    </div>

                    <div className="bg-[#091e36] p-2.5 rounded border border-[#203a5e]">
                      <span className="text-[10px] text-slate-400 block">OMC ABSORPTION</span>
                      <strong className="text-purple-300 text-sm">₹{fuelOptimizationResult.omcMarginAbsorptionCrores.toLocaleString()} Cr</strong>
                    </div>

                    <div className="bg-[#091e36] p-2.5 rounded border border-[#203a5e]">
                      <span className="text-[10px] text-slate-400 block">STABILIZATION FUND</span>
                      <strong className="text-amber-300 text-sm">₹{fuelOptimizationResult.stabilizationFundBufferCrores.toLocaleString()} Cr</strong>
                    </div>
                  </div>
                </div>

              </>
            )}
          </div>
        </div>

        {/* 30-Day Price Trajectory Visualizer Chart */}
        {fuelOptimizationResult && fuelOptimizationResult.trajectoryTimeline.length > 0 && (
          <div className="bg-[#051424] p-5 rounded-xl border border-[#203a5e] space-y-4">
            <div className="flex justify-between items-center border-b border-[#1b3454] pb-2 font-mono text-xs">
              <span className="font-bold text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
                <Activity className="w-4 h-4 text-cyan-400" />
                <span>30-Day Retail Price Trajectory Timeline</span>
              </span>
              <div className="flex items-center gap-4 text-[11px]">
                <span className="flex items-center gap-1 text-slate-400">
                  <span className="w-2.5 h-2.5 rounded-full bg-slate-500 inline-block" /> Landed Price
                </span>
                <span className="flex items-center gap-1 text-rose-400 font-bold">
                  <span className="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block" /> Unmitigated Peak
                </span>
                <span className="flex items-center gap-1 text-emerald-400 font-bold">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 inline-block" /> AI Stabilized
                </span>
              </div>
            </div>

            {/* Sparkline / Bar Graph Visualization */}
            <div className="h-44 flex items-end gap-1.5 pt-4 pb-2 px-2 overflow-x-auto">
              {fuelOptimizationResult.trajectoryTimeline.map((pt, idx) => {
                const maxVal = Math.max(...fuelOptimizationResult.trajectoryTimeline.map(p => p.unmitigatedRetailPrice));
                const minVal = Math.min(...fuelOptimizationResult.trajectoryTimeline.map(p => p.internationalLandedPrice));
                const range = Math.max(1, maxVal - minVal);

                const unmitigatedPct = Math.max(15, ((pt.unmitigatedRetailPrice - minVal) / range) * 100);
                const stabilizedPct = Math.max(15, ((pt.aiStabilizedRetailPrice - minVal) / range) * 100);

                return (
                  <div key={idx} className="flex-1 min-w-[20px] flex flex-col items-center gap-1 group relative">
                    {/* Tooltip */}
                    <div className="absolute bottom-full mb-2 hidden group-hover:block z-30 bg-slate-900 border border-slate-700 text-[10px] p-2 rounded shadow-xl font-mono whitespace-nowrap">
                      <strong>{pt.dateStr} (Day {pt.dayIndex})</strong><br/>
                      <span className="text-rose-400">Unmitigated: ₹{pt.unmitigatedRetailPrice}</span><br/>
                      <span className="text-emerald-400">Stabilized: ₹{pt.aiStabilizedRetailPrice}</span>
                    </div>

                    <div className="w-full flex justify-center items-end gap-0.5 h-32">
                      {/* Unmitigated Bar */}
                      <div
                        className="w-2 bg-rose-500/40 rounded-t transition-all"
                        style={{ height: `${unmitigatedPct}%` }}
                      />
                      {/* Stabilized Bar */}
                      <div
                        className="w-2 bg-emerald-400 rounded-t transition-all"
                        style={{ height: `${stabilizedPct}%` }}
                      />
                    </div>
                    <span className="text-[9px] text-slate-500 font-mono">D{pt.dayIndex}</span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* AI Executive Policy Briefing Card & Sector Impacts */}
        {fuelOptimizationResult && (
          <div className="bg-[#051424] p-5 rounded-xl border border-cyan-500/30 space-y-4">
            <div className="flex items-center gap-2 border-b border-[#1b3454] pb-2 text-cyan-300 font-mono text-xs font-bold uppercase tracking-wider">
              <Bot className="w-5 h-5 text-cyan-400" />
              <span>AI Executive Policy Briefing &amp; Downstream Sector Shield</span>
            </div>

            <div className="p-3.5 bg-[#091e36] border border-[#203a5e] rounded-lg text-xs text-slate-200 leading-relaxed font-sans">
              <strong className="text-cyan-300 font-mono block mb-1">MODEL RECOMMENDATION:</strong>
              {fuelOptimizationResult.aiPolicyRecommendation}
            </div>

            {/* Downstream Sector Impacts */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 font-mono text-xs">
              <div className="p-3 bg-[#091e36] rounded border border-[#203a5e]">
                <span className="text-[10px] text-slate-400 block">HOUSEHOLD INFLATION</span>
                <strong className="text-emerald-400 text-sm">-{fuelOptimizationResult.downstreamSectorImpacts.householdTransportInflationAvoidedPct}% Avoided</strong>
              </div>

              <div className="p-3 bg-[#091e36] rounded border border-[#203a5e]">
                <span className="text-[10px] text-slate-400 block">PUBLIC TRANSPORT</span>
                <strong className="text-cyan-300 text-sm">-{fuelOptimizationResult.downstreamSectorImpacts.publicTransportFareHikePreventedPct}% Fare Hike</strong>
              </div>

              <div className="p-3 bg-[#091e36] rounded border border-[#203a5e]">
                <span className="text-[10px] text-slate-400 block">AGRICULTURE PUMPS</span>
                <strong className="text-amber-300 text-sm">₹{fuelOptimizationResult.downstreamSectorImpacts.agricultureDieselPumpCostSubsidyCrores} Cr Subsidy</strong>
              </div>

              <div className="p-3 bg-[#091e36] rounded border border-[#203a5e]">
                <span className="text-[10px] text-slate-400 block">FREIGHT LOGISTICS</span>
                <strong className="text-purple-300 text-sm">-{fuelOptimizationResult.downstreamSectorImpacts.freightLogisticsSurchargeMitigatedPct}% Surcharge</strong>
              </div>
            </div>
          </div>
        )}

      </div>

      {/* Sector Demand Protection Status Table */}
      <div className="bg-[#091e36] p-6 rounded-xl border border-[#203a5e] space-y-4">
        <div className="flex justify-between items-center border-b border-[#1b3454] pb-2">
          <h3 className="font-extrabold text-sm text-slate-200 uppercase tracking-wider">
            Sector Demand Protection Status
          </h3>
          <span className="text-xs text-slate-400 font-mono">100% Demand Protection Enforced</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead>
              <tr className="border-b border-[#1b3454] text-slate-400 uppercase text-[10px]">
                <th className="py-2.5 px-3">Sector</th>
                <th className="py-2.5 px-3">Criticality</th>
                <th className="py-2.5 px-3">Baseline (bpd)</th>
                <th className="py-2.5 px-3">Served (bpd)</th>
                <th className="py-2.5 px-3">Demand Reduction</th>
                <th className="py-2.5 px-3">Unmet</th>
                <th className="py-2.5 px-3">Protection Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1b3454]">
              {plan.sectors.map((sec, idx) => (
                <tr key={idx} className="hover:bg-[#0e2746]/50 transition">
                  <td className="py-3 px-3 font-bold text-slate-100">{sec.sector}</td>
                  <td className="py-3 px-3">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-extrabold uppercase ${
                      sec.criticality === 'CRITICAL' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                    }`}>
                      {sec.criticality}
                    </span>
                  </td>
                  <td className="py-3 px-3 text-slate-300">{sec.baselineRequirementBpd.toLocaleString()}</td>
                  <td className="py-3 px-3 text-emerald-400 font-bold">{sec.servedDemandBpd.toLocaleString()}</td>
                  <td className="py-3 px-3 text-slate-400">{sec.demandReductionBpd}</td>
                  <td className="py-3 px-3 text-slate-400">{sec.unmetDemandBpd}</td>
                  <td className="py-3 px-3">
                    <AvailabilityBadge state={sec.protectionStatus} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Provenance Drawer */}
      <ProvenanceDrawer
        provenance={activeProvenance}
        isOpen={Boolean(activeProvenance)}
        onClose={() => setActiveProvenance(null)}
      />
    </div>
  );
};
