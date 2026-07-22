import React from 'react';
import { NavigationTab, ThreatLevel, FuelType } from '../types';
import { FUEL_TYPES_INFO } from '../data/mockData';
import { UrjaSetuLogo } from './UrjaSetuLogo';
import { 
  ShieldAlert, 
  AlertTriangle,
  Menu,
  Activity,
  Droplet,
  Snowflake,
  Flame,
  Home,
  Settings,
  PanelLeftClose,
  PanelLeftOpen,
  Radio
} from 'lucide-react';

interface HeaderProps {
  currentTab: NavigationTab;
  onSelectTab: (tab: NavigationTab) => void;
  currentFuel: FuelType;
  onSelectFuel: (fuel: FuelType) => void;
  threatLevel: ThreatLevel;
  reserveDays: number;
  onTriggerCrisis: () => void;
  isCrisisActive: boolean;
  mobileMenuOpen: boolean;
  setMobileMenuOpen: (open: boolean) => void;
  isSidebarCollapsed: boolean;
  setIsSidebarCollapsed: (collapsed: boolean) => void;
}

export const Header: React.FC<HeaderProps> = ({
  currentTab,
  onSelectTab,
  currentFuel,
  onSelectFuel,
  threatLevel,
  reserveDays,
  onTriggerCrisis,
  isCrisisActive,
  mobileMenuOpen,
  setMobileMenuOpen,
  isSidebarCollapsed,
  setIsSidebarCollapsed
}) => {
  return (
    <header className="bg-[#051424] border-b border-[#273647] w-full top-0 sticky flex justify-between items-center px-3 md:px-5 h-14 shrink-0 z-40 font-sans shadow-md">
      <div className="flex items-center gap-2.5">
        {/* Mobile menu trigger */}
        <button 
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="md:hidden text-[#d4e4fa] hover:bg-[#1c2b3c] p-1.5 rounded transition-colors"
          title="Toggle Navigation Menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        {/* Desktop Sidebar Collapse Toggle */}
        <button
          onClick={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
          className="hidden md:flex text-[#c6c6cd] hover:text-[#38bdf8] hover:bg-[#1c2b3c] p-1.5 rounded transition-colors border border-[#273647]"
          title={isSidebarCollapsed ? "Expand Sidebar Navigation" : "Minimize Sidebar Navigation"}
        >
          {isSidebarCollapsed ? <PanelLeftOpen className="w-4 h-4 text-[#38bdf8]" /> : <PanelLeftClose className="w-4 h-4" />}
        </button>

        <div 
          className="flex items-center gap-2 cursor-pointer group" 
          onClick={() => onSelectTab('landing')}
          title="Return to Urja Setu Overview Landing Page"
        >
          <UrjaSetuLogo size="sm" showText={false} />
          <div>
            <div className="font-mono text-xs tracking-widest text-[#d4e4fa] font-extrabold flex items-center gap-2 group-hover:text-[#38bdf8] transition-colors">
              URJA SETU
            </div>
            <div className="text-[9px] text-[#c6c6cd] font-mono uppercase hidden lg:block">Tactical Energy Command Center</div>
          </div>
        </div>
      </div>

      {/* Global Commodity / Fuel Selector */}
      <div className="hidden sm:flex items-center bg-[#0d1c2d] p-1 rounded-lg border border-[#273647] font-mono text-xs">
        <span className="text-[10px] text-[#c6c6cd] uppercase font-bold px-2 hidden xl:inline">
          COMMODITY:
        </span>
        <button
          onClick={() => onSelectFuel('CRUDE')}
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded transition-all font-bold ${
            currentFuel === 'CRUDE'
              ? 'bg-[#38bdf8] text-[#051424] shadow'
              : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
          }`}
        >
          <Droplet className="w-3.5 h-3.5" />
          <span>CRUDE</span>
        </button>

        <button
          onClick={() => onSelectFuel('LNG')}
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded transition-all font-bold ${
            currentFuel === 'LNG'
              ? 'bg-cyan-400 text-[#051424] shadow'
              : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
          }`}
        >
          <Snowflake className="w-3.5 h-3.5" />
          <span>LNG</span>
        </button>

        <button
          onClick={() => onSelectFuel('LPG')}
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded transition-all font-bold ${
            currentFuel === 'LPG'
              ? 'bg-orange-400 text-[#051424] shadow'
              : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
          }`}
        >
          <Flame className="w-3.5 h-3.5" />
          <span>LPG</span>
        </button>
      </div>

      {/* Right Metrics & Quick Controls */}
      <div className="flex items-center gap-2 md:gap-3">
        <div className="flex items-center gap-2 font-mono text-xs">
          <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded border ${
            isCrisisActive 
              ? 'bg-[#93000a]/30 border-[#ffb4ab] text-[#ffb4ab] animate-pulse shadow-[0_0_10px_#ffb4ab]' 
              : 'bg-[#1c2b3c] border-[#273647] text-[#ffb4ab]'
          }`}>
            <AlertTriangle className="w-3.5 h-3.5" />
            <span className="font-semibold uppercase text-[10px] md:text-[11px]">{threatLevel}</span>
          </div>

          <div className={`hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded border border-[#273647] ${
            reserveDays <= 12 ? 'bg-[#93000a]/20 text-[#ffb4ab]' : 'bg-[#0f172a] text-[#d4e4fa]'
          }`}>
            <Activity className="w-3.5 h-3.5 text-[#38bdf8]" />
            <span className="text-[11px]">{FUEL_TYPES_INFO[currentFuel].shortLabel} COVER: <strong className="font-bold">{reserveDays} DAYS</strong></span>
          </div>
        </div>

        {/* Action buttons */}
        <div className="flex items-center gap-2 border-l border-[#273647] pl-2.5">
          <button 
            onClick={onTriggerCrisis}
            className={`hidden md:flex items-center gap-1.5 px-2.5 py-1 font-mono text-xs rounded border transition-all ${
              isCrisisActive 
                ? 'bg-[#ffb4ab] text-[#690005] font-bold border-[#ffb4ab] hover:bg-white' 
                : 'bg-[#1c2b3c] text-[#ffb4ab] border-[#ffb4ab]/40 hover:bg-[#93000a]/30'
            }`}
            title={isCrisisActive ? 'Deactivate Crisis Simulation' : 'Inject Strait of Hormuz Disruption Crisis'}
          >
            <ShieldAlert className="w-3.5 h-3.5" />
            <span className="text-[11px]">{isCrisisActive ? 'CRISIS ACTIVE' : 'SIMULATE CRISIS'}</span>
          </button>

          <button 
            onClick={() => onSelectTab('news')}
            className={`flex items-center gap-1.5 px-2.5 py-1 transition-colors rounded text-xs font-mono border ${
              currentTab === 'news'
                ? 'bg-[#38bdf8] text-[#051424] font-bold border-[#38bdf8]'
                : 'text-[#38bdf8] bg-[#1c2b3c] hover:bg-[#273647] border-[#38bdf8]/30'
            }`}
            title="View Live Updates & Maritime News Wire"
          >
            <Radio className="w-3.5 h-3.5 animate-pulse" />
            <span className="hidden lg:inline text-[11px]">Live Wire</span>
          </button>

          <button 
            onClick={() => onSelectTab('landing')}
            className="flex items-center gap-1 text-[#38bdf8] bg-[#1c2b3c] hover:bg-[#273647] px-2.5 py-1 transition-colors rounded text-xs font-mono border border-[#38bdf8]/30"
            title="View Public Landing Page Overview"
          >
            <Home className="w-3.5 h-3.5" />
            <span className="hidden sm:inline text-[11px]">Overview</span>
          </button>

          <button 
            onClick={() => onSelectTab('settings')}
            className="text-[#c6c6cd] hover:text-[#38bdf8] hover:bg-[#1c2b3c] p-1.5 transition-colors rounded border border-transparent hover:border-[#273647]"
            title="System Settings"
          >
            <Settings className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
