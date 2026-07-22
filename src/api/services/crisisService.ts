import { apiClient } from '../client';
import { adaptCrisisStatus } from '../adapters/crisisAdapter';
import { CrisisStatus } from '../../types/integration';

export async function fetchCrisisStatus(): Promise<CrisisStatus> {
  try {
    const summaryList = await apiClient<any[]>('/crisis-summary', {}, 'CRISIS_SERVICE');
    const summary = summaryList[0] || {};
    const daysCoverObj = await apiClient<any>('/reserves/crude/days-of-cover', {}, 'CRISIS_SERVICE');

    return adaptCrisisStatus({
      id: `CRISIS-CHOKEPOINT-${summary.chokepoint_id || 1}`,
      title: `${summary.chokepoint_name || 'Strait of Hormuz'} Disruption Assessment`,
      chokepoint_id: String(summary.chokepoint_id || 1),
      chokepoint_name: summary.chokepoint_name || 'Strait of Hormuz',
      status: 'constrained',
      threat_level: 'CRITICAL',
      usable_reserve_days: Math.round(daysCoverObj.days_of_cover || 42),
      risk_adjusted_reserve_days: Math.round((daysCoverObj.days_of_cover || 42) * 0.85),
      exposure_gap_days: Math.max(0, 40 - Math.round(daysCoverObj.days_of_cover || 42)),
      affected_volume_bpd: summary.total_shipments_affected ? summary.total_shipments_affected * 800000 : 2500000,
      summary: `Active disruption affecting ${summary.total_shipments_affected || 3} inbound shipments across Persian Gulf chokepoints.`
    });
  } catch (err) {
    // Fallback to internal endpoint
    const raw = await apiClient<any>('/api/crisis/status', {}, 'CRISIS_SERVICE');
    return adaptCrisisStatus(raw);
  }
}

export async function fetchAlternateRoutes(routeId = 1): Promise<any[]> {
  try {
    return await apiClient<any[]>(`/routes/${routeId}/alternates`, {}, 'CRISIS_SERVICE');
  } catch (err) {
    return [];
  }
}

export async function toggleChokepointSeverity(chokepointId = 1, severityScore = 5, status = 'closed'): Promise<any> {
  return apiClient<any>(
    `/chokepoints/${chokepointId}/severity-signal`,
    {
      method: 'POST',
      body: JSON.stringify({ severity_score: severityScore, status }),
    },
    'CRISIS_SERVICE'
  );
}

export async function fetchAiCrisisAnalysis(params: {
  chokepoint: string;
  reserveDays: number;
  activeLevers: string[];
  crudeType: string;
  targetRefinery: string;
}): Promise<{ analysis: string; confidenceScore: number; source: string }> {
  return apiClient<{ analysis: string; confidenceScore: number; source: string }>(
    '/api/crisis-analysis',
    {
      method: 'POST',
      body: JSON.stringify(params),
    },
    'AI_CRISIS_INTELLIGENCE'
  );
}
