import { IntelligenceSignal, ProvenanceRecord } from '../../types/integration';

export function adaptP3Alert(raw: any): IntelligenceSignal {
  if (!raw) throw new Error('P3 alert payload is null or undefined');

  const severity = Number(raw.severity ?? 3);
  const urgency: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'INFO' = 
    severity >= 5 ? 'CRITICAL' : severity >= 4 ? 'HIGH' : severity >= 3 ? 'MEDIUM' : 'INFO';

  const chokepointsStr = Array.isArray(raw.chokepoints) ? raw.chokepoints.join(', ') : (raw.chokepoints || 'Global Maritime Route');
  const eventTypesStr = Array.isArray(raw.event_types) ? raw.event_types.join(' / ').toUpperCase() : 'ALERT';

  const provenance: ProvenanceRecord = {
    resultName: `P3 News Intelligence Alert #${raw.event_id || 'LIVE'}`,
    inputValues: { severity, commodity: raw.commodity_affected || 'crude', shadow_fleet_signal: String(Boolean(raw.shadow_fleet_signal)) },
    units: { severity: 'scale 1-5' },
    sourceType: 'API_FEED',
    sourceTitle: 'P3 LLM News-Intelligence Ingestion Pipeline',
    publisher: 'P3 News Ingestion Service',
    dataAsOf: raw.published_at || new Date().toISOString(),
    retrievedAt: new Date().toISOString(),
    confidenceScore: Math.min(100, 60 + severity * 8),
    freshnessState: 'current',
    calculationBasis: 'LLM Severity Classification & Geopolitical Ingestion',
    warnings: raw.shadow_fleet_signal ? ['Shadow Fleet Signal Flagged by P3 Model'] : []
  };

  return {
    id: `ALERT-P3-${raw.event_id || Date.now()}`,
    title: `[${eventTypesStr}] ${chokepointsStr}`,
    summary: String(raw.summary || 'Live geopolitical news event ingested from P3 pipeline.'),
    category: 'Geopolitical',
    source: 'P3 News-Intelligence Pipeline (Live)',
    timestamp: raw.published_at || new Date().toISOString(),
    urgency,
    location: chokepointsStr,
    impactSummary: `Commodity Affected: ${String(raw.commodity_affected || 'crude').toUpperCase()}${raw.shadow_fleet_signal ? ' • Shadow Fleet Risk Detected' : ''}${raw.lever_signal ? ' • Contingency Lever Recommended' : ''}`,
    provenance
  };
}

export function adaptIntelligenceSignal(raw: any): IntelligenceSignal {
  if (!raw) throw new Error('Intelligence signal payload is null or undefined');

  if (raw.event_id !== undefined || raw.published_at !== undefined) {
    return adaptP3Alert(raw);
  }

  const provenance: ProvenanceRecord = raw.provenance ? {
    resultName: raw.provenance.result_name ?? raw.provenance.resultName ?? 'Intelligence & Telemetry Signal',
    formula: raw.provenance.formula ?? undefined,
    inputValues: raw.provenance.input_values ?? raw.provenance.inputValues ?? {},
    units: raw.provenance.units ?? {},
    sourceType: raw.provenance.source_type ?? raw.provenance.sourceType ?? 'API_FEED',
    sourceTitle: raw.provenance.source_title ?? raw.provenance.sourceTitle ?? 'Global Maritime Wire',
    publisher: raw.provenance.publisher ?? 'Energy Information Administration',
    dataAsOf: raw.provenance.data_as_of ?? raw.provenance.dataAsOf ?? new Date().toISOString(),
    retrievedAt: raw.provenance.retrieved_at ?? raw.provenance.retrievedAt ?? new Date().toISOString(),
    confidenceScore: raw.provenance.confidence_score ?? raw.provenance.confidenceScore ?? 91,
    freshnessState: raw.provenance.freshness_state ?? raw.provenance.freshnessState ?? 'current',
    calculationBasis: raw.provenance.calculation_basis ?? raw.provenance.calculationBasis ?? 'OSINT & Telemetry Aggregation',
    userOverride: Boolean(raw.provenance.user_override ?? raw.provenance.userOverride),
    conversionAssumptions: raw.provenance.conversion_assumptions ?? raw.provenance.conversionAssumptions ?? [],
    warnings: raw.provenance.warnings ?? []
  } : {
    resultName: 'Intelligence Feed',
    inputValues: {},
    units: {},
    sourceType: 'API_FEED',
    sourceTitle: 'Maritime Wire',
    publisher: 'MoPNG Wire',
    dataAsOf: new Date().toISOString(),
    retrievedAt: new Date().toISOString(),
    confidenceScore: 90,
    freshnessState: 'current',
    calculationBasis: 'News & Telemetry Feed'
  };

  return {
    id: String(raw.id || `SIG-${Date.now()}`),
    title: String(raw.title || 'Maritime Intelligence Signal'),
    summary: String(raw.summary || ''),
    category: raw.category ?? 'Geopolitical',
    source: String(raw.source ?? 'Urja Setu Intelligence Feed'),
    timestamp: raw.timestamp ?? new Date().toISOString(),
    urgency: raw.urgency ?? 'MEDIUM',
    location: raw.location ?? undefined,
    impactSummary: String(raw.impact_summary ?? raw.impactSummary ?? 'Monitored for energy security impacts.'),
    aiExplanation: raw.ai_explanation ?? raw.aiExplanation ?? undefined,
    provenance
  };
}
