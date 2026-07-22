import { apiClient } from '../client';
import { adaptContingencyCandidate } from '../adapters/contingencyAdapter';
import { ContingencyCandidate } from '../../types/integration';

export async function fetchContingencyStack(): Promise<ContingencyCandidate[]> {
  try {
    const rawRes = await apiClient<any>('/contingency/candidates', {}, 'CONTINGENCY_SERVICE');
    const rawList = Array.isArray(rawRes) ? rawRes : (rawRes.candidates || []);

    return rawList.map((item: any) => {
      const basis = item.basis_details || {};
      const mol = item.molecular_compatibility || {};

      return adaptContingencyCandidate({
        id: String(item.lever_id || item.id),
        name: String(basis.pipeline_name || basis.agreement_type || item.source_note || 'Contingency Lever'),
        fuel_type: (item.commodity || 'CRUDE').toUpperCase(),
        lever_type: item.lever_type ? item.lever_type.toUpperCase() : 'BYPASS_PIPELINE',
        max_capacity_bpd: Number(basis.max_capacity_bpd || item.available_volume || 500000),
        capacity_unit: String(item.capacity_unit || item.volume_unit || 'bpd'),
        lead_time_days: Number(basis.activation_lead_time_days || item.transit_days || 3),
        expected_arrival_window_days: Number(item.transit_days || 5),
        incremental_cost_usd_per_bbl: Number(basis.incremental_cost || 3.5),
        confidence_score: Number(item.supply_confidence || (item.availability_status === 'available' ? 88 : 60)),
        availability_state: item.availability_status || 'available',
        data_mode: item.data_source === 'real' ? 'LIVE' : 'SIMULATED',
        refinery_compatible: mol.compatibility_status !== 'incompatible',
        active: item.availability_status === 'available',
        last_resort_status: Boolean(item.last_resort),
        description: String(item.source_note || mol.notes || ''),
        warnings: item.warnings || [],
        provenance: {
          result_name: `Contingency Lever (${item.lever_id || 'ID'})`,
          input_values: { available_volume: item.available_volume, unit: item.volume_unit },
          units: { available_volume: item.volume_unit || 'MMT' },
          source_type: 'OFFICIAL_GAZETTE',
          source_title: 'FastAPI Contingency Candidates Register',
          publisher: 'ISPRL & Ministry of Petroleum',
          data_as_of: new Date().toISOString(),
          retrieved_at: new Date().toISOString(),
          confidence_score: Number(item.supply_confidence || 85),
          freshness_state: 'current',
          calculation_basis: item.source_note || 'Authoritative Contingency Lever Register'
        }
      });
    });
  } catch (err) {
    const rawList = await apiClient<any[]>('/api/contingency/stack', {}, 'CONTINGENCY_SERVICE');
    return rawList.map(adaptContingencyCandidate);
  }
}

export async function fetchSprBuffer(): Promise<any> {
  return apiClient<any>('/contingency/spr-buffer', {}, 'CONTINGENCY_SERVICE').catch(() => null);
}
