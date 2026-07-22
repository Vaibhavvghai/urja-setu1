export type ChokepointStatus = 'OPEN' | 'CONGESTED' | 'DISRUPTED' | 'BLOCKED';

export interface Chokepoint {
  id: string;
  name: string;
  lat: number;
  lng: number;
  status: ChokepointStatus;
  severityColor: string; // e.g. '#22c55e', '#f97316', '#ef4444'
  dailyVolumeBpd: number;
  impactLevel: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  vesselsAffected?: number;
  description?: string;
  alternateBypass?: string;
}
