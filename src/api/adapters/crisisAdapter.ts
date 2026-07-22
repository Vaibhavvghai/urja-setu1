import { CrisisStatus, ProvenanceRecord } from '../../types/integration';

export function adaptCrisisStatus(raw: any): CrisisStatus {
  if (!raw) {
    throw new Error('Crisis status payload is null or undefined');
  }

  const provenance: ProvenanceRecord = raw.provenance ? {
    resultName: raw.provenance.result_name ?? raw.provenance.resultName ?? 'Crisis Assessment',
    formula: raw.provenance.formula ?? undefined,
    inputValues: raw.provenance.input_values ?? raw.provenance.inputValues ?? {},
    units: raw.provenance.units ?? {},
    sourceType: raw.provenance.source_type ?? raw.provenance.sourceType ?? 'ESTIMATED_MODEL',
    sourceTitle: raw.provenance.source_title ?? raw.provenance.sourceTitle ?? 'Crisis Assessment Engine',
    publisher: raw.provenance.publisher ?? 'National Energy Command',
    dataAsOf: raw.provenance.data_as_of ?? raw.provenance.dataAsOf ?? new Date().toISOString(),
    retrievedAt: raw.provenance.retrieved_at ?? raw.provenance.retrievedAt ?? new Date().toISOString(),
    confidenceScore: raw.provenance.confidence_score ?? raw.provenance.confidenceScore ?? raw.confidenceScore ?? 85,
    freshnessState: raw.provenance.freshness_state ?? raw.provenance.freshnessState ?? 'current',
    calculationBasis: raw.provenance.calculation_basis ?? raw.provenance.calculationBasis ?? 'Authoritative Backend Risk Model',
    userOverride: Boolean(raw.provenance.user_override ?? raw.provenance.userOverride),
    conversionAssumptions: raw.provenance.conversion_assumptions ?? raw.provenance.conversionAssumptions ?? [],
    warnings: raw.provenance.warnings ?? []
  } : {
    resultName: 'Crisis Assessment',
    inputValues: {},
    units: {},
    sourceType: 'ESTIMATED_MODEL',
    sourceTitle: 'Urja Setu Crisis Engine',
    publisher: 'Ministry of Petroleum & Natural Gas',
    dataAsOf: new Date().toISOString(),
    retrievedAt: new Date().toISOString(),
    confidenceScore: raw.confidence_score ?? raw.confidenceScore ?? 90,
    freshnessState: 'current',
    calculationBasis: 'Authoritative Backend Snapshot'
  };

  return {
    id: String(raw.id ?? 'CRISIS-001'),
    title: String(raw.title ?? 'Chokepoint Disruption Assessment'),
    chokepointId: String(raw.chokepoint_id ?? raw.chokepointId ?? 'HORMUZ'),
    chokepointName: String(raw.chokepoint_name ?? raw.chokepointName ?? 'Strait of Hormuz'),
    status: raw.status ?? 'constrained',
    threatLevel: raw.threat_level ?? raw.threatLevel ?? 'LEVEL 2',
    activeSince: raw.active_since ?? raw.activeSince ?? new Date().toISOString(),
    estimatedDurationDays: Number(raw.estimated_duration_days ?? raw.estimatedDurationDays ?? 30),
    usableReserveDays: Number(raw.usable_reserve_days ?? raw.usableReserveDays ?? 42),
    riskAdjustedReserveDays: Number(raw.risk_adjusted_reserve_days ?? raw.riskAdjustedReserveDays ?? 35),
    exposureGapDays: Number(raw.exposure_gap_days ?? raw.exposureGapDays ?? 5),
    affectedVolumeBpd: Number(raw.affected_volume_bpd ?? raw.affectedVolumeBpd ?? 2500000),
    affectedVolumeUnit: String(raw.affected_volume_unit ?? raw.affectedVolumeUnit ?? 'bpd'),
    summary: String(raw.summary ?? 'Monitoring maritime threat levels and strategic reserve buffers.'),
    dataMode: raw.data_mode ?? raw.dataMode ?? 'SIMULATED',
    lastUpdated: raw.last_updated ?? raw.lastUpdated ?? new Date().toISOString(),
    provenance
  };
}
