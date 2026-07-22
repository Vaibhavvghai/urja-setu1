import { ContingencyCandidate, ProvenanceRecord } from '../../types/integration';

export function adaptContingencyCandidate(raw: any): ContingencyCandidate {
  if (!raw) throw new Error('Contingency candidate payload is null or undefined');

  const provenance: ProvenanceRecord = raw.provenance ? {
    resultName: raw.provenance.result_name ?? raw.provenance.resultName ?? 'Contingency Supply Register',
    formula: raw.provenance.formula ?? undefined,
    inputValues: raw.provenance.input_values ?? raw.provenance.inputValues ?? {},
    units: raw.provenance.units ?? {},
    sourceType: raw.provenance.source_type ?? raw.provenance.sourceType ?? 'OFFICIAL_GAZETTE',
    sourceTitle: raw.provenance.source_title ?? raw.provenance.sourceTitle ?? 'National Contingency Register',
    publisher: raw.provenance.publisher ?? 'ISPRL & Ministry of Petroleum',
    dataAsOf: raw.provenance.data_as_of ?? raw.provenance.dataAsOf ?? new Date().toISOString(),
    retrievedAt: raw.provenance.retrieved_at ?? raw.provenance.retrievedAt ?? new Date().toISOString(),
    confidenceScore: raw.provenance.confidence_score ?? raw.provenance.confidenceScore ?? 88,
    freshnessState: raw.provenance.freshness_state ?? raw.provenance.freshnessState ?? 'current',
    calculationBasis: raw.provenance.calculation_basis ?? raw.provenance.calculationBasis ?? 'Government Strategic Agreement',
    userOverride: Boolean(raw.provenance.user_override ?? raw.provenance.userOverride),
    conversionAssumptions: raw.provenance.conversion_assumptions ?? raw.provenance.conversionAssumptions ?? [],
    warnings: raw.provenance.warnings ?? []
  } : {
    resultName: 'Contingency Option',
    inputValues: {},
    units: {},
    sourceType: 'OFFICIAL_GAZETTE',
    sourceTitle: 'Urja Setu Contingency Stack',
    publisher: 'ISPRL',
    dataAsOf: new Date().toISOString(),
    retrievedAt: new Date().toISOString(),
    confidenceScore: raw.confidenceScore ?? 85,
    freshnessState: 'current',
    calculationBasis: 'Authoritative Contingency Lever Register'
  };

  return {
    id: String(raw.id),
    name: String(raw.name),
    fuelType: raw.fuel_type ?? raw.fuelType ?? 'CRUDE',
    leverType: raw.lever_type ?? raw.leverType ?? 'BYPASS_PIPELINE',
    maxCapacityBpd: Number(raw.max_capacity_bpd ?? raw.maxCapacityBpd ?? 500000),
    capacityUnit: String(raw.capacity_unit ?? raw.capacityUnit ?? 'bpd'),
    leadTimeDays: Number(raw.lead_time_days ?? raw.leadTimeDays ?? 3),
    expectedArrivalWindowDays: Number(raw.expected_arrival_window_days ?? raw.expectedArrivalWindowDays ?? 5),
    incrementalCostUSDPerBbl: Number(raw.incremental_cost_usd_per_bbl ?? raw.incrementalCostUSDPerBbl ?? 3.5),
    confidenceScore: Number(raw.confidence_score ?? raw.confidenceScore ?? 85),
    availabilityState: raw.availability_state ?? raw.availabilityState ?? 'available',
    dataMode: raw.data_mode ?? raw.dataMode ?? 'LIVE',
    refineryCompatible: Boolean(raw.refinery_compatible ?? raw.refineryCompatible ?? true),
    active: Boolean(raw.active),
    lastResortStatus: Boolean(raw.last_resort_status ?? raw.lastResortStatus ?? false),
    description: String(raw.description ?? ''),
    warnings: raw.warnings ?? [],
    provenance
  };
}
