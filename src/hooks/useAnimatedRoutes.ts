import { useState, useEffect, useRef, useCallback } from 'react';
import { Route, RouteStatus } from '../types/Route';
import { Port } from '../types/Port';
import { Ship } from '../types/Ship';
import { Chokepoint } from '../types/Chokepoint';
import { FuelType } from '../types';

import initialPorts from '../data/ports.json';
import initialChokepoints from '../data/chokepoints.json';
import initialRoutes from '../data/routes.json';
import initialShips from '../data/ships.json';

export type ScenarioType = 'NORMAL' | 'HORMUZ_CLOSURE';

export function getInterpolatedPoint(coords: [number, number][], progressPct: number): [number, number] {
  if (!coords || coords.length === 0) return [0, 0];
  if (coords.length === 1) return coords[0];

  const clampedProgress = Math.max(0, Math.min(1, progressPct));
  let totalDist = 0;
  const segmentLengths: number[] = [];
  for (let i = 0; i < coords.length - 1; i++) {
    const dx = coords[i + 1][0] - coords[i][0];
    const dy = coords[i + 1][1] - coords[i][1];
    const dist = Math.sqrt(dx * dx + dy * dy);
    segmentLengths.push(dist);
    totalDist += dist;
  }

  if (totalDist === 0) return coords[0];
  const targetDist = clampedProgress * totalDist;
  let accumulatedDist = 0;

  for (let i = 0; i < segmentLengths.length; i++) {
    const segDist = segmentLengths[i];
    if (accumulatedDist + segDist >= targetDist || i === segmentLengths.length - 1) {
      const segProgress = segDist > 0 ? (targetDist - accumulatedDist) / segDist : 0;
      const start = coords[i];
      const end = coords[i + 1];
      const lng = start[0] + (end[0] - start[0]) * segProgress;
      const lat = start[1] + (end[1] - start[1]) * segProgress;
      return [lng, lat];
    }
    accumulatedDist += segDist;
  }

  return coords[coords.length - 1];
}

