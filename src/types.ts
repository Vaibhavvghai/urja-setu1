export type NavigationTab =
  | 'landing'
  | 'routes'
  | 'rolling'
  | 'shadow'
  | 'contingency'
  | 'molecular'
  | 'news'
  | 'settings'
  | 'optimizer'
  | 'health';

export interface NewsItem {
  id: string;
  title: string;
  summary: string;
  category: 'Geopolitical' | 'Chokepoints' | 'AIS & Maritime' | 'Market & Pricing' | 'Policy & Sanctions';
  fuelType?: FuelType | 'ALL';
  source: string;
  timestamp: string;
  urgency: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'INFO';
  location?: string;
  relatedVesselId?: string;
  impactSummary: string;
  isPinned?: boolean;
}

export type FuelType = 'CRUDE' | 'LNG' | 'LPG';

export type ThreatLevel = 'LEVEL 1' | 'LEVEL 2' | 'LEVEL 3' | 'CRITICAL';

export interface Vessel {
  id: string;
  name: string;
  type: 'VLCC' | 'Suezmax' | 'Aframax' | 'LNG Carrier' | 'Q-Max' | 'Q-Flex' | 'VLGC' | 'LPG Tanker';
  fuelType: FuelType;
  origin: string;
  destination: string;
  cargoVolume: number; // Volume in fuel unit (Bbls for Crude, Mcm for LNG, MT for LPG)
  cargoVolumeUnit: string; // 'bbls' | 'Mcm' | 'MT'
  crudeGrade: string; // Grade / Mix / Specification
  status: 'IN TRANSIT' | 'REROUTING' | 'DARK' | 'INTERMITTENT' | 'ANCHORED' | 'DISCHARGING';
  aisStatus: 'AIS-ON' | 'DARK' | 'INTERMITTENT';
  lastPing: string;
  lat: number;
  lng: number;
  speedKnots: number;
  etaDays: number;
  primaryRoute: string;
  secondaryRoute?: string;
  splitRatio?: { primary: number; secondary: number };
  stealthMode: boolean;
  confidenceScore: number; // 0 - 100
  confidenceLabel: 'VERIFIED' | 'ESTIMATED' | 'SIMULATED' | 'LAST-RESORT';
  warnings?: string[];
}

export interface Chokepoint {
  id: string;
  name: string;
  location: string;
  status: 'OPEN' | 'CONGESTED' | 'DISRUPTED' | 'BLOCKED';
  dailyVolumeBpd: number; // Daily volume in bpd equivalent or fuel unit/day
  fuelVolumes?: Record<FuelType, { volume: number; unit: string }>;
  impactLevel: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  vesselsAffected: number;
  estimatedDelayDays: number;
}

export interface ContingencyLever {
  id: string;
  name: string;
  fuelType: FuelType;
  leverType: string;
  maxCapacityBpd: number; // Capacity per day
  capacityUnit: string;
  leadTimeDays: number;
  daysToArrival: number;
  incrementalCostPerBbl: number; // Cost delta per unit
  confidenceScore: number;
  verificationStatus: 'PUBLIC_REFERENCE' | 'ESTIMATED' | 'VERIFIED' | 'LAST_RESORT';
  refineryCompatible: boolean;
  active: boolean;
  description: string;
  riskWarning?: string;
}

export interface ProcessingFacility {
  id: string;
  name: string;
  fuelType: FuelType;
  facilityType: 'Refinery' | 'Regasification Terminal' | 'LPG Import Cavern & Bottling Plant';
  location: string;
  capacityPerDay: number;
  capacityUnit: string;
  specifications: string; // e.g. Sulfur/API for Crude, Cryogenic Temp/Pressure for LNG, Propane Ratio for LPG
  compatibleGrades: string[];
  maxSulfurPct?: number;
  minApiGravity?: number;
  maxApiGravity?: number;
}

// Deprecated alias for backwards compatibility
export type Refinery = ProcessingFacility;

export interface FuelGrade {
  id: string;
  fuelType: FuelType;
  name: string;
  originCountry: string;
  specSummary: string;
  type: string;
  apiGravity?: number;
  sulfurPct?: number;
}

export type CrudeGrade = FuelGrade;

export interface RerouteOption {
  id: string;
  fuelType?: FuelType;
  name: string;
  viaPorts: string[];
  deltaCostDollars: number;
  deltaDays: number;
  independenceScore: number; // %
  vulnerabilities: string[];
  recommended: boolean;
}
