import React from 'react';
import { ScenarioType } from '../../hooks/useAnimatedRoutes';
import { ShieldCheck, AlertTriangle, Radio } from 'lucide-react';

interface ScenarioToggleProps {
  scenario: ScenarioType;
  onToggle: (scenario?: ScenarioType) => void;
}

export const ScenarioToggle: React.FC<ScenarioToggleProps> = ({ scenario, onToggle }) => {
  const isCrisis = scenario === 'HORMUZ_CLOSURE';

  return (
    <div className="bg-[#0a1826]/90 border border-[#45464d] backdrop-blur-md p-3 rounded-lg shadow-2xl flex flex-col sm:flex-row items-stretch sm:items-center gap-3 font-mono text-xs">
      <div className="flex items-center gap-2 pr-2 border-b sm:border-b-0 sm:border-r border-[#45464d] pb-2 sm:pb-0">
        <Radio className={`w-4 h-4 ${isCrisis ? 'text-[#ef4444] animate-pulse' : 'text-[#22c55e]'}`} />
        <div>
          <div className="text-[10px] text-[#c6c6cd] uppercase font-bold">SIMULATION MODE</div>
          <div className="font-bold text-[#d4e4fa]">
            {isCrisis ? 'CRISIS: HORMUZ BLOCKADE' : 'STANDARD OPERATIONS'}
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <button
          onClick={() => onToggle('NORMAL')}
          className={`flex-1 sm:flex-initial px-3 py-1.5 rounded transition-all flex items-center justify-center gap-1.5 font-bold ${
            !isCrisis
              ? 'bg-[#22c55e]/20 border border-[#22c55e] text-[#4ade80] shadow-[0_0_12px_rgba(34,197,94,0.3)]'
              : 'bg-[#1c2b3c] border border-[#45464d] text-[#c6c6cd] hover:text-[#d4e4fa] hover:border-[#bec6e0]'
          }`}
        >
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>NORMAL OPS</span>
        </button>

        <button
          onClick={() => onToggle('HORMUZ_CLOSURE')}
          className={`flex-1 sm:flex-initial px-3 py-1.5 rounded transition-all flex items-center justify-center gap-1.5 font-bold ${
            isCrisis
              ? 'bg-[#ef4444] text-white border border-[#ef4444] shadow-[0_0_15px_rgba(239,68,68,0.5)] animate-pulse'
              : 'bg-[#93000a]/30 border border-[#ef4444]/60 text-[#fca5a5] hover:bg-[#ef4444]/20'
          }`}
        >
          <AlertTriangle className="w-3.5 h-3.5" />
          <span>HORMUZ CLOSURE</span>
        </button>
      </div>
    </div>
  );
};
