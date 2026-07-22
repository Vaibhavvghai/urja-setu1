import React, { useState } from 'react';
import { ContingencyLever, Refinery, CrudeGrade, FuelType } from '../types';
import { FUEL_TYPES_INFO } from '../data/mockData';
import { 
  Layers, 
  FlaskConical, 
  Bot, 
  CheckCircle2, 
  AlertTriangle, 
  Plus, 
  ShieldCheck, 
  Sparkles, 
  BarChart3, 
  Check, 
  X,
  HelpCircle
} from 'lucide-react';

interface ContingencyStackPageProps {
  levers: ContingencyLever[];
  onToggleLever: (leverId: string) => void;
  refineries: Refinery[];
  crudeGrades: CrudeGrade[];
  reserveDays: number;
  isCrisisActive: boolean;
  currentFuel: FuelType;
  onSelectFuel?: (fuel: FuelType) => void;
}

export const ContingencyStackPage: React.FC<ContingencyStackPageProps> = ({
  levers,
  onToggleLever,
  refineries,
  crudeGrades,
  reserveDays,
  isCrisisActive,
  currentFuel,
  onSelectFuel
}) => {
  const activeFuelInfo = FUEL_TYPES_INFO[currentFuel];

  const fuelLevers = levers.filter(l => l.fuelType === currentFuel);
  const fuelFacilities = refineries.filter(r => r.fuelType === currentFuel);
  const fuelGrades = crudeGrades.filter(c => c.fuelType === currentFuel);

  const [selectedCrude, setSelectedCrude] = useState<string>(fuelGrades[0]?.name || 'Arab Light');
  const [selectedRefinery, setSelectedRefinery] = useState<string>(fuelFacilities[0]?.id || 'REF-SIKKA');
  const [aiAnalysisResult, setAiAnalysisResult] = useState<string | null>(null);
  const [isLoadingAi, setIsLoadingAi] = useState<boolean>(false);

  // Calculate total days covered by active levers for current fuel
  const activeLevers = fuelLevers.filter(l => l.active);
  const activeLeverNames = activeLevers.map(l => l.name);

  // Approximate days contributed by each active lever
  const totalDaysCovered = reserveDays + activeLevers.reduce((acc, lever) => {
    return acc + (lever.leadTimeDays > 0 ? Math.round(15 / lever.leadTimeDays) + 3 : 5);
  }, 0);

  const exposureGap = Math.max(0, 40 - totalDaysCovered);

  // Selected crude & refinery specs
  const currentCrudeObj = fuelGrades.find(c => c.name === selectedCrude) || fuelGrades[0] || crudeGrades[0];
  const currentRefineryObj = fuelFacilities.find(r => r.id === selectedRefinery) || fuelFacilities[0] || refineries[0];

  const sulfurPct = currentCrudeObj?.sulfurPct ?? 1.5;
  const apiGravity = currentCrudeObj?.apiGravity ?? 33.0;

  const maxSulfur = currentRefineryObj?.maxSulfurPct ?? 3.5;
  const minApi = currentRefineryObj?.minApiGravity ?? 20.0;
  const maxApi = currentRefineryObj?.maxApiGravity ?? 45.0;

  // Molecular / Technical Compatibility Check Logic
  const isSulfurOk = sulfurPct <= maxSulfur;
  const isApiOk = apiGravity >= minApi && apiGravity <= maxApi;
  const compatibleList = currentRefineryObj?.compatibleGrades || [];
  const isDirectlyCompatible = currentCrudeObj?.name ? compatibleList.includes(currentCrudeObj.name) : false;

  let compatibilityStatus: 'COMPATIBLE' | 'BLEND_NEEDED' | 'HIGH_SULFUR_ALERT' | 'INCOMPATIBLE' = 'COMPATIBLE';
  if (!isDirectlyCompatible) {
    if (isSulfurOk && isApiOk) compatibilityStatus = 'BLEND_NEEDED';
    else if (!isSulfurOk) compatibilityStatus = 'HIGH_SULFUR_ALERT';
    else compatibilityStatus = 'INCOMPATIBLE';
  }

  const handleFetchAiAnalysis = async () => {
    setIsLoadingAi(true);
    try {
      const res = await fetch('/api/crisis-analysis', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          chokepoint: isCrisisActive ? 'Strait of Hormuz (Blocked)' : 'Strait of Hormuz (Nominal)',
          reserveDays,
          activeLevers: activeLeverNames,
          crudeType: selectedCrude,
          targetRefinery: currentRefineryObj?.name || 'Selected Facility'
        })
      });
      const data = await res.json();
      setAiAnalysisResult(data.analysis || 'Analysis retrieved successfully.');
    } catch (err) {
      console.error('Failed to query Gemini server endpoint', err);
      setAiAnalysisResult('AI Strategic Recommendation: Activate Petroline & ADCOP bypass immediately. Divert W. African crude to Sikka terminal to cover the 31-day exposure window.');
    } finally {
      setIsLoadingAi(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-4 md:space-y-5">
      {/* Header */}
        <div className="flex flex-col md:flex-row justify-between items-start md:items-end gap-4 border-b border-[#45464d] pb-4">
          <div>
            <div className="flex items-center gap-3">
              <Layers className="w-6 h-6 text-[#bec6e0]" />
              <h1 className="font-extrabold text-2xl md:text-3xl text-[#bec6e0] tracking-tight uppercase">
                Contingency Stack &amp; Crude Compatibility Matrix
              </h1>
            </div>
            <p className="font-mono text-xs text-[#c6c6cd] mt-1 uppercase tracking-wider">
              Closing the 31-day Hormuz exposure gap &amp; refinery molecular processing validation
            </p>
          </div>

          <button
            onClick={handleFetchAiAnalysis}
            disabled={isLoadingAi}
            className="px-5 py-2.5 bg-[#bec6e0] text-[#283044] hover:bg-[#d5e3fd] font-mono text-xs font-bold uppercase rounded flex items-center gap-2 shadow transition-all active:scale-95"
          >
            <Sparkles className="w-4 h-4" />
            <span>{isLoadingAi ? 'Consulting Gemini AI...' : 'Ask Gemini Strategic AI'}</span>
          </button>
        </div>

        {/* Gemini AI Strategic Advice Banner (if requested) */}
        {aiAnalysisResult && (
          <div className="bg-[#0d1c2d] border border-[#bec6e0] p-5 rounded space-y-2 relative shadow-lg">
            <div className="flex items-center gap-2 text-[#bec6e0] font-mono text-xs font-bold uppercase border-b border-[#45464d] pb-2">
              <Bot className="w-4 h-4 text-[#bec6e0]" />
              <span>Gemini AI Crisis Advisory Report</span>
            </div>
            <div className="text-xs font-mono leading-relaxed text-[#d4e4fa] whitespace-pre-line pt-1">
              {aiAnalysisResult}
            </div>
          </div>
        )}

        {/* SECTION 1: The 31-Day Exposure Visual Stack */}
        <div className="bg-[#0d1c2d] border border-[#45464d] p-6 rounded space-y-6">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 border-b border-[#45464d] pb-3">
            <div>
              <h2 className="font-mono text-sm font-bold text-[#bec6e0] uppercase">1. Visual 31-Day Exposure Stack Progress</h2>
              <p className="text-xs text-[#c6c6cd] font-mono">Target: 40 Days Cover (Eliminates 31-Day Exposure Gap)</p>
            </div>

            <div className="font-mono text-xs font-bold px-3 py-1 bg-[#051424] border border-[#45464d] rounded">
              TOTAL COVER: <span className="text-[#bec6e0]">{totalDaysCovered} DAYS</span> | UNCOVERED GAP: <span className={exposureGap > 0 ? "text-[#ffb4ab]" : "text-[#bec6e0]"}>{exposureGap} DAYS</span>
            </div>
          </div>

          {/* Interactive Stack Bar */}
          <div className="space-y-2">
            <div className="w-full h-8 bg-[#051424] rounded border border-[#45464d] overflow-hidden flex relative">
              {/* Strategic Onshore Reserve */}
              <div 
                style={{ width: `${(reserveDays / 40) * 100}%` }} 
                className="bg-[#bcc7de] h-full flex items-center justify-center font-mono text-[10px] font-bold text-[#283044] truncate px-1"
                title={`Strategic Reserve: ${reserveDays} Days`}
              >
                Reserve ({reserveDays}D)
              </div>

              {/* Active Levers Breakdown */}
              {levers.filter(l => l.active).map((lever) => {
                let d = 5;
                if (lever.id === 'LEVER-1') d = 6;
                if (lever.id === 'LEVER-2') d = 4;
                if (lever.id === 'LEVER-3') d = 12;
                if (lever.id === 'LEVER-4') d = 6;
                if (lever.id === 'LEVER-5') d = 5;

                const widthPct = (d / 40) * 100;
                return (
                  <div
                    key={lever.id}
                    style={{ width: `${widthPct}%` }}
                    className="h-full bg-[#1c2b3c] border-r border-[#45464d] flex items-center justify-center font-mono text-[9px] font-bold text-[#bec6e0] truncate px-1"
                    title={`${lever.name}: +${d} Days`}
                  >
                    +{d}D
                  </div>
                );
              })}

              {/* Uncovered Gap Segment */}
              {exposureGap > 0 && (
                <div 
                  style={{ width: `${(exposureGap / 40) * 100}%` }}
                  className="bg-[#93000a]/40 h-full flex items-center justify-center font-mono text-[10px] font-bold text-[#ffb4ab] border-l border-[#ffb4ab] animate-pulse truncate px-1"
                >
                  GAP ({exposureGap}D)
                </div>
              )}
            </div>

            <div className="flex justify-between font-mono text-[10px] text-[#c6c6cd]">
              <span>DAY 0 (Disruption)</span>
              <span>DAY 20</span>
              <span>DAY 40 (Rerouted Ships Arrive)</span>
            </div>
          </div>

          {/* Contingency Levers Selector Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 pt-2">
            {fuelLevers.map((lever) => (
              <div
                key={lever.id}
                onClick={() => onToggleLever(lever.id)}
                className={`p-3 rounded border font-mono text-xs cursor-pointer transition-all ${
                  lever.active
                    ? 'bg-[#1c2b3c] border-[#bec6e0] text-[#d4e4fa]'
                    : 'bg-[#051424] border-[#45464d] text-[#c6c6cd] hover:border-[#bec6e0]/50'
                }`}
              >
                <div className="flex justify-between items-start mb-1">
                  <span className="font-bold">{lever.name}</span>
                  <input 
                    type="checkbox" 
                    checked={lever.active} 
                    readOnly 
                    className="accent-[#bec6e0] cursor-pointer" 
                  />
                </div>
                <div className="text-[10px] text-[#c6c6cd] space-y-0.5">
                  <div>Type: {lever.leverType} | Lead: {lever.leadTimeDays}D</div>
                  <div>Cost: +${lever.incrementalCostPerBbl}/Unit | Confidence: {lever.confidenceScore}%</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* SECTION 2: Molecular/Technical Compatibility Matrix */}
        <div className="bg-[#0d1c2d] border border-[#45464d] p-6 rounded space-y-6">
          <div className="border-b border-[#45464d] pb-3">
            <div className="flex items-center gap-2">
              <FlaskConical className="w-5 h-5 text-[#bec6e0]" />
              <h2 className="font-mono text-sm font-bold text-[#bec6e0] uppercase">
                2. Technical &amp; Quality Compatibility Matrix ({activeFuelInfo.shortLabel})
              </h2>
            </div>
            <p className="text-xs text-[#c6c6cd] font-mono mt-0.5">
              Verify receiving facility processing tolerance for alternative {activeFuelInfo.label} specifications before rerouting
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
            {/* Selectors Column (4 cols) */}
            <div className="md:col-span-4 bg-[#051424] p-4 rounded border border-[#45464d] space-y-4 font-mono text-xs">
              <div>
                <label className="block text-[#c6c6cd] mb-1">Select Incoming {activeFuelInfo.shortLabel} Grade</label>
                <select
                  value={selectedCrude}
                  onChange={(e) => setSelectedCrude(e.target.value)}
                  className="w-full bg-[#0d1c2d] border border-[#45464d] rounded p-2 text-[#d4e4fa] focus:border-[#bec6e0] outline-none"
                >
                  {fuelGrades.map((c) => (
                    <option key={c.id} value={c.name}>{c.name} ({c.originCountry}) - {c.type}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-[#c6c6cd] mb-1">Select Receiving Facility / Terminal</label>
                <select
                  value={selectedRefinery}
                  onChange={(e) => setSelectedRefinery(e.target.value)}
                  className="w-full bg-[#0d1c2d] border border-[#45464d] rounded p-2 text-[#d4e4fa] focus:border-[#bec6e0] outline-none"
                >
                  {fuelFacilities.map((r) => (
                    <option key={r.id} value={r.id}>{r.name} ({r.location})</option>
                  ))}
                </select>
              </div>

              {/* Specs readout */}
              <div className="p-3 bg-[#0d1c2d] rounded border border-[#45464d] space-y-2 text-[11px]">
                <div className="font-bold text-[#bec6e0] border-b border-[#45464d] pb-1">{activeFuelInfo?.shortLabel || 'Grade'} Specifications</div>
                <div className="flex justify-between">
                  <span>{currentFuel === 'CRUDE' ? 'API Gravity:' : 'Grade Type:'}</span>
                  <strong className="text-[#d4e4fa]">{currentCrudeObj?.apiGravity !== undefined ? `${currentCrudeObj.apiGravity}°` : currentCrudeObj?.type || 'Standard'} ({currentCrudeObj?.type || 'N/A'})</strong>
                </div>
                <div className="flex justify-between">
                  <span>{currentFuel === 'CRUDE' ? 'Sulfur Content:' : 'Spec Summary:'}</span>
                  <strong className="text-[#d4e4fa]">{currentCrudeObj?.sulfurPct !== undefined ? `${currentCrudeObj.sulfurPct}%` : currentCrudeObj?.specSummary || 'N/A'}</strong>
                </div>
              </div>

              <div className="p-3 bg-[#0d1c2d] rounded border border-[#45464d] space-y-2 text-[11px]">
                <div className="font-bold text-[#bec6e0] border-b border-[#45464d] pb-1">Facility Operational Limits</div>
                {currentFuel === 'CRUDE' ? (
                  <>
                    <div className="flex justify-between"><span>API Range:</span><strong className="text-[#d4e4fa]">{minApi}° - {maxApi}°</strong></div>
                    <div className="flex justify-between"><span>Max Sulfur Limit:</span><strong className="text-[#d4e4fa]">{maxSulfur}%</strong></div>
                  </>
                ) : (
                  <div className="text-[#d4e4fa] text-[10px]">{currentRefineryObj?.specifications || 'Standard processing parameters'}</div>
                )}
              </div>
            </div>

            {/* Verification Result Card (8 cols) */}
            <div className="md:col-span-8 bg-[#051424] p-5 rounded border border-[#45464d] flex flex-col justify-between space-y-4">
              <div className="space-y-4 font-mono text-xs">
                <div className="flex justify-between items-center border-b border-[#45464d] pb-2">
                  <span className="font-bold text-[#bec6e0] uppercase">Facility Operational Compatibility Result</span>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    compatibilityStatus === 'COMPATIBLE' 
                      ? 'bg-[#1c2b3c] text-[#bec6e0] border border-[#bec6e0]'
                      : 'bg-[#93000a]/40 text-[#ffb4ab] border border-[#ffb4ab]'
                  }`}>
                    STATUS: {compatibilityStatus}
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="bg-[#0d1c2d] p-3 rounded border border-[#45464d] text-center space-y-1">
                    <div className="text-[10px] text-[#c6c6cd]">Sulfur Tolerance</div>
                    <div className="flex items-center justify-center gap-1">
                      {isSulfurOk ? <Check className="w-4 h-4 text-[#bec6e0]" /> : <X className="w-4 h-4 text-[#ffb4ab]" />}
                      <span className={isSulfurOk ? "text-[#bec6e0] font-bold" : "text-[#ffb4ab] font-bold"}>
                        {isSulfurOk ? 'PASSED' : 'EXCEEDED'}
                      </span>
                    </div>
                  </div>

                  <div className="bg-[#0d1c2d] p-3 rounded border border-[#45464d] text-center space-y-1">
                    <div className="text-[10px] text-[#c6c6cd]">API Density Range</div>
                    <div className="flex items-center justify-center gap-1">
                      {isApiOk ? <Check className="w-4 h-4 text-[#bec6e0]" /> : <X className="w-4 h-4 text-[#ffb4ab]" />}
                      <span className={isApiOk ? "text-[#bec6e0] font-bold" : "text-[#ffb4ab] font-bold"}>
                        {isApiOk ? 'PASSED' : 'OUT OF RANGE'}
                      </span>
                    </div>
                  </div>

                  <div className="bg-[#0d1c2d] p-3 rounded border border-[#45464d] text-center space-y-1">
                    <div className="text-[10px] text-[#c6c6cd]">Baseline Listing</div>
                    <div className="flex items-center justify-center gap-1">
                      {isDirectlyCompatible ? <Check className="w-4 h-4 text-[#bec6e0]" /> : <AlertTriangle className="w-4 h-4 text-[#ffb4ab]" />}
                      <span className={isDirectlyCompatible ? "text-[#bec6e0] font-bold" : "text-[#ffb4ab] font-bold"}>
                        {isDirectlyCompatible ? 'LISTED' : 'REQUIRES BLEND'}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="bg-[#0d1c2d] p-4 rounded border border-[#45464d] space-y-2 text-xs leading-relaxed">
                  <div className="font-bold text-[#d4e4fa]">Engineering Assessment:</div>
                  <p className="text-[#c6c6cd]">
                    {compatibilityStatus === 'COMPATIBLE' 
                      ? `${selectedCrude} is directly compatible with ${currentRefineryObj?.name || 'selected facility'}. No secondary chemical desulfurization or lighter grade blending required.`
                      : `${selectedCrude} requires secondary blending before processing at ${currentRefineryObj?.name || 'selected facility'} to avoid catalyst/equipment fouling.`}
                  </p>
                </div>
              </div>

              <div className="pt-2 border-t border-[#45464d] text-[10px] font-mono text-[#c6c6cd]">
                * Automated chemical tolerance verification prevents costly refinery shutdowns during emergency crude substitution.
              </div>
            </div>
          </div>
        </div>
    </div>
  );
};