export function useAnimatedRoutes(externalCrisisActive?: boolean, currentFuel: FuelType = 'CRUDE') {
  const [scenario, setScenario] = useState<ScenarioType>(externalCrisisActive ? 'HORMUZ_CLOSURE' : 'NORMAL');
  const [ports] = useState<Port[]>(initialPorts as Port[]);
  const [chokepoints, setChokepoints] = useState<Chokepoint[]>(initialChokepoints as Chokepoint[]);
  const [routes, setRoutes] = useState<Route[]>(initialRoutes as Route[]);
  const [allShips] = useState<Ship[]>(initialShips as Ship[]);
  const [ships, setShips] = useState<Ship[]>(() => 
    (initialShips as Ship[]).filter(s => !s.fuelType || s.fuelType === currentFuel)
  );

  const [selectedRouteId, setSelectedRouteId] = useState<string | null>(null);
  const [selectedPortId, setSelectedPortId] = useState<string | null>(null);
  const [selectedChokepointId, setSelectedChokepointId] = useState<string | null>(null);

  // Sync external crisis state & fuel type changes
  useEffect(() => {
    if (externalCrisisActive !== undefined) {
      setScenario(externalCrisisActive ? 'HORMUZ_CLOSURE' : 'NORMAL');
    }
  }, [externalCrisisActive]);

  // Sync ships when currentFuel changes
  useEffect(() => {
    const filtered = allShips.filter(s => !s.fuelType || s.fuelType === currentFuel);
    setShips(filtered.length > 0 ? filtered : allShips);
  }, [currentFuel, allShips]);

  // Update routes & chokepoints based on current scenario
  useEffect(() => {
    if (scenario === 'HORMUZ_CLOSURE') {
      // Update Chokepoints
      setChokepoints(prev => prev.map(cp => {
        if (cp.id === 'CHOKE-HORMUZ') {
          return {
            ...cp,
            status: 'BLOCKED',
            severityColor: '#ef4444',
            description: 'CRITICAL BLOCKADE ACTIVE: Strait completely non-navigable for tanking vessels.',
            vesselsAffected: 184
          };
        }
        if (cp.id === 'CHOKE-BABELMANDEB') {
          return {
            ...cp,
            status: 'DISRUPTED',
            severityColor: '#f97316',
            description: 'Red Sea traffic heavily congested due to Yanbu bypass rerouting.',
            vesselsAffected: 78
          };
        }
        return cp;
      }));

      // Update Routes - mark Hormuz primary blocked, active bypasses available
      setRoutes(prev => prev.map(r => {
        if (r.id === 'RT-RAS-MUMBAI') {
          return {
            ...r,
            status: 'BLOCKED',
            currentEtaDays: 99.0,
            warnings: ['CRITICAL: Strait of Hormuz closed by military blockade. Tanker passage denied.'],
            currentUtilizationPct: 0,
            remainingCapacityBpd: 0
          };
        }
        if (r.id === 'RT-YANBU-MUMBAI') {
          return {
            ...r,
            status: 'CONTINGENCY',
            transitDays: 9.5,
            currentEtaDays: 9.5,
            capacityBpd: 2400000,
            currentUtilizationPct: 98,
            warnings: ['Petroline overland pump capacity operating at 98% max rating']
          };
        }
        if (r.id === 'RT-FUJAIRAH-MUMBAI') {
          return {
            ...r,
            status: 'CONTINGENCY',
            transitDays: 4.8,
            currentEtaDays: 4.8,
            capacityBpd: 1800000,
            currentUtilizationPct: 95,
            warnings: ['ADCOP pipeline Fujairah offshore loading queue: 3.2 days delay']
          };
        }
        return r;
      }));

      // Update Ships to point to bypass routes
      setShips(prev => prev.map((s, idx) => {
        if (s.routeId === 'RT-RAS-MUMBAI' || idx === 0) {
          return {
            ...s,
            routeId: 'RT-YANBU-MUMBAI',
            routeStatus: 'CONTINGENCY',
            currentProgressPct: 0.2,
            etaDays: 9.5
          };
        }
        if (idx === 1) {
          return {
            ...s,
            routeId: 'RT-FUJAIRAH-MUMBAI',
            routeStatus: 'CONTINGENCY',
            currentProgressPct: 0.35,
            etaDays: 4.8
          };
        }
        return s;
      }));
    } else {
      setChokepoints(initialChokepoints as Chokepoint[]);
      setRoutes(initialRoutes as Route[]);
      setShips(initialShips as Ship[]);
    }
  }, [scenario]);

  // Dynamically apply selected alternate route to vessel tracks
  const applyAlternateRouteToShips = useCallback((routeId: string, waypoints?: [number, number][], routeName?: string) => {
    setSelectedRouteId(routeId);

    const activeWaypoints: [number, number][] = (waypoints && waypoints.length > 0)
      ? waypoints
      : [[38.0, 24.0], [43.5, 12.5], [58.0, 16.0], [68.0, 18.0], [69.8, 22.4]];

    // Ensure the route exists in routes array so getInterpolatedPoint can render it
    setRoutes(prev => {
      const exists = prev.some(r => r.id === routeId);
      if (exists) {
        return prev.map(r => {
          if (r.id === routeId) {
            return {
              ...r,
              status: 'CONTINGENCY',
              coordinates: activeWaypoints
            };
          }
          return r;
        });
      }

      // Add as a new active route
      const newRoute: Route = {
        id: routeId,
        name: routeName || 'P2 Alternate Contingency Route',
        origin: 'Yanbu Port',
        destination: 'Sikka Regas Terminal',
        coordinates: activeWaypoints,
        distanceNm: 1850,
        transitDays: 9.5,
        currentEtaDays: 9.5,
        capacityBpd: 2500000,
        currentUtilizationPct: 85,
        remainingCapacityBpd: 350000,
        confidencePct: 92,
        source: 'P1/P2 Integrated Route Recommender',
        status: 'CONTINGENCY',
        warnings: ['Active Reroute Deployment']
      };
      return [...prev, newRoute];
    });

    // Reroute vessels onto this route and restart their animation trajectory!
    setShips(prevShips => prevShips.map((ship, idx) => {
      // Assign primary vessels or all ships in crisis mode to the new route
      return {
        ...ship,
        routeId: routeId,
        routeStatus: 'CONTINGENCY',
        currentProgressPct: (0.15 + idx * 0.2) % 0.8,
        etaDays: 9.5 + idx * 1.5
      };
    }));
  }, []);

  // Animation Loop for moving ships continuously
  const animFrameRef = useRef<number | null>(null);

  useEffect(() => {
    let lastTime = performance.now();

    const animate = (now: number) => {
      const deltaSec = (now - lastTime) / 1000;
      lastTime = now;

      setShips(prevShips => {
        return prevShips.map(ship => {
          const speedFactor = 0.015; // Smooth visible movement speed
          let nextProgress = ship.currentProgressPct + deltaSec * speedFactor;
          if (nextProgress > 1.0) {
            nextProgress = 0.0;
          }
          return {
            ...ship,
            currentProgressPct: nextProgress
          };
        });
      });

      animFrameRef.current = requestAnimationFrame(animate);
    };

    animFrameRef.current = requestAnimationFrame(animate);

    return () => {
      if (animFrameRef.current) {
        cancelAnimationFrame(animFrameRef.current);
      }
    };
  }, []);

  const toggleScenario = useCallback((newScenario?: ScenarioType) => {
    setScenario(prev => {
      if (newScenario) return newScenario;
      return prev === 'NORMAL' ? 'HORMUZ_CLOSURE' : 'NORMAL';
    });
  }, []);

  const selectedRoute = routes.find(r => r.id === selectedRouteId) || null;
  const selectedPort = ports.find(p => p.id === selectedPortId) || null;
  const selectedChokepoint = chokepoints.find(c => c.id === selectedChokepointId) || null;

  return {
    scenario,
    toggleScenario,
    ports,
    chokepoints,
    routes,
    ships,
    selectedRoute,
    selectedPort,
    selectedChokepoint,
    setSelectedRouteId,
    setSelectedPortId,
    setSelectedChokepointId,
    applyAlternateRouteToShips,
    clearSelections: () => {
      setSelectedRouteId(null);
      setSelectedPortId(null);
      setSelectedChokepointId(null);
    }
  };
}
