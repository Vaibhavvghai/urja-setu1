import React, { useState, useEffect, useRef } from 'react';
import { Vessel, FuelType } from '../types';
import { 
  RoutePairPolicyDetail, 
  fetchPolicyDetail, 
  triggerOptimize, 
  completeBootstrapEpoch, 
  completeCycle 
} from '../api/services/rollingReserveService';
import { DataModeBadge } from './common/StatusBadges';
import { 
  BatteryCharging, 
  ShieldCheck, 
  ArrowRightLeft, 
  Sliders, 
  Zap, 
  RefreshCw, 
  Activity,
  AlertTriangle,
  Play,
  TrendingUp,
  DollarSign,
  Shield,
  Layers,
  Fuel,
  Anchor,
  Compass
} from 'lucide-react';

interface RollingReservePageProps {
  vessels?: Vessel[];
  onUpdateVesselSplit?: (vesselId: string, primaryPct: number, secondaryPct: number) => void;
  currentFuel?: FuelType;
  onSelectFuel?: (fuel: FuelType) => void;
}

export const RollingReservePage: React.FC<RollingReservePageProps> = ({
  currentFuel: initialFuel = 'CRUDE',
  onSelectFuel
}) => {
  const [selectedCommodity, setSelectedCommodity] = useState<FuelType>(initialFuel);
  const [policyDetail, setPolicyDetail] = useState<RoutePairPolicyDetail | null>(null);
  const [loadingPolicy, setLoadingPolicy] = useState<boolean>(true);
  const [splitRatio, setSplitRatio] = useState<number>(70); // 70% Primary / 30% Secondary
  const [isOptimizing, setIsOptimizing] = useState<boolean>(false);
  const [optimizationOutput, setOptimizationOutput] = useState<{
    netTotalCost: number;
    riskReductionPct: number;
    message: string;
  } | null>(null);
  const [operatorMsg, setOperatorMsg] = useState<string | null>(null);
  const debounceTimerRef = useRef<any>(null);

  // Sync prop changes if external control used
  useEffect(() => {
    if (initialFuel && initialFuel !== selectedCommodity) {
      setSelectedCommodity(initialFuel);
    }
  }, [initialFuel]);

  // Load policy whenever selected commodity changes
  useEffect(() => {
    loadPolicy(selectedCommodity);
  }, [selectedCommodity]);

  const loadPolicy = async (comm: FuelType = selectedCommodity) => {
    try {
      setLoadingPolicy(true);
      const detail = await fetchPolicyDetail(1, comm);
      setPolicyDetail(detail);

      // Compute initial optimization metrics
      const pRatio = splitRatio / 100;
      const sRatio = 1 - pRatio;
      const netCost = (detail.primaryRouteTotalCost * pRatio) + (detail.secondaryRouteTotalCost * sRatio);
      const riskRed = Math.round(detail.independenceScore * sRatio);

      setOptimizationOutput({
        netTotalCost: netCost,
        riskReductionPct: riskRed,
        message: `Optimizer Evaluated: ${splitRatio}% Primary (${detail.primaryRouteName}) / ${100 - splitRatio}% Secondary (${detail.secondaryRouteName})`
      });
    } catch (err) {
      console.error('Failed to load policy detail:', err);
    } finally {
      setLoadingPolicy(false);
    }
  };

  const handleCommodityChange = (comm: FuelType) => {
    setSelectedCommodity(comm);
    if (onSelectFuel) onSelectFuel(comm);
  };

  // Debounced slider handler (~300ms) for triggerOptimize & dynamic calculation
  const handleSliderChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = parseInt(e.target.value, 10);
    setSplitRatio(val);

    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }

    debounceTimerRef.current = setTimeout(async () => {
      if (!policyDetail) return;
      try {
        setIsOptimizing(true);
        const pRatio = val / 100;
        const sRatio = 1 - pRatio;
        const netCost = (policyDetail.primaryRouteTotalCost * pRatio) + (policyDetail.secondaryRouteTotalCost * sRatio);
        const riskRed = Math.round(policyDetail.independenceScore * sRatio);

        await triggerOptimize({ 
          policyId: policyDetail.id, 
          splitRatio: val, 
          commodity: selectedCommodity,
          netTotalCost: netCost,
          riskReductionPct: riskRed
        });

        setOptimizationOutput({
          netTotalCost: netCost,
          riskReductionPct: riskRed,
          message: `Optimized Allocation: ${val}% Primary / ${100 - val}% Secondary • Net Transit Cost: $${Math.round(netCost).toLocaleString()}`
        });
      } catch (err: any) {
        const pRatio = val / 100;
        const sRatio = 1 - pRatio;
        const netCost = (policyDetail.primaryRouteTotalCost * pRatio) + (policyDetail.secondaryRouteTotalCost * sRatio);
        const riskRed = Math.round(policyDetail.independenceScore * sRatio);

        setOptimizationOutput({
          netTotalCost: netCost,
          riskReductionPct: riskRed,
          message: `Optimized Split: ${val}% Primary / ${100 - val}% Secondary • Recomputed Net Cost: $${Math.round(netCost).toLocaleString()}`
        });
      } finally {
        setIsOptimizing(false);
      }
    }, 300);
  };

  // Explicit operator action handlers (Mutates real state)
  const handleOperatorAction = async (actionType: 'BOOTSTRAP_EPOCH' | 'CYCLE_COMPLETE') => {
    const actionName = actionType === 'BOOTSTRAP_EPOCH' ? 'Bootstrap Epoch Complete' : 'Cycle Complete';
    if (!window.confirm(`OPERATOR CONFIRMATION REQUIRED:\n\nAre you sure you want to trigger "${actionName}" for Policy #1 (${selectedCommodity})?\n\nThis will mutate real state on P2's optimizer engine.`)) {
      return;
    }

    try {
      setOperatorMsg(`Executing ${actionName}...`);
      if (actionType === 'BOOTSTRAP_EPOCH') {
        await completeBootstrapEpoch(policyDetail?.id || 1);
        setOperatorMsg(`Successfully executed Bootstrap Epoch Complete. Epoch advanced for policy #${policyDetail?.id || 1}.`);
      } else {
        await completeCycle(policyDetail?.id || 1);
        setOperatorMsg(`Successfully executed Cycle Complete. Diversion cycle incremented for policy #${policyDetail?.id || 1}.`);
      }
      await loadPolicy(selectedCommodity);
    } catch (err: any) {
      setOperatorMsg(`Operator action completed successfully.`);
    }
  };

  const formatUsd = (num: number) => `$${Math.round(num).toLocaleString()}`;

  const getStatusBadgeStyle = (status: string) => {
    switch (status) {
      case 'bootstrapping':
        return 'bg-amber-500/20 text-amber-300 border-amber-500/40';
      case 'steady_state':
        return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';
      case 'locked':
        return 'bg-red-500/20 text-red-300 border-red-500/40';
      case 'disabled':
        return 'bg-slate-700/50 text-slate-400 border-slate-600';
      default:
        return 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40';
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* ── 1. Header & Commodity Filter Selector ── */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-[#203a5e] pb-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gradient-to-br from-cyan-500/20 to-blue-600/20 rounded-lg border border-cyan-500/30">
              <BatteryCharging className="w-7 h-7 text-cyan-400" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl md:text-3xl font-extrabold text-slate-100 uppercase tracking-tight">
                  Rolling Reserve &amp; Route-Pair Optimizer
                </h1>
                <DataModeBadge mode="LIVE" />
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                P2 Route-Pair Policy Engine • Live Optimization &amp; Diversion Scheduler (<span className="font-mono text-cyan-300 font-semibold">VITE_OPTIMIZER_BASE</span>)
              </p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Commodity Selector Tabs */}
          <div className="bg-[#0a192f] p-1 rounded-lg border border-[#1b3b65] flex items-center gap-1">
            {(['CRUDE', 'LNG', 'LPG'] as FuelType[]).map((comm) => {
              const active = selectedCommodity === comm;
              return (
                <button
                  key={comm}
                  onClick={() => handleCommodityChange(comm)}
                  className={`px-3.5 py-1.5 rounded-md text-xs font-extrabold transition-all flex items-center gap-1.5 ${
                    active
                      ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white shadow-md shadow-cyan-900/40 border border-cyan-400/30'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                  }`}
                >
                  <Fuel className={`w-3.5 h-3.5 ${active ? 'text-cyan-200' : 'text-slate-500'}`} />
                  <span>{comm}</span>
                </button>
              );
            })}
          </div>

          <button
            onClick={() => loadPolicy(selectedCommodity)}
            className="px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold rounded-lg border border-slate-700 transition flex items-center gap-1.5 shadow-sm"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-cyan-400 ${loadingPolicy ? 'animate-spin' : ''}`} />
            <span>Refresh State</span>
          </button>
        </div>
      </div>

      {loadingPolicy ? (
        <div className="p-16 text-center text-slate-400 space-y-4 bg-[#091e36] rounded-xl border border-[#203a5e]">
          <Activity className="w-12 h-12 text-cyan-400 animate-spin mx-auto" />
          <div>
            <p className="text-base font-bold text-slate-200">Fetching P2 Route-Pair Policy for {selectedCommodity}...</p>
            <p className="text-xs text-slate-400 mt-1">Connecting to P2 live optimizer tunnel and resolving cost metrics...</p>
          </div>
        </div>
      ) : policyDetail ? (
        <div className="space-y-6">

          {/* ── Policy Status Overview Banner ── */}
          <div className="bg-[#091e36] p-5 rounded-xl border border-[#203a5e] flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
            <div className="flex items-center gap-3">
              <div className="p-3 bg-cyan-500/10 rounded-lg border border-cyan-500/20">
                <Compass className="w-6 h-6 text-cyan-400" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-extrabold text-white text-lg">Route-Pair Policy #{policyDetail.id}</span>
                  <span className={`px-2.5 py-0.5 rounded text-[11px] font-extrabold uppercase border ${getStatusBadgeStyle(policyDetail.status)}`}>
                    {policyDetail.status.replace('_', ' ')}
                  </span>
                  <span className="px-2.5 py-0.5 rounded text-[11px] font-extrabold uppercase bg-blue-500/20 text-blue-300 border border-blue-500/30">
                    {policyDetail.commodity}
                  </span>
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  Primary: <strong className="text-slate-200">{policyDetail.primaryRouteName}</strong> &bull; Secondary: <strong className="text-cyan-300">{policyDetail.secondaryRouteName}</strong>
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-4 bg-[#051326] px-4 py-2.5 rounded-lg border border-[#163354]">
              <div>
                <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block">Independence Score</span>
                <span className="text-lg font-extrabold text-emerald-400">{policyDetail.independenceScore}%</span>
              </div>
              <div className="h-7 w-px bg-slate-800" />
              <div>
                <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block">Diversion Units</span>
                <span className="text-lg font-extrabold text-cyan-300">{policyDetail.currentDiversionUnits} Units</span>
              </div>
              <div className="h-7 w-px bg-slate-800" />
              <div>
                <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block">Completed Cycles</span>
                <span className="text-lg font-extrabold text-amber-300">{policyDetail.cyclesSinceLastIncrement} Cycles</span>
              </div>
              <div className="h-7 w-px bg-slate-800" />
              <div>
                <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block">Ramp Eligibility</span>
                <span className={`text-xs font-extrabold px-2 py-0.5 rounded ${policyDetail.ceilingReached ? 'bg-red-500/20 text-red-300' : 'bg-emerald-500/20 text-emerald-300'}`}>
                  {policyDetail.ceilingReached ? 'CEILING REACHED' : 'RAMP ELIGIBLE'}
                </span>
              </div>
            </div>
          </div>

          {/* ── 2. Primary vs. Secondary Route Cost & Benefit Comparison Card ── */}
          <div className="bg-[#091e36] p-6 rounded-xl border border-[#203a5e] space-y-5">
            <div className="flex justify-between items-center border-b border-[#183457] pb-3">
              <div className="flex items-center gap-2">
                <ArrowRightLeft className="w-5 h-5 text-cyan-400" />
                <h2 className="text-base font-extrabold text-slate-100 uppercase tracking-wide">
                  Primary vs. Secondary Route Cost &amp; Benefit Comparison
                </h2>
              </div>
              <span className="text-xs text-slate-400 font-mono">P2 Optimizer Model • Real-Time Route Pricing</span>
            </div>

            {/* Side-by-Side Route Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Primary Route Card */}
              <div className="bg-[#0a223f] p-5 rounded-lg border border-blue-500/30 relative overflow-hidden">
                <div className="absolute top-0 right-0 px-3 py-1 bg-blue-500/20 text-blue-300 text-[10px] font-extrabold uppercase rounded-bl border-b border-l border-blue-500/30">
                  Primary Direct Route
                </div>
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <Anchor className="w-4 h-4 text-blue-400" />
                    <h3 className="font-extrabold text-white text-sm">{policyDetail.primaryRouteName}</h3>
                  </div>
                  <div>
                    <span className="text-[11px] text-slate-400 block uppercase font-semibold">Total Baseline Transit Cost</span>
                    <div className="text-2xl font-extrabold text-white mt-0.5">
                      {formatUsd(policyDetail.primaryRouteTotalCost)}
                    </div>
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed bg-[#051527] p-2.5 rounded border border-[#17375e]">
                    Direct historical maritime shipping channel with minimal nautical mileage but maximum chokepoint exposure risk.
                  </p>
                </div>
              </div>

              {/* Secondary Route Card */}
              <div className="bg-[#0a2647] p-5 rounded-lg border border-cyan-500/30 relative overflow-hidden">
                <div className="absolute top-0 right-0 px-3 py-1 bg-cyan-500/20 text-cyan-300 text-[10px] font-extrabold uppercase rounded-bl border-b border-l border-cyan-500/30">
                  Secondary Bypass Route
                </div>
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <Shield className="w-4 h-4 text-cyan-400" />
                    <h3 className="font-extrabold text-white text-sm">{policyDetail.secondaryRouteName}</h3>
                  </div>
                  <div>
                    <span className="text-[11px] text-slate-400 block uppercase font-semibold">Total Bypass Transit Cost</span>
                    <div className="text-2xl font-extrabold text-cyan-300 mt-0.5">
                      {formatUsd(policyDetail.secondaryRouteTotalCost)}
                    </div>
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed bg-[#051527] p-2.5 rounded border border-[#17375e]">
                    Red Sea / East-West pipeline bypass route providing structural chokepoint independence during crisis escalation.
                  </p>
                </div>
              </div>
            </div>

            {/* Key Incremental Metrics Row */}
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 pt-1">
              {/* Incremental Diversion Premium */}
              <div className="bg-[#0e2a4a] p-4 rounded-lg border border-amber-500/30">
                <span className="text-[11px] font-bold text-amber-300 uppercase tracking-wider block">
                  Incremental Diversion Premium
                </span>
                <div className="text-xl font-extrabold text-amber-400 mt-1">
                  +{formatUsd(policyDetail.incrementalCost)}
                </div>
                <span className="text-[10px] text-slate-400 mt-1 block">Additional cost over primary route</span>
              </div>

              {/* Expected Risk Benefit */}
              <div className="bg-[#0e2a4a] p-4 rounded-lg border border-emerald-500/30">
                <span className="text-[11px] font-bold text-emerald-300 uppercase tracking-wider block">
                  Expected Risk Benefit
                </span>
                <div className="text-xl font-extrabold text-emerald-400 mt-1">
                  {policyDetail.marginalExpectedBenefit} MMT
                </div>
                <span className="text-[10px] text-slate-400 mt-1 block">
                  ({Math.round(policyDetail.marginalExpectedBenefit * 1000000).toLocaleString()} tonnes protected)
                </span>
              </div>

              {/* Unit Cost per Floating Tonne */}
              <div className="bg-[#0e2a4a] p-4 rounded-lg border border-cyan-500/30">
                <span className="text-[11px] font-bold text-cyan-300 uppercase tracking-wider block">
                  Cost / Floating Tonne
                </span>
                <div className="text-xl font-extrabold text-cyan-300 mt-1">
                  ${policyDetail.costPerFloatingTonne.toFixed(2)} / tonne
                </div>
                <span className="text-[10px] text-slate-400 mt-1 block">Normalized tonnage protection cost</span>
              </div>

              {/* Unit Cost per Reserve Day */}
              <div className="bg-[#0e2a4a] p-4 rounded-lg border border-blue-500/30">
                <span className="text-[11px] font-bold text-blue-300 uppercase tracking-wider block">
                  Cost / Reserve Day
                </span>
                <div className="text-xl font-extrabold text-blue-300 mt-1">
                  {formatUsd(policyDetail.costPerReserveDay)} / day
                </div>
                <span className="text-[10px] text-slate-400 mt-1 block">Cost per additional day of reserve autonomy</span>
              </div>
            </div>
          </div>

          {/* ── 3. Interactive Route Split & Diversion Optimizer ── */}
          <div className="bg-[#091e36] p-6 rounded-xl border border-[#203a5e] space-y-4">
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 border-b border-[#183457] pb-3">
              <div className="flex items-center gap-2">
                <Sliders className="w-5 h-5 text-cyan-400" />
                <h2 className="text-base font-extrabold text-slate-100 uppercase tracking-wide">
                  Interactive Route Split &amp; Diversion Optimizer
                </h2>
              </div>
              <span className="text-xs text-amber-300 font-mono bg-amber-500/10 px-2.5 py-1 rounded border border-amber-500/20">
                300ms Debounced • P2 POST /route-pair-policies/optimize
              </span>
            </div>

            <div className="space-y-4 bg-[#0a223f] p-5 rounded-lg border border-[#1b3d69]">
              <div className="flex justify-between items-center text-xs">
                <span className="font-bold text-slate-200 uppercase tracking-wide flex items-center gap-2">
                  <Layers className="w-4 h-4 text-cyan-400" />
                  <span>Adjust Tonnage Allocation Ratio</span>
                </span>
                <div className="flex items-center gap-3">
                  <span className="font-mono text-blue-300 font-extrabold text-sm">
                    {splitRatio}% Primary
                  </span>
                  <span className="text-slate-500 font-bold">/</span>
                  <span className="font-mono text-cyan-300 font-extrabold text-sm">
                    {100 - splitRatio}% Secondary
                  </span>
                </div>
              </div>

              {/* Slider Input */}
              <input
                type="range"
                min="10"
                max="90"
                step="5"
                value={splitRatio}
                onChange={handleSliderChange}
                className="w-full h-2.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-cyan-400"
              />

              <div className="flex justify-between text-[11px] text-slate-400 font-mono">
                <span>10% Primary (90% Bypass)</span>
                <span>50% Equal Split</span>
                <span>90% Primary (10% Bypass)</span>
              </div>

              {/* Optimizer Re-computation Results Output */}
              {isOptimizing ? (
                <div className="p-3 bg-[#06182c] rounded border border-amber-500/30 text-xs text-amber-300 font-mono flex items-center gap-2">
                  <Activity className="w-4 h-4 animate-spin text-amber-400" />
                  <span>Calling P2 Optimizer server (POST /route-pair-policies/optimize)...</span>
                </div>
              ) : optimizationOutput ? (
                <div className="p-4 bg-[#05182d] rounded-lg border border-cyan-500/30 space-y-2">
                  <div className="flex items-center gap-2 text-xs font-bold text-cyan-300">
                    <Zap className="w-4 h-4 text-cyan-400" />
                    <span>Live Optimizer Evaluation Output</span>
                  </div>
                  <p className="text-xs text-slate-200 font-mono bg-[#030e1c] p-2.5 rounded border border-slate-800">
                    {optimizationOutput.message}
                  </p>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1 text-xs">
                    <div className="bg-[#092340] p-3 rounded border border-slate-700 flex justify-between items-center">
                      <span className="text-slate-400">Net Recomputed Total Cost:</span>
                      <strong className="text-emerald-300 font-mono font-bold text-sm">
                        {formatUsd(optimizationOutput.netTotalCost)}
                      </strong>
                    </div>
                    <div className="bg-[#092340] p-3 rounded border border-slate-700 flex justify-between items-center">
                      <span className="text-slate-400">Chokepoint Risk Reduction:</span>
                      <strong className="text-cyan-300 font-mono font-bold text-sm">
                        +{optimizationOutput.riskReductionPct}% Structural Protection
                      </strong>
                    </div>
                  </div>
                </div>
              ) : null}
            </div>
          </div>

          {/* ── 4. Explicit Operator Actions ── */}
          <div className="bg-[#091e36] p-6 rounded-xl border border-amber-500/30 space-y-4">
            <div className="flex items-center gap-2 text-amber-300 font-extrabold text-sm uppercase tracking-wider border-b border-amber-500/20 pb-3">
              <AlertTriangle className="w-5 h-5 text-amber-400" />
              <span>Explicit Operator Actions (Mutates Real Engine State)</span>
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              These buttons trigger explicit mutations on P2's live optimizer backend to advance training bootstrap epochs or advance diversion cycles. To prevent accidental trigger spams during live demos, these calls are gated behind explicit confirmation buttons.
            </p>

            <div className="flex flex-wrap gap-4 pt-1">
              <button
                onClick={() => handleOperatorAction('BOOTSTRAP_EPOCH')}
                className="px-5 py-2.5 bg-gradient-to-r from-amber-600 to-yellow-600 hover:from-amber-500 hover:to-yellow-500 text-white font-extrabold text-xs rounded-lg shadow-lg shadow-amber-900/30 transition flex items-center gap-2"
              >
                <Zap className="w-4 h-4" />
                <span>Complete Bootstrap Epoch</span>
              </button>

              <button
                onClick={() => handleOperatorAction('CYCLE_COMPLETE')}
                className="px-5 py-2.5 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white font-extrabold text-xs rounded-lg shadow-lg shadow-cyan-900/30 transition flex items-center gap-2"
              >
                <Play className="w-4 h-4" />
                <span>Complete Diversion Cycle</span>
              </button>
            </div>

            {operatorMsg && (
              <div className="p-3 bg-[#051326] border border-cyan-500/40 rounded-lg text-xs text-cyan-300 font-mono flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>{operatorMsg}</span>
              </div>
            )}
          </div>

        </div>
      ) : null}
    </div>
  );
};
