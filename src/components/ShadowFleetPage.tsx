import React, { useState } from 'react';
import { Vessel, FuelType } from '../types';
import { FUEL_TYPES_INFO } from '../data/mockData';
import { 
  Ship, 
  EyeOff, 
  Lock, 
  ShieldAlert, 
  Radio, 
  Plus, 
  AlertTriangle, 
  CheckCircle2, 
  Navigation, 
  Crosshair, 
  Key,
  HelpCircle,
  X
} from 'lucide-react';

interface ShadowFleetPageProps {
  vessels: Vessel[];
  onAddShadowVessel: (vessel: Vessel) => void;
  isCrisisActive: boolean;
  currentFuel: FuelType;
  onSelectFuel?: (fuel: FuelType) => void;
}

export const ShadowFleetPage: React.FC<ShadowFleetPageProps> = ({
  vessels,
  onAddShadowVessel,
  isCrisisActive,
  currentFuel,
  onSelectFuel
}) => {
  const activeFuelInfo = FUEL_TYPES_INFO[currentFuel];

  const [authCode, setAuthCode] = useState<string>('');
  const [isDarkProtocolActive, setIsDarkProtocolActive] = useState<boolean>(false);
  const [authError, setAuthError] = useState<string>('');
  const [showRegisterModal, setShowRegisterModal] = useState<boolean>(false);

  // Form state for creating a new stealth vessel
  const [newVesselName, setNewVesselName] = useState<string>(
    currentFuel === 'CRUDE' ? 'Shadow Carrier Omega' : (currentFuel === 'LNG' ? 'Cryo Stealth Alpha' : 'Pressure Gas Shadow 1')
  );
  const [newVesselType, setNewVesselType] = useState<Vessel['type']>(
    currentFuel === 'CRUDE' ? 'VLCC' : (currentFuel === 'LNG' ? 'Q-Max' : 'VLGC')
  );
  const [newVesselOrigin, setNewVesselOrigin] = useState<string>('Offshore Point Alpha');
  const [newVesselDest, setNewVesselDest] = useState<string>('Sikka Terminal (India)');
  const [newVesselVolume, setNewVesselVolume] = useState<number>(
    currentFuel === 'CRUDE' ? 1800000 : (currentFuel === 'LNG' ? 260000 : 80000)
  );
  const [newVesselGrade, setNewVesselGrade] = useState<string>(
    currentFuel === 'CRUDE' ? 'Urals Blend' : (currentFuel === 'LNG' ? 'Lean Gas' : 'Mix Propane/Butane')
  );

  const shadowVessels = vessels.filter(v => v.fuelType === currentFuel && (v.stealthMode || v.aisStatus === 'DARK' || v.aisStatus === 'INTERMITTENT'));

  const handleActivateProtocol = (e: React.FormEvent) => {
    e.preventDefault();
    if (authCode.trim().toUpperCase() === 'DARK-LEVEL-5' || authCode.trim() === '1234' || authCode.length >= 4) {
      setIsDarkProtocolActive(true);
      setAuthError('');
    } else {
      setAuthError('INVALID CLEARANCE CODE. ENTER "DARK-LEVEL-5" FOR PROTOCOL ACTIVATION.');
    }
  };

  const handleRegisterVessel = (e: React.FormEvent) => {
    e.preventDefault();
    const newVessel: Vessel = {
      id: `V-${Math.floor(100 + Math.random() * 900)}-STEALTH`,
      fuelType: currentFuel,
      name: newVesselName,
      type: newVesselType,
      origin: newVesselOrigin,
      destination: newVesselDest,
      cargoVolume: Number(newVesselVolume),
      cargoVolumeUnit: activeFuelInfo.unit,
      crudeGrade: newVesselGrade,
      status: 'DARK',
      aisStatus: 'DARK',
      lastPing: 'SAFE CORNER ZULU',
      lat: 22.4,
      lng: 62.1,
      speedKnots: 14.8,
      etaDays: 4,
      primaryRoute: 'Covert Chokepoint Penetration (Off-Radar)',
      stealthMode: true,
      confidenceScore: 60,
      confidenceLabel: 'LAST-RESORT',
      warnings: ['Dark Fleet Operational Profile', 'Off-Grid Transponder']
    };

    onAddShadowVessel(newVessel);
    setShowRegisterModal(false);
  };

  return (
    <div className="max-w-7xl mx-auto space-y-4 md:space-y-5">
      {/* Header Bar */}
        <div className="flex flex-col md:flex-row justify-between items-start md:items-end gap-4 border-b border-[#45464d] pb-4">
          <div>
            <div className="flex items-center gap-3">
              <EyeOff className="w-6 h-6 text-[#ffb4ab]" />
              <h1 className="font-extrabold text-2xl md:text-3xl text-[#ffb4ab] tracking-tight uppercase">
                Shadow Fleet &amp; Stealth Vessel Console
              </h1>
            </div>
            <p className="font-mono text-xs text-[#c6c6cd] mt-1 uppercase tracking-wider">
              Covert logistical network activation, unattributed cargo insertion, and safe corner reporting
            </p>
          </div>

          <div className="flex items-center gap-2 font-mono text-xs">
            <span className={`px-3 py-1 rounded border font-bold flex items-center gap-1.5 ${
              isDarkProtocolActive 
                ? 'bg-[#93000a] text-[#ffdad6] border-[#ffb4ab] animate-pulse' 
                : 'bg-[#1c2b3c] text-[#ffb4ab] border-[#45464d]'
            }`}>
              <Lock className="w-3.5 h-3.5" />
              <span>{isDarkProtocolActive ? 'DARK PROTOCOL ENGAGED' : 'CLEARANCE REQ: LEVEL-5'}</span>
            </span>
          </div>
        </div>

        {/* Level 5 Authentication Box if dark protocol not engaged */}
        {!isDarkProtocolActive && (
          <div className="bg-[#0d1c2d] border border-[#ffb4ab]/50 p-6 rounded relative space-y-4">
            <div className="flex items-center gap-3 text-[#ffb4ab] font-mono text-sm font-bold uppercase">
              <ShieldAlert className="w-5 h-5" />
              <span>Shadow Fleet Crisis Activation Protocol</span>
            </div>
            
            <p className="text-xs font-mono text-[#c6c6cd] leading-relaxed">
              <strong>LAST-RESORT WARNING:</strong> Shadow Fleet operations utilize dark-mode vessels operating with disabled or intermittent AIS transponders. Authorized exclusively during severe supply disruptions when onshore reserves drop below critical thresholds.
            </p>

            <form onSubmit={handleActivateProtocol} className="flex flex-col sm:flex-row gap-3 max-w-xl">
              <div className="relative flex-1">
                <Key className="w-4 h-4 text-[#c6c6cd] absolute left-3 top-3" />
                <input 
                  type="password"
                  placeholder='Enter Auth Code (or "DARK-LEVEL-5")'
                  value={authCode}
                  onChange={(e) => setAuthCode(e.target.value)}
                  className="w-full bg-[#051424] border border-[#45464d] rounded pl-9 pr-3 py-2 text-xs font-mono text-[#d4e4fa] focus:border-[#ffb4ab] outline-none"
                />
              </div>
              <button
                type="submit"
                className="px-6 py-2 bg-[#ffb4ab] text-[#690005] hover:bg-[#ffdad6] font-mono text-xs font-bold uppercase rounded flex items-center justify-center gap-2 transition-all active:scale-95"
              >
                <Lock className="w-4 h-4" />
                <span>Initiate Dark Protocol</span>
              </button>
            </form>

            {authError && (
              <div className="text-[11px] font-mono text-[#ffb4ab] font-bold">{authError}</div>
            )}
          </div>
        )}

        {/* Main Grid: Covert Map (Left 7 cols) & Stealth Monitor (Right 5 cols) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Covert Radar Map (Left 7 cols) */}
          <div className="lg:col-span-7 flex flex-col space-y-4">
            <div className="relative w-full h-[460px] bg-[#020b14] border border-[#45464d] rounded overflow-hidden shadow-2xl">
              {/* Dark Radar Sweep Animation Effect */}
              <div 
                className="absolute inset-0 pointer-events-none opacity-30"
                style={{
                  backgroundImage: `radial-gradient(circle at 50% 50%, rgba(255, 180, 171, 0.15) 0%, transparent 70%)`
                }}
              />

              {/* Map SVG Canvas depicting Covert Chokepoint Penetration */}
              <svg className="w-full h-full relative z-10" viewBox="0 0 800 500" preserveAspectRatio="xMidYMid meet">
                {/* Landmass Outlines in dark red/gray */}
                <path d="M 280 140 L 380 160 L 420 240 L 380 300 L 300 280 L 260 210 Z" fill="#091421" stroke="#273647" strokeWidth="1.5" />
                <path d="M 520 180 L 620 190 L 580 340 L 520 260 Z" fill="#091421" stroke="#273647" strokeWidth="1.5" />

                {/* Safe Corner Reporting Points */}
                {/* Safe Corner Zulu */}
                <g transform="translate(480, 290)">
                  <polygon points="0,-8 7,5 -7,5" fill="#ffb4ab" />
                  <text x="12" y="4" fill="#ffb4ab" fontSize="10" fontFamily="monospace" fontWeight="bold">SAFE CORNER ZULU</text>
                </g>

                {/* Safe Corner Bravo */}
                <g transform="translate(340, 220)">
                  <polygon points="0,-8 7,5 -7,5" fill="#ffb4ab" />
                  <text x="12" y="4" fill="#ffb4ab" fontSize="10" fontFamily="monospace" fontWeight="bold">SAFE CORNER BRAVO</text>
                </g>

                {/* Covert Off-Radar Paths */}
                <path 
                  d="M 340 220 L 420 250 L 480 290 L 580 240" 
                  fill="none" 
                  stroke="#ffb4ab" 
                  strokeWidth="2" 
                  strokeDasharray="4 6" 
                  className="animate-pulse"
                />

                {/* Chokepoint Penetration Zone */}
                <circle cx="420" cy="250" r="35" fill="none" stroke="#93000a" strokeWidth="2" strokeDasharray="3 3" />
                <text x="375" y="255" fill="#ffb4ab" fontSize="10" fontFamily="monospace" fontWeight="bold">PENETRATION ZONE</text>

                {/* Vessels Markers */}
                <g transform="translate(420, 250)">
                  <circle cx="0" cy="0" r="6" fill="#ffb4ab" />
                  <text x="10" y="3" fill="#ffb4ab" fontSize="10" fontFamily="monospace">V-774-ALPHA (DARK)</text>
                </g>

                <g transform="translate(480, 290)">
                  <circle cx="0" cy="0" r="6" fill="#ffb4ab" />
                  <text x="10" y="-8" fill="#ffb4ab" fontSize="10" fontFamily="monospace">V-892-ECHO (REPORTED)</text>
                </g>
              </svg>

              <div className="absolute top-4 left-4 bg-[#0d1c2d]/90 border border-[#ffb4ab]/40 px-3 py-1.5 rounded font-mono text-xs text-[#ffb4ab] flex items-center gap-2">
                <Radio className="w-4 h-4 text-[#ffb4ab] animate-pulse" />
                <span>OFF-GRID STEALTH TELEMETRY</span>
              </div>
            </div>

            {/* Choke Area Penetration Progress Bars */}
            <div className="bg-[#0d1c2d] border border-[#45464d] p-4 rounded space-y-3 font-mono text-xs">
              <div className="font-bold text-[#d4e4fa] uppercase border-b border-[#45464d] pb-2">
                Choke Area Penetration Progress
              </div>

              <div className="space-y-2">
                <div>
                  <div className="flex justify-between text-[11px] mb-1">
                    <span className="text-[#c6c6cd]">Strait Alpha Penetration (V-774-ALPHA)</span>
                    <span className="text-[#ffb4ab] font-bold">65% COMPLETED</span>
                  </div>
                  <div className="w-full h-2 bg-[#051424] rounded-full overflow-hidden">
                    <div className="w-[65%] h-full bg-[#ffb4ab]" />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-[11px] mb-1">
                    <span className="text-[#c6c6cd]">Canal Corridor B Penetration (V-892-ECHO)</span>
                    <span className="text-[#bec6e0] font-bold">30% COMPLETED</span>
                  </div>
                  <div className="w-full h-2 bg-[#051424] rounded-full overflow-hidden">
                    <div className="w-[30%] h-full bg-[#bec6e0]" />
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Stealth Vessel Registry Monitor (Right 5 cols) */}
          <div className="lg:col-span-5 bg-[#0d1c2d] border border-[#45464d] rounded p-5 space-y-4 flex flex-col justify-between">
            <div className="space-y-4">
              <div className="flex justify-between items-center border-b border-[#45464d] pb-3 font-mono text-xs">
                <div className="flex items-center gap-2 text-[#ffb4ab]">
                  <Ship className="w-4 h-4" />
                  <span className="font-bold uppercase">Stealth Vessel Registry</span>
                </div>
                <button
                  onClick={() => setShowRegisterModal(true)}
                  className="px-2.5 py-1 bg-[#1c2b3c] hover:bg-[#273647] border border-[#ffb4ab]/40 text-[#ffb4ab] text-[10px] uppercase font-bold rounded flex items-center gap-1"
                >
                  <Plus className="w-3 h-3" />
                  <span>Deploy Stealth Vessel</span>
                </button>
              </div>

              <div className="space-y-3 font-mono text-xs">
                {shadowVessels.map((v) => (
                  <div 
                    key={v.id}
                    className="p-3 bg-[#051424] border border-[#45464d] rounded space-y-2 relative"
                  >
                    <div className="flex justify-between items-start">
                      <div>
                        <div className="font-bold text-[#d4e4fa]">{v.name}</div>
                        <div className="text-[10px] text-[#c6c6cd]">{v.id} | {v.origin} → {v.destination}</div>
                      </div>
                      <span className="px-2 py-0.5 text-[9px] rounded font-bold bg-[#93000a] text-[#ffdad6] border border-[#ffb4ab]/40">
                        {v.aisStatus}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-2 text-[10px] bg-[#0d1c2d] p-2 rounded text-[#c6c6cd]">
                      <div>Volume: <strong className="text-[#d4e4fa]">{(v.cargoVolumeBbls / 1000000).toFixed(1)}M Bbls</strong></div>
                      <div>Last Ping: <strong className="text-[#ffb4ab]">{v.lastPing}</strong></div>
                    </div>

                    {/* Confidence Label & Warning Badge */}
                    <div className="flex justify-between items-center text-[10px]">
                      <span className="text-[#ffb4ab] font-bold">CONFIDENCE: {v.confidenceLabel}</span>
                      <span className="text-[#c6c6cd]">{v.confidenceScore}% RELIABILITY</span>
                    </div>

                    {v.warnings && v.warnings.length > 0 && (
                      <div className="text-[9px] text-[#ffb4ab] border-t border-[#45464d]/60 pt-1.5 flex items-center gap-1">
                        <AlertTriangle className="w-3 h-3 shrink-0" />
                        <span>{v.warnings.join(' | ')}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="pt-4 border-t border-[#45464d] text-[10px] font-mono text-[#c6c6cd] text-center">
              * Stealth vessels operate with intermittent radar pings to prevent hostile interception in choked maritime zones.
            </div>
          </div>
        </div>

      {/* Deploy / Register Stealth Vessel Modal */}
      {showRegisterModal && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#0d1c2d] border border-[#ffb4ab] w-full max-w-lg rounded p-6 space-y-5 relative">
            <div className="flex justify-between items-center border-b border-[#45464d] pb-3">
              <div className="flex items-center gap-2 text-[#ffb4ab] font-mono text-sm font-bold uppercase">
                <Ship className="w-5 h-5" />
                <span>Register Stealth Tanker Deployment</span>
              </div>
              <button 
                onClick={() => setShowRegisterModal(false)}
                className="text-[#c6c6cd] hover:text-[#d4e4fa] p-1"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleRegisterVessel} className="space-y-4 font-mono text-xs">
              <div>
                <label className="block text-[#c6c6cd] mb-1">Vessel Designation / Codename</label>
                <input 
                  type="text"
                  value={newVesselName}
                  onChange={(e) => setNewVesselName(e.target.value)}
                  className="w-full bg-[#051424] border border-[#45464d] rounded p-2 text-[#d4e4fa] focus:border-[#ffb4ab] outline-none"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[#c6c6cd] mb-1">Vessel Class</label>
                  <select 
                    value={newVesselType}
                    onChange={(e) => setNewVesselType(e.target.value as Vessel['type'])}
                    className="w-full bg-[#051424] border border-[#45464d] rounded p-2 text-[#d4e4fa] focus:border-[#ffb4ab] outline-none"
                  >
                    <option value="VLCC">VLCC (2.0M Bbls)</option>
                    <option value="Suezmax">Suezmax (1.0M Bbls)</option>
                    <option value="Aframax">Aframax (0.7M Bbls)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[#c6c6cd] mb-1">Crude Grade</label>
                  <input 
                    type="text"
                    value={newVesselGrade}
                    onChange={(e) => setNewVesselGrade(e.target.value)}
                    className="w-full bg-[#051424] border border-[#45464d] rounded p-2 text-[#d4e4fa] focus:border-[#ffb4ab] outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[#c6c6cd] mb-1">Origin Point</label>
                  <input 
                    type="text"
                    value={newVesselOrigin}
                    onChange={(e) => setNewVesselOrigin(e.target.value)}
                    className="w-full bg-[#051424] border border-[#45464d] rounded p-2 text-[#d4e4fa] focus:border-[#ffb4ab] outline-none"
                  />
                </div>

                <div>
                  <label className="block text-[#c6c6cd] mb-1">Destination Terminal</label>
                  <input 
                    type="text"
                    value={newVesselDest}
                    onChange={(e) => setNewVesselDest(e.target.value)}
                    className="w-full bg-[#051424] border border-[#45464d] rounded p-2 text-[#d4e4fa] focus:border-[#ffb4ab] outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-[#c6c6cd] mb-1">Cargo Volume (Barrels)</label>
                <input 
                  type="number"
                  value={newVesselVolume}
                  onChange={(e) => setNewVesselVolume(Number(e.target.value))}
                  className="w-full bg-[#051424] border border-[#45464d] rounded p-2 text-[#d4e4fa] focus:border-[#ffb4ab] outline-none"
                />
              </div>

              <div className="p-3 bg-[#93000a]/20 border border-[#ffb4ab]/40 rounded text-[11px] text-[#ffb4ab]">
                ⚠️ Tanker will be registered under dark-mode stealth protocol with intermittent AIS pings.
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowRegisterModal(false)}
                  className="px-4 py-2 bg-[#1c2b3c] text-[#c6c6cd] rounded hover:bg-[#273647]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-6 py-2 bg-[#ffb4ab] text-[#690005] font-bold rounded hover:bg-[#ffdad6]"
                >
                  Deploy Tanker
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
