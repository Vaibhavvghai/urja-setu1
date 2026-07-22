import React, { useState } from 'react';
import { NavigationTab, ThreatLevel, FuelType } from '../types';
import { FUEL_TYPES_INFO } from '../data/mockData';
import { UrjaSetuLogo } from './UrjaSetuLogo';
import { 
  MapPin, 
  BatteryCharging, 
  Ship, 
  Settings, 
  ShieldAlert, 
  AlertTriangle,
  Menu,
  Activity,
  Layers,
  Droplet,
  Snowflake,
  Flame,
  Home,
  ChevronLeft,
  ChevronRight,
  PanelLeftClose,
  PanelLeftOpen
} from 'lucide-react';

interface NavigationProps {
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
}

export const Navigation: React.FC<NavigationProps> = ({
  currentTab,
  onSelectTab,
  currentFuel,
  onSelectFuel,
  threatLevel,
  reserveDays,
  onTriggerCrisis,
  isCrisisActive,
  mobileMenuOpen,
  setMobileMenuOpen
}) => {
  // Collapsible sidebar state for desktop
  const [isCollapsed, setIsCollapsed] = useState<boolean>(false);

  return (
    <>
      {/* Mobile Drawer Backdrop Overlay - prevents layout overlay issues */}
      {mobileMenuOpen && (
        <div 
          onClick={() => setMobileMenuOpen(false)}
          className="fixed inset-0 bg-black/70 backdrop-blur-xs z-30 md:hidden transition-opacity"
        />
      )}

      {/* Top Header Console Bar for Main Dashboard */}
      <header className="bg-[#051424] border-b border-[#273647] w-full top-0 sticky flex justify-between items-center px-4 md:px-5 h-14 shrink-0 z-40 font-sans shadow-md">
        <div className="flex items-center gap-3">
          <button 
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden text-[#d4e4fa] hover:bg-[#1c2b3c] p-2 rounded transition-colors"
            title="Toggle Navigation Menu"
          >
            <Menu className="w-5 h-5" />
          </button>

          {/* Desktop Sidebar Collapse / Expand Toggle Button in Header */}
          <button
            onClick={() => setIsCollapsed(!isCollapsed)}
            className="hidden md:flex text-[#c6c6cd] hover:text-[#38bdf8] hover:bg-[#1c2b3c] p-1.5 rounded transition-colors border border-[#273647]"
            title={isCollapsed ? "Expand Sidebar Navigation" : "Minimize Sidebar Navigation"}
          >
            {isCollapsed ? <PanelLeftOpen className="w-4 h-4 text-[#38bdf8]" /> : <PanelLeftClose className="w-4 h-4" />}
          </button>

          <div 
            className="flex items-center gap-2 cursor-pointer group" 
            onClick={() => onSelectTab('landing')}
            title="Go to Urja Setu Landing Page"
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

        {/* Global Fuel Selector Control in Header */}
        <div className="hidden sm:flex items-center bg-[#0d1c2d] p-1 rounded-lg border border-[#273647] font-mono text-xs">
          <span className="text-[10px] text-[#c6c6cd] uppercase font-bold px-2.5 hidden xl:inline">
            COMMODITY:
          </span>
          <button
            onClick={() => onSelectFuel('CRUDE')}
            className={`flex items-center gap-1.5 px-3 py-1 rounded transition-all font-bold ${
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
            className={`flex items-center gap-1.5 px-3 py-1 rounded transition-all font-bold ${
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
            className={`flex items-center gap-1.5 px-3 py-1 rounded transition-all font-bold ${
              currentFuel === 'LPG'
                ? 'bg-orange-400 text-[#051424] shadow'
                : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
            }`}
          >
            <Flame className="w-3.5 h-3.5" />
            <span>LPG</span>
          </button>
        </div>

        {/* Threat Level & Reserve Metrics */}
        <div className="flex items-center gap-2 md:gap-4">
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

          {/* Quick Actions & Landing Page Trigger */}
          <div className="flex items-center gap-2 border-l border-[#273647] pl-3">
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
              onClick={() => onSelectTab('landing')}
              className="flex items-center gap-1 text-[#38bdf8] bg-[#1c2b3c] hover:bg-[#273647] px-2.5 py-1 transition-colors rounded text-xs font-mono border border-[#38bdf8]/30"
              title="View Public Landing Page & Protocol Info"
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

      {/* Sub-Header Mobile / Tablet Fuel Switcher Strip */}
      <div className="sm:hidden bg-[#0d1c2d] border-b border-[#273647] px-3 py-1.5 flex items-center justify-between font-mono text-xs z-30">
        <span className="text-[10px] text-[#c6c6cd] font-bold">COMMODITY:</span>
        <div className="flex items-center gap-1 bg-[#051424] p-0.5 rounded border border-[#273647]">
          <button
            onClick={() => onSelectFuel('CRUDE')}
            className={`px-2 py-0.5 rounded text-[10px] font-bold ${
              currentFuel === 'CRUDE' ? 'bg-[#38bdf8] text-[#051424]' : 'text-[#c6c6cd]'
            }`}
          >
            CRUDE
          </button>
          <button
            onClick={() => onSelectFuel('LNG')}
            className={`px-2 py-0.5 rounded text-[10px] font-bold ${
              currentFuel === 'LNG' ? 'bg-cyan-400 text-[#051424]' : 'text-[#c6c6cd]'
            }`}
          >
            LNG
          </button>
          <button
            onClick={() => onSelectFuel('LPG')}
            className={`px-2 py-0.5 rounded text-[10px] font-bold ${
              currentFuel === 'LPG' ? 'bg-orange-400 text-[#051424]' : 'text-[#c6c6cd]'
            }`}
          >
            LPG
          </button>
        </div>
      </div>

      {/* Collapsible SideNavBar (Responsive & Non-Overlaying Desktop Sidebar) */}
      <nav className={`
        fixed md:sticky top-14 h-[calc(100vh-3.5rem)] bg-[#0d1c2d] border-r border-[#273647] flex flex-col py-4 z-40 transition-all duration-300 shrink-0
        ${mobileMenuOpen ? 'translate-x-0 w-64' : '-translate-x-full md:translate-x-0'}
        ${isCollapsed ? 'md:w-16' : 'md:w-60'}
      `}>
        {/* Header inside Sidebar */}
        <div className={`px-3 mb-4 flex items-center ${isCollapsed ? 'justify-center' : 'justify-between'}`}>
          {!isCollapsed && (
            <div className="flex items-center gap-2">
              <UrjaSetuLogo size="sm" showText={false} />
              <div>
                <div className="font-mono text-xs font-bold text-[#d4e4fa] tracking-wider">COMMAND NAV</div>
                <div className="font-mono text-[9px] text-[#c6c6cd] uppercase">Tactical Suite</div>
              </div>
            </div>
          )}

          {/* Desktop Toggle Minimize Button */}
          <button
            onClick={() => setIsCollapsed(!isCollapsed)}
            className="hidden md:flex text-[#c6c6cd] hover:text-[#38bdf8] p-1 rounded hover:bg-[#1c2b3c] transition-colors"
            title={isCollapsed ? "Expand Sidebar" : "Collapse Sidebar"}
          >
            {isCollapsed ? <ChevronRight className="w-4 h-4 text-[#38bdf8]" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        {/* Operational Tab List - Landing Page Removed from Main Dashboard List */}
        <div className="flex-1 overflow-y-auto px-2">
          <ul className="space-y-1.5">
            <li>
              <button
                onClick={() => { onSelectTab('routes'); setMobileMenuOpen(false); }}
                title="Route Intelligence - Real-Time Vessel AIS Telemetry & Chokepoints"
                className={`w-full flex items-center ${isCollapsed ? 'justify-center px-2' : 'justify-start px-3'} py-2.5 rounded font-mono text-xs uppercase tracking-wider transition-all text-left ${
                  currentTab === 'routes'
                    ? 'bg-[#1c2b3c] text-[#38bdf8] border-l-2 border-[#38bdf8] font-bold shadow-sm'
                    : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
                }`}
              >
                <MapPin className="w-4 h-4 shrink-0 text-[#38bdf8]" />
                {!isCollapsed && <span className="ml-3 truncate">Route Intelligence</span>}
              </button>
            </li>

            <li>
              <button
                onClick={() => { onSelectTab('rolling'); setMobileMenuOpen(false); }}
                title="Rolling Reserve - Dynamic Cargo Divert Allocation"
                className={`w-full flex items-center ${isCollapsed ? 'justify-center px-2' : 'justify-start px-3'} py-2.5 rounded font-mono text-xs uppercase tracking-wider transition-all text-left ${
                  currentTab === 'rolling'
                    ? 'bg-[#1c2b3c] text-[#38bdf8] border-l-2 border-[#38bdf8] font-bold shadow-sm'
                    : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
                }`}
              >
                <BatteryCharging className="w-4 h-4 shrink-0 text-[#38bdf8]" />
                {!isCollapsed && <span className="ml-3 truncate">Rolling Reserve</span>}
              </button>
            </li>

            <li>
              <button
                onClick={() => { onSelectTab('shadow'); setMobileMenuOpen(false); }}
                title="Shadow Fleet - Stealth Transport Deployment"
                className={`w-full flex items-center ${isCollapsed ? 'justify-center px-2' : 'justify-start px-3'} py-2.5 rounded font-mono text-xs uppercase tracking-wider transition-all text-left ${
                  currentTab === 'shadow'
                    ? 'bg-[#1c2b3c] text-[#38bdf8] border-l-2 border-[#38bdf8] font-bold shadow-sm'
                    : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
                }`}
              >
                <Ship className="w-4 h-4 shrink-0 text-[#38bdf8]" />
                {!isCollapsed && (
                  <span className="ml-3 flex items-center justify-between w-full truncate">
                    <span>Shadow Fleet</span>
                    <span className="text-[9px] bg-[#93000a]/40 text-[#ffb4ab] px-1.5 py-0.5 rounded border border-[#ffb4ab]/30 font-semibold">DARK</span>
                  </span>
                )}
              </button>
            </li>

            <li>
              <button
                onClick={() => { onSelectTab('contingency'); setMobileMenuOpen(false); }}
                title="Contingency Stack - Policy Levers & Molecular Compatibility Engine"
                className={`w-full flex items-center ${isCollapsed ? 'justify-center px-2' : 'justify-start px-3'} py-2.5 rounded font-mono text-xs uppercase tracking-wider transition-all text-left ${
                  currentTab === 'contingency'
                    ? 'bg-[#1c2b3c] text-[#38bdf8] border-l-2 border-[#38bdf8] font-bold shadow-sm'
                    : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
                }`}
              >
                <Layers className="w-4 h-4 shrink-0 text-[#38bdf8]" />
                {!isCollapsed && <span className="ml-3 truncate">Contingency Stack</span>}
              </button>
            </li>

            <li>
              <button
                onClick={() => { onSelectTab('settings'); setMobileMenuOpen(false); }}
                title="Settings & Threat Level Config"
                className={`w-full flex items-center ${isCollapsed ? 'justify-center px-2' : 'justify-start px-3'} py-2.5 rounded font-mono text-xs uppercase tracking-wider transition-all text-left ${
                  currentTab === 'settings'
                    ? 'bg-[#1c2b3c] text-[#38bdf8] border-l-2 border-[#38bdf8] font-bold shadow-sm'
                    : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
                }`}
              >
                <Settings className="w-4 h-4 shrink-0 text-[#c6c6cd]" />
                {!isCollapsed && <span className="ml-3 truncate">Settings</span>}
              </button>
            </li>
          </ul>
        </div>

        {/* Bottom Navigation Footer */}
        <div className="mt-auto px-2 space-y-2 pt-3 border-t border-[#273647]">
          <button 
            onClick={onTriggerCrisis}
            title={isCrisisActive ? 'Deactivate Crisis Simulation' : 'Simulate Strait of Hormuz Blockade'}
            className={`w-full py-2 px-2 font-mono text-xs font-bold uppercase tracking-wider rounded flex items-center justify-center gap-2 transition-all ${
              isCrisisActive
                ? 'bg-[#ffb4ab] text-[#690005] hover:opacity-90'
                : 'bg-[#93000a]/30 text-[#ffb4ab] border border-[#ffb4ab]/40 hover:bg-[#93000a]/60'
            }`}
          >
            <AlertTriangle className="w-4 h-4 shrink-0" />
            {!isCollapsed && <span className="truncate text-[10px]">{isCrisisActive ? 'CRISIS ACTIVE' : 'SIMULATE CRISIS'}</span>}
          </button>

          {!isCollapsed && (
            <div className="space-y-0.5 text-center">
              <span className="font-mono text-[9px] text-[#c6c6cd] block">
                URJA SETU V7.4 // STABLE
              </span>
            </div>
          )}
        </div>
      </nav>
    </>
  );
};
