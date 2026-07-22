import React, { useState, useEffect } from 'react';
import { MolecularCompatibilityResult, ProvenanceRecord } from '../types/integration';
import { fetchMolecularCompatibility } from '../api/services/compatibilityService';
import { ProvenanceDrawer } from './common/ProvenanceDrawer';
import { ConfidenceBadge } from './common/StatusBadges';
import { FlaskConical, AlertTriangle, CheckCircle2, HelpCircle, ArrowRight } from 'lucide-react';

export const MolecularCompatibilityPage: React.FC = () => {
  const [crudeGrade, setCrudeGrade] = useState<string>('Arab Light');
  const [targetRefinery, setTargetRefinery] = useState<string>('Sikka Terminal');
  const [result, setResult] = useState<MolecularCompatibilityResult | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [activeProvenance, setActiveProvenance] = useState<ProvenanceRecord | null>(null);

  useEffect(() => {
    loadCompatibility();
  }, [crudeGrade, targetRefinery]);

  const loadCompatibility = async () => {
    try {
      setLoading(true);
      const data = await fetchMolecularCompatibility(crudeGrade, targetRefinery);
      setResult(data);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch molecular compatibility assay matrix');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-[#203a5e] pb-4">
        <div>
          <div className="flex items-center gap-3">
            <FlaskConical className="w-7 h-7 text-cyan-400" />
            <h1 className="text-2xl md:text-3xl font-extrabold text-slate-100 uppercase tracking-tight">
              Molecular Crude Compatibility Matrix
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Authoritative Crude Assay &amp; Refinery Metallurgical Suitability Matrix
          </p>
        </div>

        {result && (
          <button
            onClick={() => setActiveProvenance(result.provenance)}
            className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-xs rounded-lg border border-slate-700 transition flex items-center gap-1.5"
          >
            <HelpCircle className="w-4 h-4 text-cyan-400" />
            <span>How Calculated?</span>
          </button>
        )}
      </div>

      {/* Selectors */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 bg-[#091e36] p-4 rounded-xl border border-[#203a5e]">
        <div>
          <label className="block text-xs font-semibold uppercase text-slate-400 mb-1">Incoming Crude Grade</label>
          <select
            value={crudeGrade}
            onChange={e => setCrudeGrade(e.target.value)}
            className="w-full bg-[#051424] border border-[#203a5e] rounded-lg p-2.5 text-xs text-white"
          >
            <option value="Arab Light">Arab Light (API 33.4°, S 1.77%)</option>
            <option value="Basrah Heavy">Basrah Heavy (API 23.8°, S 3.90%)</option>
            <option value="Murban">Murban Crude (API 40.2°, S 0.78%)</option>
            <option value="Bonny Light">Bonny Light (API 35.2°, S 0.15%)</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase text-slate-400 mb-1">Target Refining Facility</label>
          <select
            value={targetRefinery}
            onChange={e => setTargetRefinery(e.target.value)}
            className="w-full bg-[#051424] border border-[#203a5e] rounded-lg p-2.5 text-xs text-white"
          >
            <option value="Sikka Terminal">Sikka Terminal (Max Sulfur: 3.5%, Min API: 20.0°)</option>
            <option value="Paradip Refinery">Paradip Refinery (Max Sulfur: 4.0%, Min API: 18.0°)</option>
            <option value="Kochi Refinery">Kochi Refinery (Max Sulfur: 2.5%, Min API: 24.0°)</option>
            <option value="Mangalore Refinery">Mangalore Refinery (Max Sulfur: 2.2%, Min API: 26.0°)</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="p-8 text-center text-slate-400">
          <FlaskConical className="w-8 h-8 text-cyan-400 animate-spin mx-auto mb-2" />
          <p className="text-xs">Querying Refinery Metallurgical Assay Models...</p>
        </div>
      ) : error || !result ? (
        <div className="p-6 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-200 text-xs">
          {error || 'Failed to fetch molecular compatibility.'}
        </div>
      ) : (
        <div className="space-y-6">
          {/* Main Status Panel */}
          <div className="bg-[#091e36] p-6 rounded-xl border border-[#203a5e] space-y-4">
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 border-b border-[#1b3454] pb-4">
              <div>
                <span className="text-xs uppercase text-slate-400 font-semibold">Assay Suitability Decision</span>
                <h2 className="text-xl font-bold text-white mt-0.5">
                  {result.crudeGrade} → {result.targetRefineryName}
                </h2>
              </div>
              <div className="flex items-center gap-3">
                <span className={`px-3 py-1 rounded-full text-xs font-extrabold uppercase border ${
                  result.compatibleStatus === 'COMPATIBLE' 
                    ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40' 
                    : result.compatibleStatus === 'BLEND_REQUIRED' 
                    ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                    : 'bg-rose-500/20 text-rose-300 border-rose-500/40'
                }`}>
                  {result.compatibleStatus}
                </span>
                <ConfidenceBadge score={result.confidenceScore} />
              </div>
            </div>

            {/* Assay Specs Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              <div className="bg-[#0e2746] p-4 rounded-lg border border-[#1d3d66]">
                <span className="text-slate-400 font-semibold">Crude API Gravity</span>
                <div className="text-xl font-bold text-cyan-300 mt-1">{result.apiGravity}° API</div>
              </div>
              <div className="bg-[#0e2746] p-4 rounded-lg border border-[#1d3d66]">
                <span className="text-slate-400 font-semibold">Sulfur Content</span>
                <div className="text-xl font-bold text-amber-300 mt-1">{result.sulfurPct}% wt</div>
              </div>
              <div className="bg-[#0e2746] p-4 rounded-lg border border-[#1d3d66]">
                <span className="text-slate-400 font-semibold">Accepted Processing Volume</span>
                <div className="text-xl font-bold text-emerald-400 mt-1">
                  {result.acceptedVolumeBpd.toLocaleString()} <span className="text-xs font-normal text-slate-400">bpd</span>
                </div>
              </div>
            </div>

            {/* Blend recommendation */}
            {result.recommendedBlendRatio && (
              <div className="bg-cyan-500/10 border border-cyan-500/30 p-4 rounded-lg text-xs space-y-1 text-cyan-200">
                <span className="font-bold uppercase tracking-wider text-cyan-400">Recommended Blend Recipe</span>
                <p className="font-mono text-sm font-semibold">{result.recommendedBlendRatio}</p>
              </div>
            )}

            {/* Constraints */}
            <div className="space-y-2">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Refinery Technical Constraints</span>
              <div className="space-y-1.5">
                {result.constraints.map((c, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-xs bg-[#0e2746] p-2.5 rounded border border-[#1d3d66] text-slate-300">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    <span>{c}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      <ProvenanceDrawer
        provenance={activeProvenance}
        isOpen={Boolean(activeProvenance)}
        onClose={() => setActiveProvenance(null)}
      />
    </div>
  );
};
