import React, { useState, useEffect } from 'react';
import { Vessel, Chokepoint, RerouteOption, FuelType } from '../types';
import { FUEL_TYPES_INFO } from '../data/mockData';
import { useAnimatedRoutes } from '../hooks/useAnimatedRoutes';
import { MaritimeMap } from './map/MaritimeMap';
import { fetchAlternateRoutes, toggleChokepointSeverity } from '../api/services/crisisService';
import { fetchPolicyDetail } from '../api/services/rollingReserveService';
import { 
  MapPin, 
  AlertTriangle, 
  FlaskConical, 
  CheckCircle, 
  Navigation, 
  Clock, 
  Radio, 
  Check, 
  Activity,
  Sliders,
  Ship
} from 'lucide-react';

interface RouteIntelligencePageProps {
  vessels: Vessel[];
  chokepoints: Chokepoint[];
  rerouteOptions: RerouteOption[];
  isCrisisActive: boolean;
  onTriggerCrisis: () => void;
  onFinalizeReroute: (option: RerouteOption) => void;
  currentFuel: FuelType;
  onSelectFuel?: (fuel: FuelType) => void;
}

export const RouteIntelligencePage: React.FC<RouteIntelligencePageProps> = ({
  vessels,
  chokepoints: initialChokepointsProps,
  rerouteOptions: initialRerouteOptions,
  isCrisisActive,
  onTriggerCrisis,
  onFinalizeReroute,
  currentFuel,
  onSelectFuel,
}) => {
  const COMMODITY_ALTERNATES: Record<FuelType, RerouteOption[]> = {
    CRUDE: [
      {
        id: 'RT-YANBU-MUMBAI',
        fuelType: 'CRUDE',
        name: 'Saudi Petroline Red Sea Bypass via Yanbu',
        viaPorts: ['Yanbu', 'Bab el-Mandeb', 'Sikka'],
        deltaCostDollars: 2700000,
        deltaDays: 4.5,
        independenceScore: 92,
        vulnerabilities: ['Red Sea transit queue'],
        recommended: true
      },
      {
        id: 'RT-FUJAIRAH-MUMBAI',
        fuelType: 'CRUDE',
        name: 'ADCOP Fujairah Overland Pipeline Bypass',
        viaPorts: ['Fujairah', 'Gulf of Oman', 'Sikka'],
        deltaCostDollars: 1500000,
        deltaDays: 1.5,
        independenceScore: 95,
        vulnerabilities: ['Offshore loading delay'],
        recommended: false
      },
      {
        id: 'RT-CAPE-MUMBAI',
        fuelType: 'CRUDE',
        name: 'Cape of Good Hope Deepsea Reroute',
        viaPorts: ['Cape of Good Hope', 'Indian Ocean'],
        deltaCostDollars: 6400000,
        deltaDays: 22,
        independenceScore: 100,
        vulnerabilities: ['Heavy lead-time delay'],
        recommended: false
      }
    ],
    LNG: [
      {
        id: 'RT-QATAR-DAHEJ-BYPASS',
        fuelType: 'LNG',
        name: 'Ras Laffan Oman Sea Cryo Bypass to Dahej',
        viaPorts: ['Ras Laffan', 'Salalah', 'Dahej Regas'],
        deltaCostDollars: 2400000,
        deltaDays: 3.8,
        independenceScore: 90,
        vulnerabilities: ['Cryogenic boil-off management'],
        recommended: true
      },
      {
        id: 'RT-FUJAIRAH-LNG-RESERVE',
        fuelType: 'LNG',
        name: 'ADCOP Fujairah Cryogenic Regas Terminal Route',
        viaPorts: ['Fujairah Regas Hub', 'Hazira Terminal'],
        deltaCostDollars: 1800000,
        deltaDays: 2.0,
        independenceScore: 94,
        vulnerabilities: ['FSRU berth availability'],
        recommended: false
      },
      {
        id: 'RT-AUSTRALIA-LNG-SPOT',
        fuelType: 'LNG',
        name: 'Asia-Pacific Spot Diversion via Malacca Strait',
        viaPorts: ['Gladstone', 'Malacca Strait', 'Dhamra Regas'],
        deltaCostDollars: 4200000,
        deltaDays: 8.5,
        independenceScore: 100,
        vulnerabilities: ['Longer trans-oceanic voyage'],
        recommended: false
      }
    ],
    LPG: [
      {
        id: 'RT-JUAYMAH-VIZAG-BYPASS',
        fuelType: 'LPG',
        name: 'Saudi Aramco Petroline LPG Bypass to Vizag',
        viaPorts: ['Yanbu LPG Hub', 'Red Sea', 'Visakhapatnam Cavern'],
        deltaCostDollars: 1700000,
        deltaDays: 3.2,
        independenceScore: 88,
        vulnerabilities: ['Pressurized LPG vessel queue'],
        recommended: true
      },
      {
        id: 'RT-FUJAIRAH-LPG-CAVERN',
        fuelType: 'LPG',
        name: 'Fujairah Cavern Transfer to Mangalore LPG Terminal',
        viaPorts: ['Fujairah LPG Hub', 'Mangalore Terminal'],
        deltaCostDollars: 1100000,
        deltaDays: 1.2,
        independenceScore: 93,
        vulnerabilities: ['Cavern pump withdrawal limit'],
        recommended: false
      },
      {
        id: 'RT-US-GULF-LPG-SPOT',
        fuelType: 'LPG',
        name: 'US Gulf Coast Spot LPG Reroute via Cape',
        viaPorts: ['Houston', 'Cape of Good Hope', 'Sikka Terminal'],
        deltaCostDollars: 3900000,
        deltaDays: 16.0,
        independenceScore: 100,
        vulnerabilities: ['Trans-Atlantic voyage delay'],
        recommended: false
      }
    ]
  };

  const activeFuelInfo = FUEL_TYPES_INFO[currentFuel];
  const fuelVessels = vessels.filter(v => v.fuelType === currentFuel);

  const {
    scenario,
    toggleScenario,
    ports: animatedPorts,
    chokepoints: animatedChokepoints,
    routes: animatedRoutes,
    ships: animatedShips,
    selectedRoute,
    selectedPort,
    selectedChokepoint,
    setSelectedRouteId,
    setSelectedPortId,
    setSelectedChokepointId,
    applyAlternateRouteToShips,
    clearSelections
  } = useAnimatedRoutes(isCrisisActive, currentFuel);

  const [liveAlternates, setLiveAlternates] = useState<RerouteOption[]>(
    COMMODITY_ALTERNATES[currentFuel] || COMMODITY_ALTERNATES.CRUDE
  );
  const [loadingAlternates, setLoadingAlternates] = useState<boolean>(false);
  const [selectedRerouteId, setSelectedRerouteId] = useState<string>(
    COMMODITY_ALTERNATES[currentFuel]?.[0]?.id || 'RT-YANBU-MUMBAI'
  );
  const [isSimulating, setIsSimulating] = useState<boolean>(false);
  const [rerouteFinalized, setRerouteFinalized] = useState<boolean>(false);
  const [selectedVessel, setSelectedVessel] = useState<Vessel | null>(fuelVessels[0] || vessels[0] || null);

  // Sync selected vessel when currentFuel changes
  useEffect(() => {
    setSelectedVessel(fuelVessels[0] || vessels[0] || null);
  }, [currentFuel, vessels]);

  // Load P1 + P2 live alternate routes whenever crisis mode is active or fuel changes
  useEffect(() => {
    loadCombinedAlternateRoutes();
  }, [isCrisisActive, currentFuel]);

  const loadCombinedAlternateRoutes = async () => {
    try {
      setLoadingAlternates(true);
      const defaults = COMMODITY_ALTERNATES[currentFuel] || COMMODITY_ALTERNATES.CRUDE;

      try {
        const p1Alternates = await fetchAlternateRoutes(1);
        const p2Policy = await fetchPolicyDetail(1, currentFuel);

        if (p1Alternates && p1Alternates.length > 0) {
          const mapped: RerouteOption[] = p1Alternates.map((alt: any, idx: number) => ({
            id: String(alt.id || `P1-ALT-${idx}`),
            fuelType: currentFuel,
            name: alt.name || `${alt.origin_port_name || 'Bypass'} to ${alt.destination_port_name || 'Terminal'} Bypass`,
            viaPorts: alt.via_ports || [alt.origin_port_name || 'Bypass', 'Chokepoint', 'Terminal'],
            deltaCostDollars: Math.round((alt.incremental_cost_dollars_per_bbl || 2.7) * 1000000),
            deltaDays: Math.round(alt.transit_days ? alt.transit_days - 3.3 : 4.5),
            independenceScore: alt.structural_independence_score_pct || p2Policy.independenceScore || 85,
            vulnerabilities: alt.warnings || ['Chokepoint bypass transit'],
            recommended: idx === 0
          }));

          setLiveAlternates(mapped);
          if (mapped[0]) {
            handleSelectRerouteOption(mapped[0]);
          }
          return;
        }
      } catch (_) {}

      // Default options tailored for currentFuel
      setLiveAlternates(defaults);
      setSelectedRerouteId(defaults[0].id);
      if (isCrisisActive && defaults[0]) {
        handleSelectRerouteOption(defaults[0]);
      }
    } catch (err) {
      console.warn('Using fallback route options:', err);
    } finally {
      setLoadingAlternates(false);
    }
  };

  const selectedReroute = liveAlternates.find(o => o.id === selectedRerouteId) || liveAlternates[0];

  const handleSimulate = async () => {
    setIsSimulating(true);
    toggleScenario();
    if (!isCrisisActive) {
      onTriggerCrisis();
      try {
        await toggleChokepointSeverity(1, 5, 'closed');
      } catch (_) {}
    }
    await loadCombinedAlternateRoutes();
    setTimeout(() => {
      setIsSimulating(false);
    }, 800);
  };

  const handleSelectRerouteOption = (opt: RerouteOption) => {
    setSelectedRerouteId(opt.id);
    setRerouteFinalized(false);

    // Geographic coordinates for the alternate polyline path
    let waypoints: [number, number][] = [[38.0, 24.0], [43.5, 12.5], [58.0, 16.0], [68.0, 18.0], [69.8, 22.4]];
    if (opt.name.toLowerCase().includes('fujairah') || opt.id.includes('FUJAIRAH')) {
      waypoints = [[56.3, 25.1], [58.5, 24.5], [64.0, 22.0], [69.8, 22.4]];
    } else if (opt.name.toLowerCase().includes('cape') || opt.id.includes('CAPE')) {
      waypoints = [[55.0, 25.0], [60.0, 0.0], [20.0, -34.8], [43.5, 12.5], [69.8, 22.4]];
    }

    applyAlternateRouteToShips(opt.id, waypoints, opt.name);
  };

  const handleFinalize = () => {
    setRerouteFinalized(true);
    if (selectedReroute) {
      onFinalizeReroute(selectedReroute);
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-4 md:space-y-5">
      {/* Title Header Bar */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-end gap-4 border-b border-[#203a5e] pb-4">
        <div>
          <div className="flex items-center gap-3">
            <MapPin className="w-7 h-7 text-cyan-400" />
            <h1 className="font-extrabold text-2xl md:text-3xl text-slate-100 tracking-tight uppercase">
              {activeFuelInfo.shortLabel} Live Routing Telemetry &amp; P1/P2 Crisis Optimization
            </h1>
          </div>
          <p className="font-mono text-xs text-slate-400 mt-1 uppercase tracking-wider">
            Combined P1 Maritime Route Solver + P2 Active Policy Engine + P3 Live News Signals
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 font-mono text-xs">
          {onSelectFuel && (
            <div className="bg-[#0a192f] p-1 rounded-lg border border-[#1b3b65] flex items-center gap-1">
              {(['CRUDE', 'LNG', 'LPG'] as FuelType[]).map((fuel) => {
                const active = currentFuel === fuel;
                return (
                  <button
                    key={fuel}
                    onClick={() => onSelectFuel(fuel)}
                    className={`px-3 py-1.5 rounded text-xs font-extrabold transition-all flex items-center gap-1.5 ${
                      active
                        ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white shadow-md shadow-cyan-900/40 border border-cyan-400/30'
                        : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
                    }`}
                  >
                    <span>{fuel}</span>
                  </button>
                );
              })}
            </div>
          )}

          <div className="bg-[#091e36] border border-[#203a5e] px-3 py-1.5 rounded flex items-center gap-2">
            <Clock className="w-3.5 h-3.5 text-cyan-400" />
            <span>SYSTEM: <strong className="text-cyan-300">{activeFuelInfo.shortLabel} ACTIVE</strong></span>
          </div>
          <div className="bg-[#091e36] border border-[#203a5e] px-3 py-1.5 rounded flex items-center gap-2">
            <Radio className="w-3.5 h-3.5 text-cyan-400 animate-pulse" />
            <span>SAT-UPLINK: <strong className="text-emerald-400">ONLINE</strong></span>
          </div>
        </div>
      </div>

      {/* Main Grid: Recommended Alternate Routes Panel (Left 4 cols) & Interactive Map (Right 8 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* LEFT COLUMN: P1 + P2 Recommended Alternative Routes Panel */}
        <div className="lg:col-span-4 flex flex-col space-y-4">
          
          {/* 1. Crisis Scenario Trigger Control */}
          <div className="bg-[#091e36] border border-[#203a5e] p-4 rounded-xl relative overflow-hidden space-y-4 shadow-lg">
            <div className={`absolute top-0 left-0 w-1.5 h-full ${isCrisisActive ? 'bg-rose-500 animate-pulse' : 'bg-cyan-400'}`} />
            
            <div className="flex justify-between items-center border-b border-[#1b3454] pb-2">
              <div className="flex items-center gap-2 text-rose-400 font-mono text-xs font-bold uppercase">
                <AlertTriangle className="w-4 h-4" />
                <span>Crisis Disruption Control</span>
              </div>
              <span className={`text-[10px] font-mono px-2 py-0.5 rounded font-extrabold border ${
                isCrisisActive ? 'bg-rose-500/20 text-rose-300 border-rose-500/40 animate-pulse' : 'bg-slate-800 text-slate-400 border-slate-700'
              }`}>
                {isCrisisActive ? 'CRISIS ACTIVE' : 'STANDBY'}
              </span>
            </div>

            <div className="space-y-3 font-mono text-xs">
              <div>
                <label className="block text-slate-400 mb-1 font-semibold">Target Chokepoint Node</label>
                <div className="p-2 bg-[#051424] border border-[#203a5e] rounded text-cyan-300 font-bold">
                  Strait of Hormuz (Persian Gulf)
                </div>
              </div>

              <button
                onClick={handleSimulate}
                disabled={isSimulating}
                className={`w-full py-3 border font-bold uppercase tracking-wider rounded-lg flex items-center justify-center gap-2 transition-all active:scale-95 shadow-md ${
                  isCrisisActive 
                    ? 'bg-rose-600 hover:bg-rose-500 text-white border-rose-500' 
                    : 'bg-cyan-600 hover:bg-cyan-500 text-white border-cyan-500'
                }`}
              >
                <FlaskConical className="w-4 h-4" />
                <span>{isSimulating ? 'Recalculating P1+P2 Routes...' : isCrisisActive ? 'Deactivate Crisis' : 'Trigger Crisis Mode'}</span>
              </button>
            </div>
          </div>

          {/* 2. P1 + P2 Alternate Routes Recommendation Cards (Left List) */}
          <div className="bg-[#091e36] border border-[#203a5e] p-4 rounded-xl space-y-4 flex-1 flex flex-col justify-between shadow-lg">
            <div className="space-y-3">
              <div className="flex justify-between items-center border-b border-[#1b3454] pb-2">
                <div className="flex items-center gap-2 text-cyan-300 font-mono text-xs font-bold uppercase">
                  <Navigation className="w-4 h-4 text-cyan-400" />
                  <span>P1/P2 Best Alternate Routes</span>
                </div>
                <span className="text-[10px] font-mono bg-emerald-500/20 text-emerald-300 px-2 py-0.5 rounded border border-emerald-500/40 font-bold">
                  P2 OPTIMIZED
                </span>
              </div>

              {loadingAlternates ? (
                <div className="p-6 text-center text-slate-400 text-xs font-mono">
                  Querying P1 Route Solver &amp; P2 Policy Engine...
                </div>
              ) : (
                <div className="space-y-2.5">
                  {liveAlternates.map((opt) => (
                    <div
                      key={opt.id}
                      onClick={() => handleSelectRerouteOption(opt)}
                      className={`p-3 rounded-lg border cursor-pointer font-mono text-xs transition-all ${
                        selectedRerouteId === opt.id 
                          ? 'bg-[#0e2746] border-cyan-400 shadow-md text-white' 
                          : 'bg-[#051424] border-[#203a5e] text-slate-300 hover:bg-[#0e2746]/50'
                      }`}
                    >
                      <div className="flex justify-between items-center font-bold">
                        <span className="text-cyan-300">{opt.name}</span>
                        {opt.recommended && (
                          <span className="text-[9px] bg-emerald-500 text-slate-950 font-extrabold px-1.5 py-0.5 rounded">
                            BEST P2 ROUTE
                          </span>
                        )}
                      </div>

                      <div className="text-[11px] text-slate-400 mt-1">Via: {opt.viaPorts.join(', ')}</div>

                      <div className="mt-2 pt-2 border-t border-[#1b3454] flex justify-between items-center text-[11px]">
                        <span className="text-amber-300 font-bold">+${(opt.deltaCostDollars / 1000000).toFixed(1)}M / VLCC</span>
                        <span className="text-emerald-400 font-bold">{opt.independenceScore}% Independent</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Selected Route Deep Details */}
              {selectedReroute && (
                <div className="bg-[#051424] p-3.5 rounded-lg border border-[#203a5e] space-y-2 font-mono text-xs">
                  <div className="flex justify-between border-b border-[#1b3454] pb-1.5">
                    <span className="text-slate-400">Selected Route:</span>
                    <span className="text-cyan-300 font-bold">{selectedReroute.name}</span>
                  </div>

                  <div className="flex justify-between border-b border-[#1b3454] pb-1.5">
                    <span className="text-slate-400">Additional Delta Cost:</span>
                    <span className="text-rose-400 font-bold">+${(selectedReroute.deltaCostDollars / 1000000).toFixed(1)}M / VLCC</span>
                  </div>

                  <div className="flex justify-between border-b border-[#1b3454] pb-1.5">
                    <span className="text-slate-400">Additional Delta Time:</span>
                    <span className="text-amber-300 font-bold">+{selectedReroute.deltaDays} Days</span>
                  </div>

                  <div className="flex justify-between">
                    <span className="text-slate-400">P2 Independence Score:</span>
                    <span className="text-emerald-400 font-bold">{selectedReroute.independenceScore}% Independent</span>
                  </div>
                </div>
              )}
            </div>

            {/* Finalize Route Button */}
            <button
              onClick={handleFinalize}
              className={`w-full py-3 font-mono text-xs font-bold uppercase tracking-wider rounded-lg flex items-center justify-center gap-2 transition-all shadow-lg active:scale-95 ${
                rerouteFinalized 
                  ? 'bg-slate-800 border border-slate-700 text-emerald-400' 
                  : 'bg-cyan-600 hover:bg-cyan-500 text-white'
              }`}
            >
              {rerouteFinalized ? (
                <>
                  <Check className="w-4 h-4 text-emerald-400" />
                  <span>Reroute Active on Map &amp; Telemetry</span>
                </>
              ) : (
                <>
                  <CheckCircle className="w-4 h-4" />
                  <span>Apply Selected Route to Vessels &amp; Map</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* RIGHT COLUMN: Interactive Maritime Map & Active Telemetry */}
        <div className="lg:col-span-8 flex flex-col space-y-4">
          <MaritimeMap
            scenario={scenario}
            onToggleScenario={(sc) => {
              toggleScenario(sc);
              if (sc === 'HORMUZ_CLOSURE' && !isCrisisActive) {
                onTriggerCrisis();
              } else if (sc === 'NORMAL' && isCrisisActive) {
                onTriggerCrisis();
              }
            }}
            ports={animatedPorts}
            routes={animatedRoutes}
            ships={animatedShips}
            chokepoints={animatedChokepoints}
            selectedRoute={selectedRoute}
            selectedPort={selectedPort}
            selectedChokepoint={selectedChokepoint}
            onSelectRoute={setSelectedRouteId}
            onSelectPort={setSelectedPortId}
            onSelectChokepoint={setSelectedChokepointId}
            onClearSelections={clearSelections}
          />

          {/* Quick Status Strip below Map */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 font-mono text-xs">
            <div className="bg-[#091e36] p-3 rounded-xl border border-[#203a5e]">
              <span className="text-[10px] text-slate-400 block font-semibold">ACTIVE CORRIDORS</span>
              <strong className="text-cyan-300 text-sm">{animatedRoutes.length} Corridors</strong>
            </div>
            <div className="bg-[#091e36] p-3 rounded-xl border border-[#203a5e]">
              <span className="text-[10px] text-slate-400 block font-semibold">TELEMETRY TANKERS</span>
              <strong className="text-emerald-400 text-sm">{animatedShips.length} Ships Active</strong>
            </div>
            <div className="bg-[#091e36] p-3 rounded-xl border border-[#203a5e]">
              <span className="text-[10px] text-slate-400 block font-semibold">CHOKEPOINT GATES</span>
              <strong className="text-amber-300 text-sm">{animatedChokepoints.length} Monitored Gates</strong>
            </div>
            <div className="bg-[#091e36] p-3 rounded-xl border border-[#203a5e]">
              <span className="text-[10px] text-slate-400 block font-semibold">CRISIS STATE</span>
              <strong className={scenario === 'HORMUZ_CLOSURE' ? 'text-rose-400 text-sm font-bold' : 'text-emerald-400 text-sm'}>
                {scenario === 'HORMUZ_CLOSURE' ? 'BLOCKADE ACTIVE' : 'NOMINAL OPS'}
              </strong>
            </div>
          </div>

          {/* Active Vessels & Telemetry List */}
          <div className="bg-[#091e36] border border-[#203a5e] p-4 rounded-xl space-y-3 font-mono text-xs">
            <div className="flex justify-between items-center border-b border-[#1b3454] pb-2">
              <span className="font-bold text-slate-200 uppercase">Active Vessel Telemetry &amp; Rerouted Trajectories</span>
              <span className="text-slate-400">{animatedShips.length} Vessels Tracked</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {animatedShips.slice(0, 3).map((ship) => (
                <div 
                  key={ship.id} 
                  className={`p-3 rounded-lg border transition-all ${
                    ship.routeStatus === 'CONTINGENCY' || ship.routeStatus === 'REROUTING'
                      ? 'bg-[#0e2746] border-cyan-400 text-white shadow-md' 
                      : 'bg-[#051424] border-[#203a5e] text-slate-300'
                  }`}
                >
                  <div className="flex justify-between items-center mb-1">
                    <span className="font-bold text-cyan-300">{ship.name}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded font-bold ${
                      ship.routeStatus === 'CONTINGENCY' || ship.routeStatus === 'REROUTING'
                        ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30' 
                        : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                    }`}>
                      {ship.routeStatus}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-400 truncate">Route: {ship.routeId}</div>
                  <div className="text-[10px] text-emerald-400 mt-1 font-bold">
                    ETA: +{ship.etaDays}d | Progress: {Math.round(ship.currentProgressPct * 100)}%
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

      </div>
    </div>
  );
};
