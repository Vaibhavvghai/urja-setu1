import { apiClient } from '../client';
import { DataHealthStatus } from '../../types/integration';

export async function fetchSystemHealth(): Promise<DataHealthStatus[]> {
  return apiClient<DataHealthStatus[]>('/api/health/system', {}, 'HEALTH_SERVICE');
}
