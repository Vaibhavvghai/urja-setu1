import { ShadowFleetCandidate, ProvenanceRecord } from '../../types/integration';

export function adaptShadowFleetCandidate(raw: any): ShadowFleetCandidate {
  if (!raw) throw new Error('Shadow fleet candidate payload is null or undefined');

  const provenance: ProvenanceRecord = raw.provenance ? {
    resultName: raw.provenance.result_name ?? raw.provenance.resultName ?? 'Low-Visibility Supply Inspection',
    formula: raw.provenance.formula ?? undefined,
    inputValues: raw.provenance.input_values ?? raw.provenance.inputValues ?? {},
    units: raw.provenance.units ?? {},
    sourceType: raw.provenance.source_type ?? raw.provenance.sourceType ?? 'TELEMETRY',
    sourceTitle: raw.provenance.source_title ?? raw.provenance.sourceTitle ?? 'Satellite Radar & AIS Anomaly Tracker',
    publisher: raw.provenance.publisher ?? 'Maritime Intelligence Unit',
    dataAsOf: raw.provenance.data_as_of ?? raw.provenance.dataAsOf ?? new Date().toISOString(),
    retrievedAt: raw.provenance.retrieved_at ?? raw.provenance.retrievedAt ?? new Date().toISOString(),
    confidenceScore: raw.provenance.confidence_score ?? raw.provenance.confidenceScore ?? 72,
    freshnessState: raw.provenance.freshness_state ?? raw.provenance.freshnessState ?? 'delayed',
    calculationBasis: raw.provenance.calculation_basis ?? raw.provenance.calculationBasis ?? 'SAR Satellite Radar Detection',
    userOverride: Boolean(raw.provenance.user_override ?? raw.provenance.userOverride),
    conversionAssumptions: raw.provenance.conversion_assumptions ?? raw.provenance.conversionAssumptions ?? [],
    warnings: raw.provenance.warnings ?? ['AIS Transponder Suspended', 'Last-Resort Candidate Only']
  } : {
    resultName: 'Low-Visibility Telemetry',
    inputValues: {},
    units: {},
    sourceType: 'TELEMETRY',
    sourceTitle: 'Satellite Radar Feed',
    publisher: 'Maritime Intelligence Center',
    dataAsOf: new Date().toISOString(),
    retrievedAt: new Date().toISOString(),
    confidenceScore: 70,
    freshnessState: 'delayed',
    calculationBasis: 'Satellite Synthetic Aperture Radar'
  };

  return {
    id: String(raw.id),
    vesselName: String(raw.vessel_name ?? raw.vesselName ?? raw.name ?? 'Unverified Tanker'),
    imoNumber: String(raw.imo_number ?? raw.imoNumber ?? 'IMO 9000000'),
    flagState: String(raw.flag_state ?? raw.flagState ?? 'Unknown'),
    cargoVolumeMbbl: Number(raw.cargo_volume_mbbl ?? raw.cargoVolumeMbbl ?? 1.9),
    aisVisibilityState: raw.ais_visibility_state ?? raw.aisVisibilityState ?? 'INTERMITTENT',
    verificationStatus: raw.verification_status ?? raw.verificationStatus ?? 'UNVERIFIED_THIRD_PARTY',
    confidenceScore: Number(raw.confidence_score ?? raw.confidenceScore ?? 70),
    lastResortStatus: Boolean(raw.last_resort_status ?? raw.lastResortStatus ?? true),
    complianceFlags: raw.compliance_flags ?? raw.complianceFlags ?? ['High-risk flag state', 'Dark transponder window detected'],
    provenance
  };
}
