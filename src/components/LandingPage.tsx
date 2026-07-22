import React, { useState } from 'react';
import { NavigationTab, FuelType, ThreatLevel } from '../types';
import { FUEL_TYPES_INFO } from '../data/mockData';
import { UrjaSetuLogo } from './UrjaSetuLogo';
import { 
  Crosshair, 
  Package, 
  ArrowRightLeft, 
  Ship, 
  Lock, 
  AlertOctagon, 
  BarChart3, 
  Rocket, 
  Bell,
  User,
  ArrowRight,
  Info,
  Droplet,
  Snowflake,
  Flame,
  SlidersHorizontal,
  ChevronRight
} from 'lucide-react';

interface LandingPageProps {
  onNavigate: (tab: NavigationTab) => void;
  onTriggerCrisis: () => void;
  isCrisisActive: boolean;
  reserveDays: number;
  threatLevel: ThreatLevel;
  currentFuel: FuelType;
  onSelectFuel: (fuel: FuelType) => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({
  onNavigate,
  onTriggerCrisis,
  isCrisisActive,
  reserveDays,
  threatLevel,
  currentFuel,
  onSelectFuel
}) => {
  const [showProtocolModal, setShowProtocolModal] = useState(false);
  const activeFuelInfo = FUEL_TYPES_INFO[currentFuel];

  return (
    <div className="w-full min-h-screen bg-[#051424] text-[#d4e4fa] font-sans relative flex flex-col justify-between selection:bg-[#38bdf8]/30">
      {/* Background Grid Lines Pattern */}
      <div 
        className="fixed inset-0 pointer-events-none opacity-15 z-0"
        style={{
          backgroundImage: `
            linear-gradient(to right, rgba(148, 163, 184, 0.15) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(148, 163, 184, 0.15) 1px, transparent 1px)
          `,
          backgroundSize: '28px 28px'
        }}
      />

      {/* Top Header Bar */}
      <header className="w-full border-b border-[#273647] bg-[#051424]/95 backdrop-blur-md px-4 md:px-6 py-2.5 flex justify-between items-center sticky top-0 z-30 font-mono text-xs shadow-md">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 cursor-pointer" onClick={() => onNavigate('landing')}>
            <UrjaSetuLogo size="sm" showText={false} />
            <span className="font-extrabold text-sm tracking-widest text-[#d4e4fa]">
              URJA SETU
            </span>
          </div>
        </div>

        {/* Commodity Selector */}
        <div className="hidden sm:flex items-center bg-[#0d1c2d] p-1 rounded border border-[#273647] gap-1">
          <button
            onClick={() => onSelectFuel('CRUDE')}
            className={`px-2.5 py-1 rounded text-[10px] font-bold transition-all flex items-center gap-1 ${
              currentFuel === 'CRUDE' ? 'bg-[#38bdf8] text-[#051424]' : 'text-[#c6c6cd] hover:text-white'
            }`}
          >
            <Droplet className="w-3 h-3" />
            <span>CRUDE</span>
          </button>
          <button
            onClick={() => onSelectFuel('LNG')}
            className={`px-2.5 py-1 rounded text-[10px] font-bold transition-all flex items-center gap-1 ${
              currentFuel === 'LNG' ? 'bg-cyan-400 text-[#051424]' : 'text-[#c6c6cd] hover:text-white'
            }`}
          >
            <Snowflake className="w-3 h-3" />
            <span>LNG</span>
          </button>
          <button
            onClick={() => onSelectFuel('LPG')}
            className={`px-2.5 py-1 rounded text-[10px] font-bold transition-all flex items-center gap-1 ${
              currentFuel === 'LPG' ? 'bg-orange-400 text-[#051424]' : 'text-[#c6c6cd] hover:text-white'
            }`}
          >
            <Flame className="w-3 h-3" />
            <span>LPG</span>
          </button>
        </div>

        {/* Right Status Indicators */}
        <div className="flex items-center gap-3 md:gap-4 text-[11px] font-mono">
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${isCrisisActive ? 'bg-[#ffb4ab] animate-ping' : 'bg-red-500'}`} />
            <span className="text-[#ffb4ab] font-bold tracking-wider uppercase">
              THREAT: {threatLevel}
            </span>
          </div>

          <div className="hidden sm:block border-l border-[#273647] pl-3 text-[#c6c6cd]">
            RESERVE: <strong className="text-[#d4e4fa] font-bold">{reserveDays} DAYS</strong>
          </div>

          <div className="flex items-center gap-1.5 border-l border-[#273647] pl-3">
            <button 
              onClick={() => onNavigate('settings')}
              className="hover:text-white p-1 rounded hover:bg-[#1c2b3c] transition-colors text-[#c6c6cd]" 
              title="Settings"
            >
              <SlidersHorizontal className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Content Area - Optimized Top Alignment & Minimal Vertical Scrolling */}
      <main className="max-w-6xl mx-auto w-full px-4 sm:px-6 py-4 md:py-6 space-y-8 relative z-10">

        {/* HERO SECTION - Compact, Centered at Top of Viewport */}
        <section className="flex flex-col items-center text-center space-y-4 pt-2">
          
          {/* Logo Badge Container */}
          <div className="p-3 rounded-xl bg-[#0d1c2d]/90 border border-[#273647] backdrop-blur-md shadow-[0_0_30px_rgba(56,189,248,0.2)] inline-flex flex-col items-center justify-center transition-all hover:scale-105">
            <UrjaSetuLogo size="lg" showText={true} />
          </div>

          {/* Title & Tagline */}
          <div className="space-y-2 max-w-3xl">
            <h1 className="font-extrabold text-2xl sm:text-3xl md:text-4xl text-[#d4e4fa] tracking-tight uppercase leading-tight font-sans">
              NATIONAL ENERGY RESILIENCE <br />
              <span className="text-[#38bdf8]">&amp; TACTICAL SUPPLY INTELLIGENCE</span>
            </h1>
            <p className="text-xs sm:text-sm text-[#c6c6cd] leading-relaxed max-w-2xl mx-auto font-sans">
              Automated contingency orchestration for critical {activeFuelInfo.label.toLowerCase()} energy infrastructure. Monitor maritime chokepoints, deploy shadow fleets, and maintain operational continuity under disruption.
            </p>
          </div>

          {/* Primary Action CTA Buttons */}
          <div className="flex flex-wrap items-center justify-center gap-3 w-full max-w-md pt-1">
            <button
              onClick={() => onNavigate('routes')}
              className="flex-1 min-w-[200px] px-6 py-3 bg-[#d4e4fa] text-[#051424] font-mono text-xs font-extrabold uppercase tracking-wider rounded border border-[#d4e4fa] flex items-center justify-center gap-2 hover:bg-white hover:border-white transition-all shadow-lg active:scale-95"
            >
              <ArrowRight className="w-4 h-4" />
              <span>ENTER COMMAND CENTER</span>
            </button>

            <button
              onClick={() => setShowProtocolModal(true)}
              className="px-5 py-3 bg-[#0d1c2d] border border-[#273647] text-[#d4e4fa] font-mono text-xs font-bold uppercase tracking-wider rounded flex items-center justify-center gap-2 hover:bg-[#1c2b3c] hover:border-[#38bdf8]/50 transition-all active:scale-95"
            >
              <Info className="w-4 h-4 text-[#38bdf8]" />
              <span>SYSTEM PROTOCOL</span>
            </button>
          </div>
        </section>

        {/* TACTICAL CAPABILITIES - Grid of 4 Direct Redirection Cards */}
        <section className="space-y-3">
          <div className="flex items-center justify-between border-b border-[#273647] pb-2">
            <div className="flex items-center gap-2.5">
              <div className="w-1.5 h-4 bg-[#38bdf8] rounded-sm" />
              <h2 className="font-mono font-bold text-sm text-[#d4e4fa] uppercase tracking-wider">
                TACTICAL CAPABILITIES &amp; MODULE DIRECTORY
              </h2>
            </div>
            <span className="font-mono text-[10px] text-[#c6c6cd] hidden sm:inline">
              SELECT MODULE TO LAUNCH COMMAND DASHBOARD
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {/* Card 1: Chokepoint Monitoring -> Routes */}
            <div 
              onClick={() => onNavigate('routes')}
              className="bg-[#0d1c2d] border border-[#273647] rounded-lg p-4 relative overflow-hidden group hover:border-[#38bdf8] hover:shadow-[0_0_20px_rgba(56,189,248,0.15)] transition-all cursor-pointer flex flex-col justify-between h-full"
            >
              <div className="absolute top-0 left-0 w-1 h-full bg-[#ffb4ab]" />
              <div>
                <div className="flex justify-between items-start mb-2.5">
                  <Crosshair className="w-5 h-5 text-[#ffb4ab]" />
                  <span className="font-mono text-[9px] text-[#c6c6cd] border border-[#273647] px-1.5 py-0.5 rounded">SYS_01</span>
                </div>
                <h3 className="font-mono text-xs font-bold text-[#d4e4fa] uppercase mb-1.5 flex items-center gap-1 group-hover:text-[#38bdf8] transition-colors">
                  <span>CHOKEPOINT MONITORING</span>
                  <ChevronRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 transition-opacity" />
                </h3>
                <p className="text-[11px] text-[#c6c6cd] leading-normal mb-4 font-sans">
                  Real-time telemetry on global maritime transit bottlenecks (Hormuz, Malacca, Suez) with reroute calculations.
                </p>
              </div>
              <div className="pt-2 border-t border-[#273647] flex justify-between items-center font-mono text-[10px]">
                <span className="text-[#ffb4ab] font-bold">STATUS: {isCrisisActive ? 'CRISIS' : 'ACTIVE'}</span>
                <span className="text-[#38bdf8] font-bold group-hover:underline">LAUNCH &rarr;</span>
              </div>
            </div>

            {/* Card 2: Strategic Reserve -> Contingency Stack */}
            <div 
              onClick={() => onNavigate('contingency')}
              className="bg-[#0d1c2d] border border-[#273647] rounded-lg p-4 relative overflow-hidden group hover:border-[#38bdf8] hover:shadow-[0_0_20px_rgba(56,189,248,0.15)] transition-all cursor-pointer flex flex-col justify-between h-full"
            >
              <div className="absolute top-0 left-0 w-1 h-full bg-[#38bdf8]" />
              <div>
                <div className="flex justify-between items-start mb-2.5">
                  <Package className="w-5 h-5 text-[#38bdf8]" />
                  <span className="font-mono text-[9px] text-[#c6c6cd] border border-[#273647] px-1.5 py-0.5 rounded">SYS_02</span>
                </div>
                <h3 className="font-mono text-xs font-bold text-[#d4e4fa] uppercase mb-1.5 flex items-center gap-1 group-hover:text-[#38bdf8] transition-colors">
                  <span>CONTINGENCY STACK</span>
                  <ChevronRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 transition-opacity" />
                </h3>
                <p className="text-[11px] text-[#c6c6cd] leading-normal mb-4 font-sans">
                  Multi-lever policy levers, stockpile drawdowns, and molecular refinery/facility chemical compatibility checks.
                </p>
              </div>
              <div className="pt-2 border-t border-[#273647] flex justify-between items-center font-mono text-[10px]">
                <span className="text-[#38bdf8] font-bold">COVER: {reserveDays} DAYS</span>
                <span className="text-[#38bdf8] font-bold group-hover:underline">LAUNCH &rarr;</span>
              </div>
            </div>

            {/* Card 3: Rolling Reserve -> Rolling */}
            <div 
              onClick={() => onNavigate('rolling')}
              className="bg-[#0d1c2d] border border-[#273647] rounded-lg p-4 relative overflow-hidden group hover:border-[#38bdf8] hover:shadow-[0_0_20px_rgba(56,189,248,0.15)] transition-all cursor-pointer flex flex-col justify-between h-full"
            >
              <div className="absolute top-0 left-0 w-1 h-full bg-[#38bdf8]" />
              <div>
                <div className="flex justify-between items-start mb-2.5">
                  <ArrowRightLeft className="w-5 h-5 text-[#38bdf8]" />
                  <span className="font-mono text-[9px] text-[#c6c6cd] border border-[#273647] px-1.5 py-0.5 rounded">SYS_03</span>
                </div>
                <h3 className="font-mono text-xs font-bold text-[#d4e4fa] uppercase mb-1.5 flex items-center gap-1 group-hover:text-[#38bdf8] transition-colors">
                  <span>ROLLING RESERVE</span>
                  <ChevronRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 transition-opacity" />
                </h3>
                <p className="text-[11px] text-[#c6c6cd] leading-normal mb-4 font-sans">
                  Dynamic split-cargo allocation (70/30) and in-transit reroute diversion algorithms for regional ports.
                </p>
              </div>
              <div className="pt-2 border-t border-[#273647] flex justify-between items-center font-mono text-[10px]">
                <span className="text-[#38bdf8] font-bold">DIVERSION: READY</span>
                <span className="text-[#38bdf8] font-bold group-hover:underline">LAUNCH &rarr;</span>
              </div>
            </div>

            {/* Card 4: Shadow Fleet -> Shadow */}
            <div 
              onClick={() => onNavigate('shadow')}
              className="bg-[#0d1c2d] border border-[#273647] rounded-lg p-4 relative overflow-hidden group hover:border-[#38bdf8] hover:shadow-[0_0_20px_rgba(56,189,248,0.15)] transition-all cursor-pointer flex flex-col justify-between h-full"
            >
              <div className="absolute top-0 left-0 w-1 h-full bg-[#738298]" />
              <div>
                <div className="flex justify-between items-start mb-2.5">
                  <Ship className="w-5 h-5 text-[#738298]" />
                  <span className="font-mono text-[9px] text-[#c6c6cd] border border-[#273647] px-1.5 py-0.5 rounded">SYS_04</span>
                </div>
                <h3 className="font-mono text-xs font-bold text-[#d4e4fa] uppercase mb-1.5 flex items-center gap-1 group-hover:text-[#38bdf8] transition-colors">
                  <span>SHADOW FLEET</span>
                  <ChevronRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 transition-opacity" />
                </h3>
                <p className="text-[11px] text-[#c6c6cd] leading-normal mb-4 font-sans">
                  Dark-mode AIS stealth shuttle tracking, confidence scoring, and unflagged transport capacity deployment.
                </p>
              </div>
              <div className="pt-2 border-t border-[#273647] flex justify-between items-center font-mono text-[10px]">
                <span className="text-[#738298] font-bold">DARK PROTOCOL</span>
                <span className="text-[#38bdf8] font-bold group-hover:underline">LAUNCH &rarr;</span>
              </div>
            </div>
          </div>
        </section>

        {/* CONTINGENCY EXECUTION MATRIX SUMMARY */}
        <section className="bg-[#0d1c2d] border border-[#273647] p-5 rounded-lg space-y-3">
          <div className="flex justify-between items-center border-b border-[#273647] pb-2">
            <div>
              <h2 className="font-mono font-bold text-xs text-[#d4e4fa] uppercase tracking-wider">
                CONTINGENCY RESPONSE MATRIX
              </h2>
              <p className="font-mono text-[10px] text-[#c6c6cd]">
                Automated Disruption Handling Architecture
              </p>
            </div>
            <button
              onClick={() => onNavigate('routes')}
              className="text-[#38bdf8] hover:underline font-mono text-[11px] font-bold flex items-center gap-1"
            >
              Open Live Telemetry &rarr;
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div className="bg-[#051424] p-3 rounded border border-[#273647] space-y-1.5">
              <div className="flex items-center gap-2 text-[#ffb4ab] font-mono text-xs font-bold">
                <AlertOctagon className="w-4 h-4 shrink-0" />
                <span>1. DISRUPTION DETECTED</span>
              </div>
              <p className="text-[11px] text-[#c6c6cd] leading-normal">
                SATCOM/AIS alerts trigger when chokepoints like Strait of Hormuz face blockades or military friction.
              </p>
            </div>

            <div className="bg-[#051424] p-3 rounded border border-[#273647] space-y-1.5">
              <div className="flex items-center gap-2 text-[#38bdf8] font-mono text-xs font-bold">
                <BarChart3 className="w-4 h-4 shrink-0" />
                <span>2. DYNAMIC IMPACT CALC</span>
              </div>
              <p className="text-[11px] text-[#c6c6cd] leading-normal">
                Depletion models calculate national reserve days remaining and trigger Cape rerouting or pipeline bypasses.
              </p>
            </div>

            <div className="bg-[#051424] p-3 rounded border border-[#273647] space-y-1.5">
              <div className="flex items-center gap-2 text-[#38bdf8] font-mono text-xs font-bold">
                <Rocket className="w-4 h-4 shrink-0" />
                <span>3. TACTICAL DEPLOYMENT</span>
              </div>
              <p className="text-[11px] text-[#c6c6cd] leading-normal">
                Rolling reserve diverts in-transit cargoes to high-deficit ports, backed by Shadow Fleet dark shuttles.
              </p>
            </div>
          </div>
        </section>

        {/* INITIALIZE SYSTEM DIRECT BUTTON */}
        <section className="py-6 bg-[#0d1c2d] border border-[#273647] rounded-lg text-center space-y-3 relative overflow-hidden">
          <div className="relative z-10 max-w-lg mx-auto space-y-2 px-4">
            <h2 className="font-extrabold text-xl text-[#d4e4fa] uppercase tracking-wider font-sans">
              LAUNCH COMMAND CENTER DASHBOARD
            </h2>
            <p className="font-mono text-[11px] text-[#c6c6cd]">
              Access full tactical controls for Route Intelligence, Rolling Reserve, Shadow Fleet &amp; Contingency Levers.
            </p>
            <button
              onClick={() => onNavigate('routes')}
              className="px-8 py-3 bg-[#d4e4fa] text-[#051424] font-mono text-xs font-extrabold uppercase tracking-wider rounded inline-flex items-center gap-2 hover:bg-white transition-all shadow-lg active:scale-95"
            >
              <Lock className="w-4 h-4" />
              <span>AUTHENTICATE &amp; ACCESS DASHBOARD</span>
            </button>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="w-full border-t border-[#273647] py-3 text-center font-mono text-[10px] text-[#c6c6cd] relative z-10 bg-[#051424]">
        STRAT-COM ENERGY // URJA SETU V7.4-STABLE // ENCRYPTED
      </footer>

      {/* View Protocol Modal */}
      {showProtocolModal && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#0d1c2d] border border-[#38bdf8]/60 w-full max-w-2xl rounded-lg p-5 space-y-5 relative max-h-[90vh] overflow-y-auto shadow-2xl">
            <div className="flex justify-between items-center border-b border-[#273647] pb-3">
              <div className="flex items-center gap-2">
                <UrjaSetuLogo size="sm" showText={false} />
                <h3 className="font-mono text-xs font-bold text-[#d4e4fa] uppercase">URJA SETU - System Operation Protocol</h3>
              </div>
              <button 
                onClick={() => setShowProtocolModal(false)}
                className="text-[#c6c6cd] hover:text-white font-mono text-xs px-2 py-1 rounded bg-[#1c2b3c]"
              >
                [ CLOSE ]
              </button>
            </div>

            <div className="space-y-3 text-xs text-[#d4e4fa] leading-relaxed">
              <p>
                <strong>The Strategic Challenge:</strong> Global energy import routes face vulnerabilities at major chokepoints like the Strait of Hormuz. When supply lines are disrupted, onshore strategic storage buys immediate reserve time, while long-range rerouting (e.g. Cape of Good Hope) requires up to 40 days.
              </p>
              
              <div className="bg-[#051424] p-3 rounded border border-[#273647] space-y-2 font-mono text-[11px]">
                <div className="text-[#38bdf8] font-bold">5 Core Tactical Contingency Modules:</div>
                <ul className="list-disc list-inside space-y-1 text-[#c6c6cd]">
                  <li><strong>Route Intelligence:</strong> Real-time vessel AIS monitoring, chokepoint threat triggers &amp; Cape bypass reroute calculations.</li>
                  <li><strong>Rolling Reserve:</strong> Dynamic cargo split allocation (e.g. 70/30) across high-priority regional ports.</li>
                  <li><strong>Shadow Fleet:</strong> Dark-mode covert shuttle deployment for off-grid energy insertion under severe embargoes.</li>
                  <li><strong>Contingency Stack:</strong> Multi-lever policy stack (Bypass pipelines, Spot purchases, Rationing) and molecular refinery compatibility testing.</li>
                  <li><strong>Multi-Commodity Support:</strong> Toggle telemetries seamlessly between Crude Oil, LNG, and LPG infrastructure.</li>
                </ul>
              </div>

              <p>
                <strong>How to Operate:</strong> Click <em>"ENTER COMMAND CENTER"</em> or any tactical module card to launch live operational controls.
              </p>
            </div>

            <div className="pt-2 border-t border-[#273647] flex justify-end">
              <button
                onClick={() => { setShowProtocolModal(false); onNavigate('routes'); }}
                className="px-5 py-2 bg-[#38bdf8] text-[#051424] font-mono text-xs font-bold uppercase rounded hover:bg-cyan-300 transition-colors"
              >
                Proceed to Command Center
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
