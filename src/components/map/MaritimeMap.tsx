import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';

import { Port } from '../../types/Port';
import { Route } from '../../types/Route';
import { Ship } from '../../types/Ship';
import { Chokepoint } from '../../types/Chokepoint';
import { ScenarioType, getInterpolatedPoint } from '../../hooks/useAnimatedRoutes';

import { ScenarioToggle } from './ScenarioToggle';
import { Legend } from './Legend';
import { RoutePopup } from './RoutePopup';

interface MaritimeMapProps {
  scenario: ScenarioType;
  onToggleScenario: (scenario?: ScenarioType) => void;
  ports: Port[];
  routes: Route[];
  ships: Ship[];
  chokepoints: Chokepoint[];
  selectedRoute: Route | null;
  selectedPort: Port | null;
  selectedChokepoint: Chokepoint | null;
  onSelectRoute: (routeId: string | null) => void;
  onSelectPort: (portId: string | null) => void;
  onSelectChokepoint: (chokepointId: string | null) => void;
  onClearSelections: () => void;
}

export const MaritimeMap: React.FC<MaritimeMapProps> = ({
  scenario,
  onToggleScenario,
  ports,
  routes,
  ships,
  chokepoints,
  selectedRoute,
  selectedPort,
  selectedChokepoint,
  onSelectRoute,
  onSelectPort,
  onSelectChokepoint,
  onClearSelections
}) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);

  // Layer Groups
  const portsLayerRef = useRef<L.LayerGroup | null>(null);
  const routesLayerRef = useRef<L.LayerGroup | null>(null);
  const shipsLayerRef = useRef<L.LayerGroup | null>(null);
  const chokepointsLayerRef = useRef<L.LayerGroup | null>(null);
  const riskLayerRef = useRef<L.LayerGroup | null>(null);

  // Layer Visibility Control
  const [layerVisibility, setLayerVisibility] = useState({
    ports: true,
    routes: true,
    ships: true,
    chokepoints: true,
    riskOverlays: true
  });

  const handleToggleLayer = (key: keyof typeof layerVisibility) => {
    setLayerVisibility(prev => ({ ...prev, [key]: !prev[key] }));
  };

  // Ensure Leaflet CSS is loaded dynamically
  useEffect(() => {
    if (!document.getElementById('leaflet-css')) {
      const link = document.createElement('link');
      link.id = 'leaflet-css';
      link.rel = 'stylesheet';
      link.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
      document.head.appendChild(link);
    }
  }, []);

  // Initialize Map
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    // Centered over Indian Ocean / Middle East / Global maritime network
    const map = L.map(mapContainerRef.current, {
      center: [18.0, 65.0],
      zoom: 3.5,
      minZoom: 2,
      maxZoom: 10,
      zoomControl: false,
      attributionControl: false
    });

    // Dark Basemap (CARTO Dark Matter)
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
      subdomains: 'abcd',
      maxZoom: 19
    }).addTo(map);

    // Zoom control in bottom right
    L.control.zoom({ position: 'bottomright' }).addTo(map);

    // Initialize Layer Groups
    portsLayerRef.current = L.layerGroup().addTo(map);
    routesLayerRef.current = L.layerGroup().addTo(map);
    shipsLayerRef.current = L.layerGroup().addTo(map);
    chokepointsLayerRef.current = L.layerGroup().addTo(map);
    riskLayerRef.current = L.layerGroup().addTo(map);

    mapInstanceRef.current = map;

    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, []);

  // Render Routes (Layer 2 & Layer 6 Highlight)
  useEffect(() => {
    if (!mapInstanceRef.current || !routesLayerRef.current) return;
    const group = routesLayerRef.current;
    group.clearLayers();

    if (!layerVisibility.routes) return;

    routes.forEach(route => {
      // Convert [lng, lat] to [lat, lng] for Leaflet
      const latLngs: [number, number][] = route.coordinates.map(c => [c[1], c[0]]);

      let strokeColor = '#22c55e'; // NORMAL
      let dashArray = '';
      if (route.status === 'CONTINGENCY') strokeColor = '#f97316';
      if (route.status === 'BLOCKED') {
        strokeColor = '#ef4444';
        dashArray = '6, 8';
      }
      if (route.status === 'LOW_CONFIDENCE') strokeColor = '#9ca3af';
      if (route.status === 'LAST_RESORT') strokeColor = '#a855f7';

      const isSelected = selectedRoute?.id === route.id;

      // Glow effect background polyline if selected
      if (isSelected) {
        L.polyline(latLngs, {
          color: strokeColor,
          weight: 10,
          opacity: 0.35
        }).addTo(group);
      }

      const line = L.polyline(latLngs, {
        color: strokeColor,
        weight: isSelected ? 4 : 2.5,
        opacity: isSelected ? 1.0 : 0.8,
        dashArray: dashArray
      });

      line.on('click', () => {
        onSelectPort(null);
        onSelectChokepoint(null);
        onSelectRoute(route.id);
      });

      // Hover tooltip
      line.bindTooltip(`
        <div style="font-family: monospace; font-size: 11px; background: #0a1826; color: #d4e4fa; border: 1px solid #45464d; padding: 4px 8px; border-radius: 4px;">
          <strong>${route.name}</strong><br/>
          <span>Status: <span style="color: ${strokeColor}">${route.status}</span> | ETA: ${route.currentEtaDays}d</span>
        </div>
      `, { sticky: true, opacity: 0.9, direction: 'top' });

      line.addTo(group);
    });
  }, [routes, selectedRoute, layerVisibility.routes, onSelectRoute, onSelectPort, onSelectChokepoint]);

  // Render Ports (Layer 1)
  useEffect(() => {
    if (!mapInstanceRef.current || !portsLayerRef.current) return;
    const group = portsLayerRef.current;
    group.clearLayers();

    if (!layerVisibility.ports) return;

    ports.forEach(port => {
      const isIndia = port.country === 'India';
      const isSelected = selectedPort?.id === port.id;

      const markerHtml = `
        <div style="
          position: relative;
          width: ${isIndia ? '20px' : '16px'};
          height: ${isIndia ? '20px' : '16px'};
          background: ${isIndia ? '#3b82f6' : '#f59e0b'};
          border: 2px solid ${isSelected ? '#ffffff' : '#051424'};
          border-radius: 50%;
          box-shadow: 0 0 ${isSelected ? '15px #3b82f6' : '8px rgba(0,0,0,0.8)'};
          cursor: pointer;
          display: flex;
          align-items: center;
          justify-content: center;
        ">
          ${isIndia ? '<div style="width: 6px; height: 6px; background: #ffffff; border-radius: 50%;"></div>' : ''}
          <div style="
            position: absolute;
            top: -18px;
            left: 50%;
            transform: translateX(-50%);
            white-space: nowrap;
            font-family: monospace;
            font-size: 9px;
            font-weight: bold;
            color: ${isIndia ? '#60a5fa' : '#fcd34d'};
            background: rgba(5, 20, 36, 0.85);
            padding: 1px 4px;
            border-radius: 3px;
            border: 1px solid rgba(69, 70, 77, 0.6);
            pointer-events: none;
          ">
            ${port.name.split(' ')[0]}
          </div>
        </div>
      `;

      const customIcon = L.divIcon({
        html: markerHtml,
        className: 'custom-port-marker',
        iconSize: [20, 20],
        iconAnchor: [10, 10]
      });

      const marker = L.marker([port.lat, port.lng], { icon: customIcon });

      marker.on('click', () => {
        onSelectRoute(null);
        onSelectChokepoint(null);
        onSelectPort(port.id);
      });

      marker.addTo(group);
    });
  }, [ports, selectedPort, layerVisibility.ports, onSelectPort, onSelectRoute, onSelectChokepoint]);

  // Render Chokepoints & Risk Overlays (Layer 4 & Layer 5)
  useEffect(() => {
    if (!mapInstanceRef.current || !chokepointsLayerRef.current || !riskLayerRef.current) return;
    const group = chokepointsLayerRef.current;
    const riskGroup = riskLayerRef.current;
    group.clearLayers();
    riskGroup.clearLayers();

    if (layerVisibility.chokepoints) {
      chokepoints.forEach(cp => {
        const isBlocked = cp.status === 'BLOCKED';
        const isSelected = selectedChokepoint?.id === cp.id;

        const cpHtml = `
          <div style="
            position: relative;
            width: 24px;
            height: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
          ">
            <div style="
              position: absolute;
              width: 100%;
              height: 100%;
              border-radius: 50%;
              background: ${cp.severityColor};
              opacity: 0.3;
              ${isBlocked ? 'animation: ping 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;' : ''}
            "></div>
            <div style="
              width: 12px;
              height: 12px;
              background: ${cp.severityColor};
              border: 2px solid #ffffff;
              border-radius: 50%;
              box-shadow: 0 0 10px ${cp.severityColor};
            "></div>
            <div style="
              position: absolute;
              bottom: -18px;
              left: 50%;
              transform: translateX(-50%);
              white-space: nowrap;
              font-family: monospace;
              font-size: 9px;
              font-weight: bold;
              color: ${cp.severityColor};
              background: #051424;
              padding: 1px 4px;
              border-radius: 3px;
              border: 1px solid ${cp.severityColor};
            ">
              ${cp.name}
            </div>
          </div>
        `;

        const cpIcon = L.divIcon({
          html: cpHtml,
          className: 'custom-chokepoint-marker',
          iconSize: [24, 24],
          iconAnchor: [12, 12]
        });

        const marker = L.marker([cp.lat, cp.lng], { icon: cpIcon });

        marker.on('click', () => {
          onSelectRoute(null);
          onSelectPort(null);
          onSelectChokepoint(cp.id);
        });

        marker.addTo(group);
      });
    }

    // Risk Overlay for Strait of Hormuz if Crisis Active
    if (layerVisibility.riskOverlays && scenario === 'HORMUZ_CLOSURE') {
      const hormuzCp = chokepoints.find(c => c.id === 'CHOKE-HORMUZ');
      if (hormuzCp) {
        L.circle([hormuzCp.lat, hormuzCp.lng], {
          radius: 250000, // 250 km warning zone
          color: '#ef4444',
          fillColor: '#ef4444',
          fillOpacity: 0.18,
          weight: 2,
          dashArray: '4, 6'
        }).addTo(riskGroup);
      }
    }
  }, [chokepoints, selectedChokepoint, layerVisibility.chokepoints, layerVisibility.riskOverlays, scenario, onSelectChokepoint, onSelectRoute, onSelectPort]);

  // Render Animated Vessels (Layer 3)
  useEffect(() => {
    if (!mapInstanceRef.current || !shipsLayerRef.current) return;
    const group = shipsLayerRef.current;
    group.clearLayers();

    if (!layerVisibility.ships) return;

    ships.forEach(ship => {
      const parentRoute = routes.find(r => r.id === ship.routeId);
      if (!parentRoute) return;

      // Calculate current interpolated [lng, lat]
      const currentPos = getInterpolatedPoint(parentRoute.coordinates, ship.currentProgressPct);
      const [lng, lat] = currentPos;

      let vesselColor = '#60a5fa'; // Normal
      if (ship.routeStatus === 'CONTINGENCY') vesselColor = '#f97316';
      if (ship.routeStatus === 'BLOCKED') vesselColor = '#ef4444';

      const vesselHtml = `
        <div style="
          width: 14px;
          height: 14px;
          background: ${vesselColor};
          border: 1.5px solid #ffffff;
          border-radius: 2px;
          transform: rotate(45deg);
          box-shadow: 0 0 8px ${vesselColor};
          cursor: pointer;
        "></div>
      `;

      const shipIcon = L.divIcon({
        html: vesselHtml,
        className: 'custom-ship-marker',
        iconSize: [14, 14],
        iconAnchor: [7, 7]
      });

      const marker = L.marker([lat, lng], { icon: shipIcon });

      marker.bindTooltip(`
        <div style="font-family: monospace; font-size: 10px; background: #051424; color: #d4e4fa; border: 1px solid #45464d; padding: 4px 6px; border-radius: 4px;">
          <strong>${ship.name} (${ship.vesselClass})</strong><br/>
          <span>Cargo: ${ship.cargoType} (${ship.cargoVolume})</span><br/>
          <span>ETA: ${ship.etaDays}d | Speed: ${ship.speedKnots} kn</span>
        </div>
      `, { direction: 'top', opacity: 0.95 });

      marker.addTo(group);
    });
  }, [ships, routes, layerVisibility.ships]);

  return (
    <div className="relative w-full h-[calc(100vh-8rem)] md:h-[calc(100vh-5rem)] rounded-xl overflow-hidden border border-[#45464d] shadow-2xl bg-[#051424]">
      {/* Map Container */}
      <div ref={mapContainerRef} className="w-full h-full z-0" />

      {/* Top Left: Scenario Toggle Control */}
      <div className="absolute top-4 left-4 z-20">
        <ScenarioToggle scenario={scenario} onToggle={onToggleScenario} />
      </div>

      {/* Top Right: Legend & Layer Control */}
      <div className="absolute top-4 right-4 z-20 hidden md:block">
        <Legend layerVisibility={layerVisibility} onToggleLayer={handleToggleLayer} />
      </div>

      {/* Selected Item Side Panel Overlay (Bloomberg Style) */}
      {(selectedRoute || selectedPort || selectedChokepoint) && (
        <div className="absolute bottom-6 left-4 z-30 w-full max-w-sm sm:max-w-md">
          <RoutePopup
            selectedRoute={selectedRoute}
            selectedPort={selectedPort}
            selectedChokepoint={selectedChokepoint}
            onClose={onClearSelections}
          />
        </div>
      )}

      {/* Map Watermark Banner */}
      <div className="absolute bottom-2 left-2 z-10 font-mono text-[9px] text-[#c6c6cd]/50 bg-[#051424]/70 px-2 py-0.5 rounded pointer-events-none">
        URJA SETU MARITIME LOGISTICS VECTOR ENGINE | SIMULATED TELEMETRY
      </div>
    </div>
  );
};
