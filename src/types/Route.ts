export type RouteStatus = 'NORMAL' | 'CONTINGENCY' | 'BLOCKED' | 'LOW_CONFIDENCE' | 'LAST_RESORT';

export interface Route {
  id: string;
  name: string;
  origin: string;
  destination: string;
  coordinates: [number, number][]; // Array of [lng, lat] coordinates
  distanceNm: number; // Nautical Miles
  transitDays: number;
  currentEtaDays: number;
  capacityBpd: number; // Barrels per day equivalent
  currentUtilizationPct: number;
  remainingCapacityBpd: number;
  confidencePct: number;
  source: string;
  status: RouteStatus;
  warnings?: string[];
  fuelType?: 'CRUDE' | 'LNG' | 'LPG';
  viaChokepoints?: string[];
  alternativeFor?: string;
  isBypassRoute?: boolean;
}
