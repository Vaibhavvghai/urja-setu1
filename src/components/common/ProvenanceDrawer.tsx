import React from 'react';
import { ProvenanceRecord } from '../../types/integration';
import { X, FileText, CheckCircle2, AlertTriangle, ShieldCheck, Calculator } from 'lucide-react';
import { ConfidenceBadge, FreshnessIndicator } from './StatusBadges';

interface ProvenanceDrawerProps {
  provenance: ProvenanceRecord | null;
  isOpen: boolean;
  onClose: () => void;
}

export const ProvenanceDrawer: React.FC<ProvenanceDrawerProps> = ({ provenance, isOpen, onClose }) => {
  if (!isOpen || !provenance) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm transition-opacity">
      <div className="w-full max-w-xl bg-[#091e36] text-[#d4e4fa] h-full shadow-2xl border-l border-[#203a5e] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="p-4 border-b border-[#203a5e] flex items-center justify-between bg-[#051424]">
          <div className="flex items-center gap-2.5">
            <Calculator className="w-5 h-5 text-cyan-400" />
            <div>
              <h2 className="text-lg font-bold text-slate-100 uppercase tracking-tight">
                How Was This Calculated?
              </h2>
              <p className="text-xs text-slate-400">{provenance.resultName}</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 p-5 overflow-y-auto space-y-5">
          {/* Result Summary Box */}
          <div className="bg-[#0e2746] p-4 rounded-lg border border-[#1d3d66] space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase text-cyan-400 tracking-wider">Calculation Metric</span>
              <ConfidenceBadge score={provenance.confidenceScore} />
            </div>
            <p className="text-base font-bold text-white">{provenance.resultName}</p>
            <div className="text-xs text-slate-300">
              <span className="font-semibold text-slate-400">Calculation Basis: </span>
              {provenance.calculationBasis}
            </div>
          </div>

          {/* Formula section */}
          {provenance.formula && (
            <div className="bg-[#051424] p-4 rounded-lg border border-[#1f3b61]">
              <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Backend Formula</span>
              <div className="mt-2 font-mono text-sm bg-slate-900/80 p-2.5 rounded border border-slate-700/60 text-emerald-400 overflow-x-auto">
                {provenance.formula}
              </div>
            </div>
          )}

          {/* Raw Input Values & Units */}
          <div className="space-y-2">
            <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Input Parameters & Units</span>
            <div className="bg-[#0e2746] border border-[#1d3d66] rounded-lg divide-y divide-[#1d3d66]">
              {Object.keys(provenance.inputValues).length === 0 ? (
                <p className="p-3 text-xs text-slate-400">No raw input values declared by backend.</p>
              ) : (
                Object.entries(provenance.inputValues).map(([key, val]) => (
                  <div key={key} className="p-3 flex items-center justify-between text-xs">
                    <span className="font-mono text-slate-300">{key}</span>
                    <span className="font-bold text-white">
                      {String(val)} <span className="text-slate-400 font-normal">{provenance.units[key] || ''}</span>
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Source Provenance Info */}
          <div className="space-y-2">
            <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">Source Metadata</span>
            <div className="bg-[#0e2746] p-4 rounded-lg border border-[#1d3d66] space-y-2 text-xs">
              <div className="flex justify-between">
                <span className="text-slate-400">Source Type:</span>
                <span className="font-semibold text-cyan-300">{provenance.sourceType}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Source Title:</span>
                <span className="font-semibold text-slate-200">{provenance.sourceTitle}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Publisher:</span>
                <span className="font-semibold text-slate-200">{provenance.publisher}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Data As-Of Date:</span>
                <span className="font-semibold text-slate-200">{new Date(provenance.dataAsOf).toLocaleString()}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Freshness Status:</span>
                <FreshnessIndicator timestamp={provenance.retrievedAt} state={provenance.freshnessState} />
              </div>
              {provenance.userOverride && (
                <div className="mt-2 p-2 bg-pink-500/20 text-pink-300 border border-pink-500/30 rounded font-semibold text-xs">
                  User Scenario Override Applied (Non-Authoritative)
                </div>
              )}
            </div>
          </div>

          {/* Warnings & Assumptions */}
          {provenance.warnings && provenance.warnings.length > 0 && (
            <div className="space-y-2">
              <span className="text-xs font-semibold uppercase text-amber-400 tracking-wider">Backend Warnings</span>
              <div className="bg-amber-500/10 border border-amber-500/30 rounded-lg p-3 space-y-1.5 text-xs text-amber-200">
                {provenance.warnings.map((w, idx) => (
                  <div key={idx} className="flex items-start gap-2">
                    <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                    <span>{w}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
