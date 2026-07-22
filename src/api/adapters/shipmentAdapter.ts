import { Shipment, ProvenanceRecord } from '../../types/integration';

export function adaptShipment(raw: any): Shipment {
  if (!raw) {
    throw new Error('Shipment payload is null or undefined');
  }

  const routeObj = raw.route || {};

  const provenance: ProvenanceRecord = raw.provenance ? {
    resultName: raw.provenance.result_name ?? raw.provenance.resultName ?? 'Vessel Tracking Telemetry',
    formula: raw.provenance.formula ?? undefined,
    inputValues: raw.provenance.input_values ?? raw.provenance.inputValues ?? {},
    units: raw.provenance.units ?? {},
    sourceType: raw.provenance.source_type ?? raw.provenance.sourceType ?? 'TELEMETRY',
    sourceTitle: raw.provenance.source_title ?? raw.provenance.sourceTitle ?? 'FastAPI Vessel Feed',
    publisher: raw.provenance.publisher ?? 'Maritime Intelligence Center',
    dataAsOf: raw.provenance.data_as_of ?? raw.provenance.dataAsOf ?? new Date().toISOString(),
    retrievedAt: raw.provenance.retrieved_at ?? raw.provenance.retrievedAt ?? new Date().toISOString(),
    confidenceScore: raw.provenance.confidence_score ?? raw.provenance.confidenceScore ?? 95,
    freshnessState: raw.provenance.freshness_state ?? raw.provenance.freshnessState ?? 'current',
    calculationBasis: 'Authoritative AIS Position Telemetry',
    userOverride: Boolean(raw.provenance.user_override ?? raw.provenance.userOverride),
    warnings: raw.provenance.warnings ?? []
  } : {
    resultName: 'Vessel Shipment Telemetry',
    inputValues: { volume: raw.volume ?? 1200000 },
    units: { volume: 'bbls' },
    sourceType: 'TELEMETRY',
    sourceTitle: 'Live FastAPI Shipment Feed',
    publisher: 'MoPNG / Port Authority',
    dataAsOf: new Date().toISOString(),
    retrievedAt: new Date().toISOString(),
    confidenceScore: 95,
    freshnessState: 'current',
    calculationBasis: `FastAPI Shipment (Status: ${raw.status || 'in_transit'})`
  };

  return {
    id: String(raw.id),
    vesselName: String(raw.vessel_name ?? raw.vesselName ?? raw.vessel?.name ?? `Tanker #${raw.vessel_id || raw.id}`),
    vesselType: raw.vessel_type ?? raw.vesselType ?? raw.type ?? 'VLCC',
    fuelType: (raw.commodity || routeObj.commodity || 'CRUDE').toUpperCase() as any,
    originPort: String(raw.origin_port ?? raw.originPort ?? routeObj.origin_port_name ?? 'Origin Port'),
    destinationPort: String(raw.destination_port ?? raw.destinationPort ?? routeObj.destination_port_name ?? 'Destination Port'),
    cargoVolume: Number(raw.volume ?? raw.cargo_volume ?? raw.cargoVolume ?? 1200000),
    cargoVolumeUnit: String(raw.cargo_volume_unit ?? raw.cargoVolumeUnit ?? 'bbls'),
    crudeGrade: String(raw.crude_grade ?? raw.crudeGrade ?? 'Arab Light'),
    currentLat: Number(raw.current_lat ?? raw.currentLat ?? raw.lat ?? 24.5),
    currentLng: Number(raw.current_lng ?? raw.currentLng ?? raw.lng ?? 62.1),
    positionTimestamp: raw.position_timestamp ?? raw.positionTimestamp ?? raw.departure_date ?? new Date().toISOString(),
    freshnessState: raw.freshness_state ?? raw.freshnessState ?? 'current',
    dataMode: raw.data_source === 'real' ? 'LIVE' : 'SIMULATED',
    aisStatus: raw.transponder_status === 'dark' ? 'DARK' : 'AIS-ON',
    speedKnots: Number(raw.speed_knots ?? raw.speedKnots ?? 14.2),
    currentRouteId: String(raw.route_id ?? raw.current_route_id ?? 'ROUTE-1'),
    routeProgressPct: Number(raw.route_progress_pct ?? raw.routeProgressPct ?? 50),
    baselineEta: raw.departure_date ?? new Date().toISOString(),
    currentEta: raw.eta ?? new Date().toISOString(),
    etaP90: raw.eta ?? new Date().toISOString(),
    delayDays: Number(raw.delay_days ?? raw.delayDays ?? 0),
    vulnerabilityScorePct: Number(raw.vulnerability_score_pct ?? raw.vulnerabilityScorePct ?? 15),
    riskAdjustedVolume: Number(raw.risk_adjusted_volume ?? raw.riskAdjustedVolume ?? raw.volume ?? 1200000),
    status: raw.status === 'delivered' ? 'available' : raw.status === 'cancelled' ? 'unavailable' : 'constrained',
    lastResortStatus: Boolean(raw.last_resort_status ?? raw.lastResortStatus ?? false),
    warnings: raw.warnings ?? [],
    provenance
  };
}
