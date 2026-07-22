import { apiClient } from '../client';
import { adaptReserveSnapshot } from '../adapters/reserveAdapter';
import { ReserveSnapshot } from '../../types/integration';

export async function fetchReserveSnapshot(): Promise<ReserveSnapshot> {
  const raw = await apiClient<any>('/api/reserve/snapshot', {}, 'RESERVE_SERVICE');
  return adaptReserveSnapshot(raw);
}
