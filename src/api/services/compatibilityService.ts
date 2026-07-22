import { apiClient } from '../client';
import { adaptMolecularCompatibilityResult } from '../adapters/compatibilityAdapter';
import { MolecularCompatibilityResult } from '../../types/integration';

export async function fetchMolecularCompatibility(crudeGrade: string, targetRefinery: string): Promise<MolecularCompatibilityResult> {
  const query = new URLSearchParams({ crudeGrade, targetRefinery }).toString();
  const raw = await apiClient<any>(`/api/compatibility/matrix?${query}`, {}, 'COMPATIBILITY_SERVICE');
  return adaptMolecularCompatibilityResult(raw);
}
