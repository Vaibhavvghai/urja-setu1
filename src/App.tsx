import React, { useState, useEffect } from 'react';
import { NavigationTab, ThreatLevel, Vessel, ContingencyLever, RerouteOption, FuelType, NewsItem } from './types';
import { 
  INITIAL_VESSELS, 
  INITIAL_CHOKEPOINTS, 
  INITIAL_LEVERS, 
  REFINERIES, 
  CRUDE_GRADES, 
  REROUTE_OPTIONS,
  INITIAL_NEWS_ITEMS
} from './data/mockData';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { LandingPage } from './components/LandingPage';
import { RouteIntelligencePage } from './components/RouteIntelligencePage';
import { RollingReservePage } from './components/RollingReservePage';
import { ShadowFleetPage } from './components/ShadowFleetPage';
import { ContingencyStackPage } from './components/ContingencyStackPage';
import { NewsFeedPage } from './components/NewsFeedPage';
import { SettingsPage } from './components/SettingsPage';
import { ActiveReserveOptimizerPage } from './components/ActiveReserveOptimizerPage';
import { MolecularCompatibilityPage } from './components/MolecularCompatibilityPage';
import { SystemHealthPage } from './components/SystemHealthPage';
import { sseStreamManager } from './api/sse';

export function App() {
  const [currentTab, setCurrentTab] = useState<NavigationTab>('landing');
  const [currentFuel, setCurrentFuel] = useState<FuelType>('CRUDE');
  const [threatLevel, setThreatLevel] = useState<ThreatLevel>('LEVEL 2');
  const [reserveDays, setReserveDays] = useState<number>(42);
  const [isCrisisActive, setIsCrisisActive] = useState<boolean>(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState<boolean>(false);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(false);

  // Dynamic State Collections
  const [vessels, setVessels] = useState<Vessel[]>(INITIAL_VESSELS);
  const [chokepoints, setChokepoints] = useState(INITIAL_CHOKEPOINTS);
  const [levers, setLevers] = useState<ContingencyLever[]>(INITIAL_LEVERS);
  const [rerouteOptions, setRerouteOptions] = useState<RerouteOption[]>(REROUTE_OPTIONS);
  const [newsItems, setNewsItems] = useState<NewsItem[]>(INITIAL_NEWS_ITEMS);
  const [streamConnectionStatus, setStreamConnectionStatus] = useState<string>('CONNECTED');

  // Connect to SSE Stream for Live Optimizer & Vessel Updates
  useEffect(() => {
    const unsubStatus = sseStreamManager.onStatusChange(status => {
      setStreamConnectionStatus(status);
    });

    const unsubVessels = sseStreamManager.subscribe('vessel_position_updated', event => {
      if (event.payload && event.payload.vesselId) {
        setVessels(prev => prev.map(v => {
          if (v.id === event.payload.vesselId) {
            return {
              ...v,
              lat: event.payload.lat ?? v.lat,
              lng: event.payload.lng ?? v.lng,
              etaDays: event.payload.etaDays ?? v.etaDays,
              lastPing: new Date().toISOString()
            };
          }
          return v;
        }));
      }
    });

    const unsubPlan = sseStreamManager.subscribe('reserve_plan_updated', event => {
      if (event.payload && event.payload.usableReserveDays) {
        setReserveDays(event.payload.usableReserveDays);
      }
    });

    return () => {
      unsubStatus();
      unsubVessels();
      unsubPlan();
    };
  }, []);

  // Trigger Strait of Hormuz Crisis Simulation
  const handleTriggerCrisis = () => {
    if (isCrisisActive) {
      // Deactivate crisis simulation
      setIsCrisisActive(false);
      setThreatLevel('LEVEL 2');
      setReserveDays(42);
      setChokepoints(prev => prev.map(c => c.id === 'HORMUZ' ? { ...c, status: 'OPEN', estimatedDelayDays: 0 } : c));
    } else {
      // Activate Strait of Hormuz Blockade Crisis
      setIsCrisisActive(true);
      setThreatLevel('CRITICAL');
      setReserveDays(9); // Drops to 9-day reserve baseline
      setChokepoints(prev => prev.map(c => c.id === 'HORMUZ' ? { ...c, status: 'DISRUPTED', estimatedDelayDays: 31 } : c));
      
      // Update vessels status
      setVessels(prev => prev.map(v => {
        if (v.primaryRoute.includes('Hormuz')) {
          return { ...v, status: 'REROUTING', etaDays: v.etaDays + 24 };
        }
        return v;
      }));
    }
  };

  // Update Route Split Ratio for a vessel in Rolling Reserve
  const handleUpdateVesselSplit = (vesselId: string, primaryPct: number, secondaryPct: number) => {
    setVessels(prev => prev.map(v => {
      if (v.id === vesselId) {
        return {
          ...v,
          splitRatio: { primary: primaryPct, secondary: secondaryPct },
          status: 'REROUTING'
        };
      }
      return v;
    }));
  };

  // Add new Shadow Vessel
  const handleAddShadowVessel = (newVessel: Vessel) => {
    setVessels(prev => [newVessel, ...prev]);
  };

  // Toggle Contingency Lever Activation
  const handleToggleLever = (leverId: string) => {
    setLevers(prev => prev.map(l => {
      if (l.id === leverId) {
        const nextActive = !l.active;
        if (nextActive) setReserveDays(r => Math.min(60, r + 4));
        else setReserveDays(r => Math.max(5, r - 4));
        return { ...l, active: nextActive };
      }
      return l;
    }));
  };

  // Finalize Reroute Option
  const handleFinalizeReroute = (option: RerouteOption) => {
    setVessels(prev => prev.map(v => ({
      ...v,
      primaryRoute: option.name,
      etaDays: v.etaDays + option.deltaDays,
      status: 'REROUTING'
    })));
  };

  // System Reset
  const handleResetSystem = () => {
    setVessels(INITIAL_VESSELS);
    setChokepoints(INITIAL_CHOKEPOINTS);
    setLevers(INITIAL_LEVERS);
    setIsCrisisActive(false);
    setThreatLevel('LEVEL 2');
    setReserveDays(42);
  };

  // Standalone Landing Page View
  if (currentTab === 'landing') {
    return (
      <LandingPage
        onNavigate={setCurrentTab}
        onTriggerCrisis={handleTriggerCrisis}
        isCrisisActive={isCrisisActive}
        reserveDays={reserveDays}
        threatLevel={threatLevel}
        currentFuel={currentFuel}
        onSelectFuel={setCurrentFuel}
      />
    );
  }

  // Command Center Main Dashboard View
  return (
    <div className="min-h-screen bg-[#051424] text-[#d4e4fa] font-sans flex flex-col antialiased">
      <Header
        currentTab={currentTab}
        onSelectTab={setCurrentTab}
        currentFuel={currentFuel}
        onSelectFuel={setCurrentFuel}
        threatLevel={threatLevel}
        reserveDays={reserveDays}
        onTriggerCrisis={handleTriggerCrisis}
        isCrisisActive={isCrisisActive}
        mobileMenuOpen={mobileMenuOpen}
        setMobileMenuOpen={setMobileMenuOpen}
        isSidebarCollapsed={isSidebarCollapsed}
        setIsSidebarCollapsed={setIsSidebarCollapsed}
      />

      <div className="flex flex-1 w-full relative">
        <Sidebar
          currentTab={currentTab}
          onSelectTab={setCurrentTab}
          isCrisisActive={isCrisisActive}
          onTriggerCrisis={handleTriggerCrisis}
          mobileMenuOpen={mobileMenuOpen}
          setMobileMenuOpen={setMobileMenuOpen}
          isCollapsed={isSidebarCollapsed}
          setIsCollapsed={setIsSidebarCollapsed}
        />

        <main className="flex-1 w-full min-w-0 p-3 sm:p-4 md:p-5 overflow-x-hidden">
          {currentTab === 'routes' && (
            <RouteIntelligencePage
              vessels={vessels}
              chokepoints={chokepoints}
              rerouteOptions={rerouteOptions}
              isCrisisActive={isCrisisActive}
              onTriggerCrisis={handleTriggerCrisis}
              onFinalizeReroute={handleFinalizeReroute}
              currentFuel={currentFuel}
              onSelectFuel={setCurrentFuel}
            />
          )}

          {currentTab === 'rolling' && (
            <RollingReservePage
              vessels={vessels}
              onUpdateVesselSplit={handleUpdateVesselSplit}
              currentFuel={currentFuel}
              onSelectFuel={setCurrentFuel}
            />
          )}

          {currentTab === 'shadow' && (
            <ShadowFleetPage
              vessels={vessels}
              onAddShadowVessel={handleAddShadowVessel}
              isCrisisActive={isCrisisActive}
              currentFuel={currentFuel}
              onSelectFuel={setCurrentFuel}
            />
          )}

          {currentTab === 'contingency' && (
            <ContingencyStackPage
              levers={levers}
              onToggleLever={handleToggleLever}
              refineries={REFINERIES}
              crudeGrades={CRUDE_GRADES}
              reserveDays={reserveDays}
              isCrisisActive={isCrisisActive}
              currentFuel={currentFuel}
              onSelectFuel={setCurrentFuel}
            />
          )}

          {currentTab === 'optimizer' && (
            <ActiveReserveOptimizerPage />
          )}

          {currentTab === 'molecular' && (
            <MolecularCompatibilityPage />
          )}

          {currentTab === 'health' && (
            <SystemHealthPage />
          )}

          {currentTab === 'news' && (
            <NewsFeedPage
              newsItems={newsItems}
              setNewsItems={setNewsItems}
              currentFuel={currentFuel}
              onSelectFuel={setCurrentFuel}
              threatLevel={threatLevel}
            />
          )}

          {currentTab === 'settings' && (
            <SettingsPage
              threatLevel={threatLevel}
              onSetThreatLevel={setThreatLevel}
              reserveDays={reserveDays}
              onSetReserveDays={setReserveDays}
              onResetSystem={handleResetSystem}
            />
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
