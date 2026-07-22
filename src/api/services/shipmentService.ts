import { apiClient } from '../client';
import { adaptShipment } from '../adapters/shipmentAdapter';
import { Shipment } from '../../types/integration';

export async function fetchShipments(): Promise<Shipment[]> {
  const rawList = await apiClient<any[]>('/api/vessels/positions', {}, 'SHIPMENT_SERVICE');
  return rawList.map(adaptShipment);
}
