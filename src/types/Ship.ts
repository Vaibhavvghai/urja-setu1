import { RouteStatus } from './Route';

export interface Ship {
  id: string;
  name: string;
  cargoType: string;
  cargoVolume: string;
  routeId: string;
  speedKnots: number;
  etaDays: number;
  confidencePct: number;
  routeStatus: RouteStatus;
  currentProgressPct: number; // 0.0 to 1.0 along route path
  vesselClass?: string;
  flag?: string;
  fuelType?: 'CRUDE' | 'LNG' | 'LPG';
}
