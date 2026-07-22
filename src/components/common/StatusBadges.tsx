import React from 'react';
import { DataMode, AvailabilityState, SolverStatus, HumanReviewStatus, FreshnessState } from '../../types/integration';
import { Radio, Database, AlertTriangle, Cpu, UserCheck, Clock, CheckCircle2, ShieldAlert } from 'lucide-react';

export const DataModeBadge: React.FC<{ mode: DataMode }> = ({ mode }) => {
  const configs: Record<DataMode, { bg: string; icon: React.ReactNode }> = {
    LIVE: { bg: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30', icon: <Radio className="w-3 h-3 animate-pulse" /> },
    CACHED: { bg: 'bg-blue-500/20 text-blue-300 border-blue-500/30', icon: <Database className="w-3 h-3" /> },
    STALE: { bg: 'bg-amber-500/20 text-amber-300 border-amber-500/30', icon: <Clock className="w-3 h-3" /> },
    SIMULATED: { bg: 'bg-purple-500/20 text-purple-300 border-purple-500/30', icon: <Cpu className="w-3 h-3" /> },
    'USER SCENARIO': { bg: 'bg-pink-500/20 text-pink-300 border-pink-500/30', icon: <UserCheck className="w-3 h-3" /> },
  };
  const config = configs[mode] || configs.SIMULATED;
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-semibold border ${config.bg}`}>
      {config.icon}
      <span>{mode}</span>
    </span>
  );
};

export const AvailabilityBadge: React.FC<{ state: AvailabilityState }> = ({ state }) => {
  const configs: Record<AvailabilityState, { bg: string; label: string }> = {
    available: { bg: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30', label: 'Available' },
    constrained: { bg: 'bg-amber-500/15 text-amber-400 border-amber-500/30', label: 'Constrained' },
    unavailable: { bg: 'bg-rose-500/15 text-rose-400 border-rose-500/30', label: 'Unavailable' },
    insufficient_data: { bg: 'bg-slate-500/15 text-slate-400 border-slate-500/30', label: 'Insufficient Data' },
    invalid_data: { bg: 'bg-rose-600/20 text-rose-300 border-rose-600/40', label: 'Invalid Data' },
    last_resort_only: { bg: 'bg-purple-600/20 text-purple-300 border-purple-500/40 font-bold', label: 'Last-Resort Only' }
  };
  const config = configs[state] || configs.available;
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${config.bg}`}>
      {config.label}
    </span>
  );
};

export const ConfidenceBadge: React.FC<{ score: number }> = ({ score }) => {
  let color = 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30';
  let category = 'HIGH';
  if (score < 80 && score >= 60) {
    color = 'bg-amber-500/15 text-amber-400 border-amber-500/30';
    category = 'MODERATE';
  } else if (score < 60) {
    color = 'bg-rose-500/15 text-rose-400 border-rose-500/30';
    category = 'LOW';
  }

  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold border ${color}`}>
      <span>Confidence: {score}% ({category})</span>
    </span>
  );
};

export const SolverStatusBadge: React.FC<{ status: SolverStatus }> = ({ status }) => {
  const configs: Record<SolverStatus, { bg: string; label: string; icon: React.ReactNode }> = {
    optimal: { bg: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30', label: 'OPTIMAL', icon: <CheckCircle2 className="w-3 h-3" /> },
    feasible: { bg: 'bg-blue-500/20 text-blue-300 border-blue-500/30', label: 'FEASIBLE', icon: <CheckCircle2 className="w-3 h-3" /> },
    infeasible: { bg: 'bg-rose-600/30 text-rose-200 border-rose-500/50 font-bold animate-pulse', label: 'INFEASIBLE', icon: <ShieldAlert className="w-3.5 h-3.5 text-rose-400" /> },
    solver_error: { bg: 'bg-rose-500/20 text-rose-300 border-rose-500/30', label: 'SOLVER ERROR', icon: <AlertTriangle className="w-3 h-3" /> },
    running: { bg: 'bg-amber-500/20 text-amber-300 border-amber-500/30', label: 'RUNNING', icon: <Clock className="w-3 h-3 animate-spin" /> },
    paused: { bg: 'bg-slate-500/20 text-slate-300 border-slate-500/30', label: 'PAUSED', icon: <Clock className="w-3 h-3" /> },
    degraded: { bg: 'bg-orange-500/20 text-orange-300 border-orange-500/30', label: 'DEGRADED', icon: <AlertTriangle className="w-3 h-3" /> },
    stopped: { bg: 'bg-slate-600/20 text-slate-400 border-slate-600/30', label: 'STOPPED', icon: <AlertTriangle className="w-3 h-3" /> },
  };
  const config = configs[status] || configs.optimal;
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-bold border ${config.bg}`}>
      {config.icon}
      <span>SOLVER: {config.label}</span>
    </span>
  );
};

export const FreshnessIndicator: React.FC<{ timestamp: string; state: FreshnessState }> = ({ timestamp, state }) => {
  const formattedTime = new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  const isStale = state === 'stale' || state === 'delayed';

  return (
    <span className={`inline-flex items-center gap-1 text-xs ${isStale ? 'text-amber-400 font-semibold' : 'text-slate-400'}`}>
      <Clock className="w-3 h-3" />
      <span>{state.toUpperCase()} ({formattedTime})</span>
    </span>
  );
};

export const HumanReviewBadge: React.FC<{ status: HumanReviewStatus }> = ({ status }) => {
  const configs: Record<HumanReviewStatus, { bg: string; label: string }> = {
    review_required: { bg: 'bg-rose-500/20 text-rose-300 border-rose-500/40 font-bold', label: 'HUMAN APPROVAL REQUIRED' },
    pending_review: { bg: 'bg-amber-500/20 text-amber-300 border-amber-500/40', label: 'PENDING REVIEW' },
    reviewed: { bg: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40', label: 'REVIEWED' },
    rejected: { bg: 'bg-slate-500/20 text-slate-400 border-slate-500/40', label: 'REJECTED' }
  };
  const config = configs[status] || configs.review_required;
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs border ${config.bg}`}>
      {config.label}
    </span>
  );
};
