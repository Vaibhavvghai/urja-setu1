import { apiClient } from '../client';
import { adaptShadowFleetCandidate } from '../adapters/shadowFleetAdapter';
import { ShadowFleetCandidate } from '../../types/integration';

export async function fetchShadowFleetCandidates(): Promise<ShadowFleetCandidate[]> {
  try {
    const rawList = await apiClient<any[]>('/vessels/flagged', {}, 'SHADOW_FLEET_SERVICE');
    const confScores = await apiClient<any[]>('/confidence-scores', {}, 'SHADOW_FLEET_SERVICE').catch(() => []);

    return rawList.map(item => {
      const confObj = confScores.find(c => c.vessel_id === item.id) || {};
      return adaptShadowFleetCandidate({
        id: String(item.id),
        vessel_name: item.name || `Shadow Tanker (IMO ${item.imo_id})`,
        imo_number: `IMO ${item.imo_id}`,
        flag_state: item.flag || 'Unregistered',
        cargo_volume_mbbl: 1.8,
        ais_visibility_state: item.transponder_status === 'dark' ? 'GHOST' : 'INTERMITTENT',
        verification_status: 'HIGH_RISK',
        confidence_score: confObj.score ?? 35,
        last_resort_status: true,
        compliance_flags: item.flag_reasons || ['Dark transponder window', 'High risk flag state'],
        provenance: {
          result_name: `Shadow Fleet Intelligence (#${item.id})`,
          input_values: { imo: item.imo_id, transponder: item.transponder_status },
          units: {},
          source_type: 'TELEMETRY',
          source_title: 'FastAPI Dark Fleet Registry & SAR Radar Feed',
          publisher: 'Maritime Intelligence Unit',
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: confObj.score ?? 35,
          freshness_state: 'delayed',
          calculation_basis: confObj.basis || 'SAR Satellite & Transponder Anomaly Corroboration'
        }
      });
    });
  } catch (err) {
    const rawList = await apiClient<any[]>('/api/shadow-fleet/candidates', {}, 'SHADOW_FLEET_SERVICE');
    return rawList.map(adaptShadowFleetCandidate);
  }
}

export async function fetchConfidenceScores(): Promise<any[]> {
  return apiClient<any[]>('/confidence-scores', {}, 'SHADOW_FLEET_SERVICE').catch(() => []);
}

export async function fetchSarObservations(): Promise<any[]> {
  return apiClient<any[]>('/sar-observations', {}, 'SHADOW_FLEET_SERVICE').catch(() => []);
}
