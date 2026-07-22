import React, { useState } from 'react';
import { Layers, ChevronDown, ChevronUp, Info } from 'lucide-react';

interface LegendProps {
  layerVisibility: {
    ports: boolean;
    routes: boolean;
    ships: boolean;
    chokepoints: boolean;
    riskOverlays: boolean;
  };
  onToggleLayer: (layerKey: keyof LegendProps['layerVisibility']) => void;
}

export const Legend: React.FC<LegendProps> = ({ layerVisibility, onToggleLayer }) => {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="bg-[#0a1826]/90 border border-[#45464d] backdrop-blur-md rounded-lg shadow-xl font-mono text-xs text-[#d4e4fa] max-w-xs w-full overflow-hidden transition-all">
      <div 
        onClick={() => setCollapsed(!collapsed)}
        className="p-3 bg-[#0d1c2d] border-b border-[#45464d] flex justify-between items-center cursor-pointer select-none hover:bg-[#1c2b3c]"
      >
        <div className="flex items-center gap-2 font-bold tracking-wider uppercase text-[#bec6e0]">
          <Layers className="w-4 h-4 text-[#bec6e0]" />
          <span>Corridor Telemetry Legend</span>
        </div>
        <button className="text-[#c6c6cd]">
          {collapsed ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </button>
      </div>

      {!collapsed && (
        <div className="p-3 space-y-4">
          {/* Route Status Legend */}
          <div className="space-y-1.5">
            <div className="text-[10px] text-[#c6c6cd] uppercase font-bold tracking-wider">MARITIME CORRIDOR STATUS</div>
            <div className="grid grid-cols-1 gap-1 text-[11px]">
              <div className="flex items-center gap-2">
                <span className="w-3 h-1 bg-[#22c55e] rounded-full shadow-[0_0_6px_#22c55e]" />
                <span>Normal Operations Route</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-3 h-1 bg-[#f97316] rounded-full shadow-[0_0_6px_#f97316]" />
                <span>Contingency / Bypass Corridor</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-3 h-1 bg-[#ef4444] rounded-full shadow-[0_0_6px_#ef4444]" />
                <span>Blocked / Disrupt Zone</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-3 h-1 bg-[#9ca3af] rounded-full" />
                <span>Low Confidence Corridor</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-3 h-1 bg-[#a855f7] rounded-full shadow-[0_0_6px_#a855f7]" />
                <span>Last Resort / Shadow Fleet Corridor</span>
              </div>
            </div>
          </div>

          {/* Layer Control Toggles */}
          <div className="space-y-1.5 border-t border-[#45464d]/60 pt-2.5">
            <div className="text-[10px] text-[#c6c6cd] uppercase font-bold tracking-wider">MAP LAYERS (TOGGLE)</div>
            <div className="grid grid-cols-2 gap-1.5 text-[11px]">
              <label className="flex items-center gap-2 cursor-pointer hover:text-white">
                <input
                  type="checkbox"
                  checked={layerVisibility.ports}
                  onChange={() => onToggleLayer('ports')}
                  className="accent-[#bec6e0] rounded"
                />
                <span>Ports</span>
              </label>

              <label className="flex items-center gap-2 cursor-pointer hover:text-white">
                <input
                  type="checkbox"
                  checked={layerVisibility.routes}
                  onChange={() => onToggleLayer('routes')}
                  className="accent-[#bec6e0] rounded"
                />
                <span>Corridors</span>
              </label>

              <label className="flex items-center gap-2 cursor-pointer hover:text-white">
                <input
                  type="checkbox"
                  checked={layerVisibility.ships}
                  onChange={() => onToggleLayer('ships')}
                  className="accent-[#bec6e0] rounded"
                />
                <span>Vessels</span>
              </label>

              <label className="flex items-center gap-2 cursor-pointer hover:text-white">
                <input
                  type="checkbox"
                  checked={layerVisibility.chokepoints}
                  onChange={() => onToggleLayer('chokepoints')}
                  className="accent-[#bec6e0] rounded"
                />
                <span>Chokepoints</span>
              </label>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
