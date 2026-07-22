import React from 'react';
import { Route } from '../../types/Route';
import { Port } from '../../types/Port';
import { Chokepoint } from '../../types/Chokepoint';
import { 
  X, 
  MapPin, 
  Navigation, 
  AlertTriangle, 
  ShieldCheck, 
  BarChart3, 
  Clock, 
  Compass, 
  Globe, 
  Layers,
  ArrowRight
} from 'lucide-react';

interface RoutePopupProps {
  selectedRoute: Route | null;
  selectedPort: Port | null;
  selectedChokepoint: Chokepoint | null;
  onClose: () => void;
}

export const RoutePopup: React.FC<RoutePopupProps> = ({
  selectedRoute,
  selectedPort,
  selectedChokepoint,
  onClose
}) => {
  if (!selectedRoute && !selectedPort && !selectedChokepoint) return null;

  return (
    <div className="bg-[#0a1826]/95 border border-[#bec6e0]/40 backdrop-blur-md rounded-xl shadow-2xl p-5 text-[#d4e4fa] font-mono text-xs w-full max-w-md max-h-[85vh] overflow-y-auto space-y-4 animate-in fade-in duration-150">
      {/* Header */}
      <div className="flex justify-between items-start border-b border-[#45464d] pb-3">
        <div className="flex items-center gap-2">
          {selectedRoute && <Navigation className="w-5 h-5 text-[#bec6e0]" />}
          {selectedPort && <MapPin className="w-5 h-5 text-amber-300" />}
          {selectedChokepoint && <AlertTriangle className="w-5 h-5 text-[#ef4444]" />}
          <div>
            <div className="text-[10px] text-[#c6c6cd] uppercase font-bold tracking-widest">
              {selectedRoute ? 'MARITIME CORRIDOR INTELLIGENCE' : selectedPort ? 'PORT INFRASTRUCTURE TELEMETRY' : 'CRITICAL CHOKEPOINT ANALYSIS'}
            </div>
            <h3 className="font-extrabold text-sm text-[#bec6e0] mt-0.5">
              {selectedRoute?.name || selectedPort?.name || selectedChokepoint?.name}
            </h3>
          </div>
        </div>
        <button 
          onClick={onClose}
          className="p-1 hover:bg-[#1c2b3c] rounded text-[#c6c6cd] hover:text-white transition-colors"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* 1. ROUTE DETAILS */}
      {selectedRoute && (
        <div className="space-y-4">
          <div className="flex items-center justify-between bg-[#0d1c2d] p-3 rounded border border-[#45464d]">
            <div>
              <span className="text-[10px] text-[#c6c6cd]">STATUS CODE:</span>
              <div className="font-bold uppercase text-xs flex items-center gap-2 mt-0.5">
                <span className={`w-2 h-2 rounded-full ${
                  selectedRoute.status === 'NORMAL' ? 'bg-[#22c55e]' :
                  selectedRoute.status === 'CONTINGENCY' ? 'bg-[#f97316]' :
                  selectedRoute.status === 'BLOCKED' ? 'bg-[#ef4444] animate-ping' :
                  selectedRoute.status === 'LOW_CONFIDENCE' ? 'bg-[#9ca3af]' : 'bg-[#a855f7]'
                }`} />
                <span className={
                  selectedRoute.status === 'NORMAL' ? 'text-[#4ade80]' :
                  selectedRoute.status === 'CONTINGENCY' ? 'text-[#fb923c]' :
                  selectedRoute.status === 'BLOCKED' ? 'text-[#fca5a5]' : 'text-purple-300'
                }>
                  {selectedRoute.status} CORRIDOR
                </span>
              </div>
            </div>
            <div className="text-right">
              <span className="text-[10px] text-[#c6c6cd]">CONFIDENCE SCORE:</span>
              <div className="font-bold text-xs text-[#bec6e0]">{selectedRoute.confidencePct}% VERIFIED</div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2 text-[11px]">
            <div className="bg-[#051424] p-2.5 rounded border border-[#45464d]/60">
              <span className="text-[#c6c6cd] text-[10px] block mb-0.5">ORIGIN PORT</span>
              <strong className="text-[#d4e4fa]">{selectedRoute.origin}</strong>
            </div>
            <div className="bg-[#051424] p-2.5 rounded border border-[#45464d]/60">
              <span className="text-[#c6c6cd] text-[10px] block mb-0.5">DESTINATION PORT</span>
              <strong className="text-[#d4e4fa]">{selectedRoute.destination}</strong>
            </div>
            <div className="bg-[#051424] p-2.5 rounded border border-[#45464d]/60">
              <span className="text-[#c6c6cd] text-[10px] block mb-0.5">DISTANCE</span>
              <strong className="text-[#bec6e0]">{selectedRoute.distanceNm.toLocaleString()} Nm</strong>
            </div>
            <div className="bg-[#051424] p-2.5 rounded border border-[#45464d]/60">
              <span className="text-[#c6c6cd] text-[10px] block mb-0.5">TRANSIT / CURRENT ETA</span>
              <strong className="text-[#ffb4ab]">{selectedRoute.currentEtaDays} Days</strong>
            </div>
          </div>

          <div className="space-y-1.5 bg-[#051424] p-3 rounded border border-[#45464d]">
            <div className="flex justify-between items-center text-[10px] text-[#c6c6cd]">
              <span>CORRIDOR CAPACITY UTILIZATION</span>
              <span>{selectedRoute.currentUtilizationPct}% CAPACITY</span>
            </div>
            <div className="w-full bg-[#1c2b3c] h-2 rounded-full overflow-hidden">
              <div 
                className={`h-full transition-all ${
                  selectedRoute.currentUtilizationPct > 90 ? 'bg-[#ef4444]' :
                  selectedRoute.currentUtilizationPct > 70 ? 'bg-[#f97316]' : 'bg-[#22c55e]'
                }`}
                style={{ width: `${selectedRoute.currentUtilizationPct}%` }}
              />
            </div>
            <div className="flex justify-between items-center text-[11px] pt-1 border-t border-[#45464d]/40">
              <span className="text-[#c6c6cd]">Total Capacity:</span>
              <span>{(selectedRoute.capacityBpd / 1000000).toFixed(2)}M BPD</span>
            </div>
            <div className="flex justify-between items-center text-[11px]">
              <span className="text-[#c6c6cd]">Remaining Capacity:</span>
              <span className="text-[#4ade80]">{(selectedRoute.remainingCapacityBpd / 1000).toFixed(0)}K BPD</span>
            </div>
          </div>

          {selectedRoute.warnings && selectedRoute.warnings.length > 0 && (
            <div className="bg-[#93000a]/20 border border-[#ef4444]/60 p-3 rounded space-y-1">
              <div className="text-[10px] text-[#ffb4ab] font-bold flex items-center gap-1">
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>ACTIVE RISK WARNINGS</span>
              </div>
              {selectedRoute.warnings.map((w, idx) => (
                <p key={idx} className="text-[11px] text-[#fca5a5] leading-snug">• {w}</p>
              ))}
            </div>
          )}

          <div className="text-[10px] text-[#c6c6cd] border-t border-[#45464d] pt-2">
            TELEMETRY SOURCE: <span className="text-[#d4e4fa]">{selectedRoute.source}</span>
          </div>
        </div>
      )}

      {/* 2. PORT DETAILS */}
      {selectedPort && (
        <div className="space-y-3">
          <div className="bg-[#0d1c2d] p-3 rounded border border-[#45464d] flex justify-between items-center">
            <div>
              <span className="text-[10px] text-[#c6c6cd]">PORT NATION</span>
              <div className="font-bold text-[#d4e4fa] flex items-center gap-1.5 mt-0.5">
                <Globe className="w-3.5 h-3.5 text-amber-300" />
                <span>{selectedPort.country}</span>
              </div>
            </div>
            <div className="text-right">
              <span className="text-[10px] text-[#c6c6cd]">PORT ROLE</span>
              <div className="font-bold text-xs text-amber-300 border border-amber-300/40 px-2 py-0.5 rounded mt-0.5 inline-block">
                {selectedPort.role} TERMINAL
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2 text-[11px]">
            <div className="bg-[#051424] p-2.5 rounded border border-[#45464d]">
              <span className="text-[#c6c6cd] text-[10px] block">CURRENT TRAFFIC</span>
              <strong className="text-[#bec6e0]">{selectedPort.currentTraffic} Active Tankers</strong>
            </div>
            <div className="bg-[#051424] p-2.5 rounded border border-[#45464d]">
              <span className="text-[#c6c6cd] text-[10px] block">ONSHORE STORAGE</span>
              <strong className="text-[#4ade80]">{selectedPort.storageCapacityMbbls || 12.0}M BBLS</strong>
            </div>
          </div>

          <div className="bg-[#051424] p-3 rounded border border-[#45464d] space-y-1.5">
            <span className="text-[10px] text-[#c6c6cd] uppercase block">CARGO SPECIFICATION SUMMARY</span>
            <div className="text-[11px]">
              <span className="text-[#c6c6cd]">Incoming:</span> <span className="text-[#d4e4fa]">{selectedPort.incomingCargo}</span>
            </div>
            <div className="text-[11px]">
              <span className="text-[#c6c6cd]">Outgoing:</span> <span className="text-[#d4e4fa]">{selectedPort.outgoingCargo}</span>
            </div>
          </div>

          {selectedPort.strategicImportance && (
            <div className="bg-[#1c2b3c] p-3 rounded border border-[#45464d]">
              <span className="text-[10px] text-[#bec6e0] font-bold block mb-1">STRATEGIC NATIONAL VALUE</span>
              <p className="text-[11px] text-[#c6c6cd] leading-relaxed">{selectedPort.strategicImportance}</p>
            </div>
          )}
        </div>
      )}

      {/* 3. CHOKEPOINT DETAILS */}
      {selectedChokepoint && (
        <div className="space-y-3">
          <div className="bg-[#0d1c2d] p-3 rounded border border-[#45464d] flex justify-between items-center">
            <div>
              <span className="text-[10px] text-[#c6c6cd]">CHOKEPOINT STATUS</span>
              <div className="font-bold uppercase text-xs flex items-center gap-2 mt-0.5">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: selectedChokepoint.severityColor }} />
                <span style={{ color: selectedChokepoint.severityColor }}>{selectedChokepoint.status}</span>
              </div>
            </div>
            <div className="text-right">
              <span className="text-[10px] text-[#c6c6cd]">DAILY FLOW VOLUME</span>
              <div className="font-bold text-xs text-[#bec6e0]">
                {(selectedChokepoint.dailyVolumeBpd / 1000000).toFixed(1)}M BPD
              </div>
            </div>
          </div>

          <div className="bg-[#051424] p-3 rounded border border-[#45464d] space-y-2">
            <span className="text-[10px] text-[#c6c6cd] uppercase block">ANALYSIS BRIEFING</span>
            <p className="text-[11px] text-[#d4e4fa] leading-relaxed">{selectedChokepoint.description}</p>
          </div>

          {selectedChokepoint.alternateBypass && (
            <div className="bg-[#1c2b3c] p-3 rounded border border-[#45464d] space-y-1">
              <span className="text-[10px] text-[#4ade80] font-bold block">RECOMMENDED CONTINGENCY BYPASS</span>
              <p className="text-[11px] text-[#c6c6cd] leading-relaxed">{selectedChokepoint.alternateBypass}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
