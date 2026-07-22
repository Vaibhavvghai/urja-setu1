import { apiClient } from '../client';
import { adaptRouteCandidate } from '../adapters/routeAdapter';
import { RouteCandidate, Chokepoint, Port } from '../../types/integration';

export async function fetchRouteCandidates(): Promise<RouteCandidate[]> {
  const rawList = await apiClient<any[]>('/api/routes/candidates', {}, 'ROUTE_SERVICE');
  return rawList.map(adaptRouteCandidate);
}

export async function fetchChokepoints(): Promise<Chokepoint[]> {
  return apiClient<Chokepoint[]>('/api/chokepoints', {}, 'ROUTE_SERVICE');
}

export async function fetchPorts(): Promise<Port[]> {
  return apiClient<Port[]>('/api/ports', {}, 'ROUTE_SERVICE');
}
