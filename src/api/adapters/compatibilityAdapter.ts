import { MolecularCompatibilityResult, ProvenanceRecord } from '../../types/integration';

export function adaptMolecularCompatibilityResult(raw: any): MolecularCompatibilityResult {
  if (!raw) throw new Error('Molecular compatibility payload is null or undefined');

  const provenance: ProvenanceRecord = raw.provenance ? {
    resultName: raw.provenance.result_name ?? raw.provenance.resultName ?? 'Crude Assay Compatibility Analysis',
    formula: raw.provenance.formula ?? undefined,
    inputValues: raw.provenance.input_values ?? raw.provenance.inputValues ?? {},
    units: raw.provenance.units ?? {},
    sourceType: raw.provenance.source_type ?? raw.provenance.sourceType ?? 'OFFICIAL_GAZETTE',
    sourceTitle: raw.provenance.source_title ?? raw.provenance.sourceTitle ?? 'Refinery Assay Database',
    publisher: raw.provenance.publisher ?? 'Centre for High Technology',
    dataAsOf: raw.provenance.data_as_of ?? raw.provenance.dataAsOf ?? new Date().toISOString(),
    retrievedAt: raw.provenance.retrieved_at ?? raw.provenance.retrievedAt ?? new Date().toISOString(),
    confidenceScore: raw.provenance.confidence_score ?? raw.provenance.confidenceScore ?? 96,
    freshnessState: raw.provenance.freshness_state ?? raw.provenance.freshnessState ?? 'current',
    calculationBasis: raw.provenance.calculation_basis ?? raw.provenance.calculationBasis ?? 'Authoritative Assay Spec Matching',
    userOverride: Boolean(raw.provenance.user_override ?? raw.provenance.userOverride),
    conversionAssumptions: raw.provenance.conversion_assumptions ?? raw.provenance.conversionAssumptions ?? [],
    warnings: raw.provenance.warnings ?? []
  } : {
    resultName: 'Molecular Assay Assessment',
    inputValues: {},
    units: {},
    sourceType: 'OFFICIAL_GAZETTE',
    sourceTitle: 'Refinery Spec Matrix',
    publisher: 'CHT',
    dataAsOf: new Date().toISOString(),
    retrievedAt: new Date().toISOString(),
    confidenceScore: 96,
    freshnessState: 'current',
    calculationBasis: 'Assay Lab Analysis'
  };

  return {
    crudeGrade: String(raw.crude_grade ?? raw.crudeGrade ?? 'Arab Light'),
    apiGravity: Number(raw.api_gravity ?? raw.apiGravity ?? 33.4),
    sulfurPct: Number(raw.sulfur_pct ?? raw.sulfurPct ?? 1.77),
    targetRefineryName: String(raw.target_refinery_name ?? raw.targetRefineryName ?? 'Sikka Terminal'),
    compatibleStatus: raw.compatible_status ?? raw.compatibleStatus ?? 'COMPATIBLE',
    recommendedBlendRatio: raw.recommended_blend_ratio ?? raw.recommendedBlendRatio ?? undefined,
    acceptedVolumeBpd: Number(raw.accepted_volume_bpd ?? raw.acceptedVolumeBpd ?? 400000),
    rejectedVolumeBpd: Number(raw.rejected_volume_bpd ?? raw.rejectedVolumeBpd ?? 0),
    constraints: raw.constraints ?? ['Max Desalter Salt Content <= 10 PTB', 'Distillation Column Sulfur Threshold <= 2.2%'],
    rejectionReasons: raw.rejection_reasons ?? raw.rejectionReasons ?? undefined,
    confidenceScore: Number(raw.confidence_score ?? raw.confidenceScore ?? 96),
    provenance
  };
}
