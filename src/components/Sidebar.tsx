import React from 'react';
import { NavigationTab } from '../types';
import { UrjaSetuLogo } from './UrjaSetuLogo';
import {
  MapPin,
  BatteryCharging,
  Ship,
  Settings,
  AlertTriangle,
  Layers,
  ChevronLeft,
  ChevronRight,
  Radio,
  Cpu,
  Home
} from 'lucide-react';

interface SidebarProps {
  currentTab: NavigationTab;
  onSelectTab: (tab: NavigationTab) => void;
  isCrisisActive: boolean;
  onTriggerCrisis: () => void;
  mobileMenuOpen: boolean;
  setMobileMenuOpen: (open: boolean) => void;
  isCollapsed: boolean;
  setIsCollapsed: (collapsed: boolean) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentTab,
  onSelectTab,
  isCrisisActive,
  onTriggerCrisis,
  mobileMenuOpen,
  setMobileMenuOpen,
  isCollapsed,
  setIsCollapsed
}) => {
  const navItems: Array<{ tab: NavigationTab; label: string; icon: React.ReactNode; badge?: string }> = [
    { tab: 'landing', label: 'Command Center', icon: <Home className="w-4 h-4 text-cyan-400" /> },
    { tab: 'routes', label: 'Maritime Map', icon: <MapPin className="w-4 h-4 text-[#38bdf8]" /> },
    { tab: 'contingency', label: 'Contingency Stack', icon: <Layers className="w-4 h-4 text-[#38bdf8]" /> },
    { tab: 'optimizer', label: 'Reserve Optimizer', icon: <Cpu className="w-4 h-4 text-cyan-400" /> },
    { tab: 'rolling', label: 'Rolling Reserve', icon: <BatteryCharging className="w-4 h-4 text-[#38bdf8]" /> },
    { tab: 'shadow', label: 'Supply Confidence', icon: <Ship className="w-4 h-4 text-[#38bdf8]" />, badge: 'DARK' },
    { tab: 'news', label: 'Intelligence & News', icon: <Radio className="w-4 h-4 text-[#38bdf8] animate-pulse" />, badge: 'LIVE' },
    { tab: 'settings', label: 'Settings', icon: <Settings className="w-4 h-4 text-[#c6c6cd]" /> },
  ];

  return (
    <>
      {/* Mobile Drawer Backdrop Overlay */}
      {mobileMenuOpen && (
        <div
          onClick={() => setMobileMenuOpen(false)}
          className="fixed inset-0 bg-black/70 backdrop-blur-xs z-30 md:hidden transition-opacity"
        />
      )}

      {/* Sidebar Navigation Panel */}
      <aside className={`
        fixed md:sticky top-14 h-[calc(100vh-3.5rem)] bg-[#0d1c2d] border-r border-[#273647] flex flex-col py-3 z-30 transition-all duration-300 shrink-0
        ${mobileMenuOpen ? 'translate-x-0 w-64' : '-translate-x-full md:translate-x-0'}
        ${isCollapsed ? 'md:w-16' : 'md:w-56'}
      `}>
        {/* Sidebar Header / Toggle Button */}
        <div className={`px-3 mb-3 flex items-center ${isCollapsed ? 'justify-center' : 'justify-between'}`}>
          {!isCollapsed && (
            <div className="flex items-center gap-2">
              <UrjaSetuLogo size="sm" showText={false} />
              <div>
                <div className="font-mono text-xs font-bold text-[#d4e4fa] tracking-wider">COMMAND NAV</div>
                <div className="font-mono text-[9px] text-[#c6c6cd] uppercase">Tactical Suite</div>
              </div>
            </div>
          )}

          <button
            onClick={() => setIsCollapsed(!isCollapsed)}
            className="hidden md:flex text-[#c6c6cd] hover:text-[#38bdf8] p-1 rounded hover:bg-[#1c2b3c] transition-colors"
            title={isCollapsed ? "Expand Sidebar" : "Minimize Sidebar"}
          >
            {isCollapsed ? <ChevronRight className="w-4 h-4 text-[#38bdf8]" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        {/* Tactical Operational Views */}
        <div className="flex-1 overflow-y-auto px-2">
          <ul className="space-y-1">
            {navItems.map(item => (
              <li key={item.tab}>
                <button
                  onClick={() => { onSelectTab(item.tab); setMobileMenuOpen(false); }}
                  title={item.label}
                  className={`w-full flex items-center ${isCollapsed ? 'justify-center px-2' : 'justify-start px-3'} py-2 rounded font-mono text-xs uppercase tracking-wider transition-all text-left ${currentTab === item.tab
                      ? 'bg-[#1c2b3c] text-[#38bdf8] border-l-2 border-[#38bdf8] font-bold shadow-sm'
                      : 'text-[#c6c6cd] hover:text-[#d4e4fa] hover:bg-[#1c2b3c]'
                    }`}
                >
                  <span className="shrink-0">{item.icon}</span>
                  {!isCollapsed && (
                    <span className="ml-3 flex items-center justify-between w-full truncate">
                      <span>{item.label}</span>
                      {item.badge && (
                        <span className={`text-[9px] px-1.5 py-0.5 rounded font-bold ${item.badge === 'DARK' ? 'bg-[#93000a]/40 text-[#ffb4ab] border border-[#ffb4ab]/30' : 'bg-[#38bdf8]/20 text-[#38bdf8] border border-[#38bdf8]/30'
                          }`}>
                          {item.badge}
                        </span>
                      )}
                    </span>
                  )}
                </button>
              </li>
            ))}
          </ul>
        </div>

        {/* Sidebar Footer */}
        <div className="mt-auto px-2 space-y-2 pt-2 border-t border-[#273647]">
          <button
            onClick={onTriggerCrisis}
            title={isCrisisActive ? 'Deactivate Crisis Simulation' : 'Simulate Strait of Hormuz Blockade'}
            className={`w-full py-2 px-2 font-mono text-xs font-bold uppercase tracking-wider rounded flex items-center justify-center gap-2 transition-all ${isCrisisActive
                ? 'bg-[#ffb4ab] text-[#690005] hover:opacity-90'
                : 'bg-[#93000a]/30 text-[#ffb4ab] border border-[#ffb4ab]/40 hover:bg-[#93000a]/60'
              }`}
          >
            <AlertTriangle className="w-4 h-4 shrink-0" />
            {!isCollapsed && <span className="truncate text-[10px]">{isCrisisActive ? 'CRISIS ACTIVE' : 'SIMULATE CRISIS'}</span>}
          </button>

          {!isCollapsed && (
            <div className="text-center">
              <span className="font-mono text-[9px] text-[#c6c6cd] block">
                URJA SETU V7.4 // STABLE
              </span>
            </div>
          )}
        </div>
      </aside>
    </>
  );
};
