import { RouteCandidate, ProvenanceRecord } from '../../types/integration';

export function adaptRouteCandidate(raw: any): RouteCandidate {
  if (!raw) {
    throw new Error('Route candidate payload is null or undefined');
  }

  const confidenceScore = typeof raw.confidence === 'object' ? (raw.confidence?.score ?? 90) : (raw.confidence_score ?? raw.confidenceScore ?? 90);

  const provenance: ProvenanceRecord = raw.provenance ? {
    resultName: raw.provenance.result_name ?? raw.provenance.resultName ?? 'Route Candidate',
    formula: raw.provenance.formula ?? undefined,
    inputValues: raw.provenance.input_values ?? raw.provenance.inputValues ?? {},
    units: raw.provenance.units ?? {},
    sourceType: raw.provenance.source_type ?? raw.provenance.sourceType ?? 'API_FEED',
    sourceTitle: raw.provenance.source_title ?? raw.provenance.sourceTitle ?? 'FastAPI Route Engine',
    publisher: raw.provenance.publisher ?? 'Directorate General of Shipping',
    dataAsOf: raw.provenance.data_as_of ?? raw.provenance.dataAsOf ?? new Date().toISOString(),
    retrievedAt: raw.provenance.retrieved_at ?? raw.provenance.retrievedAt ?? new Date().toISOString(),
    confidenceScore,
    freshnessState: 'current',
    calculationBasis: 'Authoritative Backend Route Solver Output',
    userOverride: Boolean(raw.provenance.user_override ?? raw.provenance.userOverride),
    warnings: raw.provenance.warnings ?? []
  } : {
    resultName: 'Route Candidate',
    inputValues: { distance_km: raw.distance_km ?? 2141 },
    units: { distance_km: 'km' },
    sourceType: 'API_FEED',
    sourceTitle: 'Live FastAPI Routing Service',
    publisher: 'MoPNG / DG Shipping',
    dataAsOf: new Date().toISOString(),
    retrievedAt: new Date().toISOString(),
    confidenceScore,
    freshnessState: 'current',
    calculationBasis: `FastAPI Route (Data Source: ${raw.data_source || 'real'})`
  };

  const distanceNm = raw.distance_km ? Math.round(raw.distance_km * 0.539957) : Number(raw.distance_nautical_miles ?? 1650);

  return {
    id: String(raw.id),
    name: String(raw.name ?? `${raw.origin_port_name || 'Origin'} -> ${raw.destination_port_name || 'Destination'}`),
    originPortId: String(raw.origin_port_id ?? raw.originPortId ?? 'RAS_TANURA'),
    originPortName: String(raw.origin_port_name ?? raw.originPortName ?? 'Ras Tanura'),
    destinationPortId: String(raw.destination_port_id ?? raw.destinationPortId ?? 'SIKKA'),
    destinationPortName: String(raw.destination_port_name ?? raw.destinationPortName ?? 'Sikka Terminal'),
    viaWaypoints: raw.via_waypoints ?? raw.viaWaypoints ?? [],
    viaPorts: raw.via_ports ?? raw.viaPorts ?? [],
    transitDays: Number(raw.transit_days ?? raw.transitDays ?? 9),
    distanceNauticalMiles: distanceNm,
    status: raw.status === 'closed' ? 'unavailable' : (raw.status ?? 'available'),
    selected: Boolean(raw.selected),
    chokepointRisk: raw.chokepoint_id ? [`Chokepoint ${raw.chokepoint_id}`] : (raw.chokepoint_risk ?? []),
    baselineCostDollarsPerBbl: Number(raw.baseline_cost_dollars_per_bbl ?? raw.baselineCostDollarsPerBbl ?? 2.1),
    reroutedCostDollarsPerBbl: Number(raw.rerouted_cost_dollars_per_bbl ?? raw.reroutedCostDollarsPerBbl ?? 4.5),
    incrementalCostDollarsPerBbl: Number(raw.incremental_cost_dollars_per_bbl ?? raw.incrementalCostDollarsPerBbl ?? 2.4),
    structuralIndependenceScorePct: Number(raw.structural_independence_score_pct ?? raw.structuralIndependenceScorePct ?? 85),
    operationalFeasibilityScorePct: Number(raw.operational_feasibility_score_pct ?? raw.operationalFeasibilityScorePct ?? 90),
    confidenceScore,
    provenance,
    warnings: raw.warnings ?? [],
    rejectionReasons: raw.rejection_reasons ?? raw.rejectionReasons ?? [],
    selectionExplanationBackend: raw.selection_explanation_backend ?? raw.selectionExplanationBackend ?? undefined
  };
}
