export interface Port {
  id: string;
  name: string;
  country: string;
  lat: number;
  lng: number;
  role: 'IMPORT' | 'EXPORT' | 'TRANSIT';
  currentTraffic: number; // Number of active vessels in vicinity
  linkedRoutes: string[];
  incomingCargo: string;
  outgoingCargo: string;
  strategicImportance?: string;
  storageCapacityMbbls?: number;
}
