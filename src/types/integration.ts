export type AvailabilityState = 
  | 'available' 
  | 'constrained' 
  | 'unavailable' 
  | 'insufficient_data' 
  | 'invalid_data' 
  | 'last_resort_only';

export type FreshnessState = 
  | 'current' 
  | 'delayed' 
  | 'stale' 
  | 'unknown';

export type DataMode = 
  | 'LIVE' 
  | 'CACHED' 
  | 'STALE' 
  | 'SIMULATED' 
  | 'USER SCENARIO';

export type SolverStatus = 
  | 'optimal' 
  | 'feasible' 
  | 'infeasible' 
  | 'solver_error' 
  | 'running' 
  | 'paused' 
  | 'degraded' 
  | 'stopped';

export type HumanReviewStatus = 
  | 'review_required' 
  | 'pending_review' 
  | 'reviewed' 
  | 'rejected';

export type FuelType = 'CRUDE' | 'LNG' | 'LPG';

export type ThreatLevel = 'LEVEL 1' | 'LEVEL 2' | 'LEVEL 3' | 'CRITICAL';

export interface ProvenanceRecord {
  resultName: string;
  formula?: string;
  inputValues: Record<string, number | string>;
  units: Record<string, string>;
  sourceType: 'API_FEED' | 'ESTIMATED_MODEL' | 'TELEMETRY' | 'OFFICIAL_GAZETTE' | 'USER_OVERRIDE';
  sourceTitle: string;
  publisher: string;
  dataAsOf: string;
  retrievedAt: string;
  confidenceScore: number;
  freshnessState: FreshnessState;
  calculationBasis: string;
  userOverride?: boolean;
  conversionAssumptions?: string[];
  warnings?: string[];
}

export interface CrisisStatus {
  id: string;
  title: string;
  chokepointId: string;
  chokepointName: string;
  status: AvailabilityState;
  threatLevel: ThreatLevel;
  activeSince: string;
  estimatedDurationDays: number;
  usableReserveDays: number;
  riskAdjustedReserveDays: number;
  exposureGapDays: number;
  affectedVolumeBpd: number;
  affectedVolumeUnit: string;
  summary: string;
  dataMode: DataMode;
  lastUpdated: string;
  provenance: ProvenanceRecord;
}

export interface Chokepoint {
  id: string;
  name: string;
  location: string;
  coordinates: [number, number];
  status: AvailabilityState;
  dailyVolumeBpd: number;
  fuelVolumes: Record<FuelType, { volume: number; unit: string }>;
  vesselsAffected: number;
  estimatedDelayDays: number;
  provenance: ProvenanceRecord;
}

export interface Port {
  id: string;
  name: string;
  country: string;
  coordinates: [number, number];
  portType: 'EXPORT' | 'IMPORT' | 'TRANSIT';
  maxDraftMeters: number;
  status: AvailabilityState;
  capacityBpd: number;
  provenance: ProvenanceRecord;
}

export interface RouteCandidate {
  id: string;
  name: string;
  originPortId: string;
  originPortName: string;
  destinationPortId: string;
  destinationPortName: string;
  viaWaypoints: Array<[number, number]>;
  viaPorts: string[];
  transitDays: number;
  distanceNauticalMiles: number;
  status: AvailabilityState;
  selected: boolean;
  chokepointRisk: string[];
  baselineCostDollarsPerBbl: number;
  reroutedCostDollarsPerBbl: number;
  incrementalCostDollarsPerBbl: number;
  structuralIndependenceScorePct: number;
  operationalFeasibilityScorePct: number;
  confidenceScore: number;
  provenance: ProvenanceRecord;
  warnings: string[];
  rejectionReasons?: string[];
  selectionExplanationBackend?: string;
}

export interface Shipment {
  id: string;
  vesselName: string;
  vesselType: 'VLCC' | 'Suezmax' | 'Aframax' | 'LNG Carrier' | 'Q-Max' | 'Q-Flex' | 'VLGC' | 'LPG Tanker';
  fuelType: FuelType;
  originPort: string;
  destinationPort: string;
  cargoVolume: number;
  cargoVolumeUnit: string;
  crudeGrade: string;
  currentLat: number;
  currentLng: number;
  positionTimestamp: string;
  freshnessState: FreshnessState;
  dataMode: DataMode;
  aisStatus: 'AIS-ON' | 'DARK' | 'INTERMITTENT';
  speedKnots: number;
  currentRouteId: string;
  routeProgressPct: number;
  baselineEta: string;
  currentEta: string;
  etaP90: string;
  delayDays: number;
  vulnerabilityScorePct: number;
  riskAdjustedVolume: number;
  status: AvailabilityState;
  lastResortStatus: boolean;
  warnings?: string[];
  provenance: ProvenanceRecord;
}

export interface ReserveSnapshot {
  usablePhysicalMbbl: number;
  floatingReserveMbbl: number;
  usableReserveDays: number;
  riskAdjustedReserveDays: number;
  reserveFloorDays: number;
  lastUpdated: string;
  dataMode: DataMode;
  provenance: ProvenanceRecord;
}

export interface ReserveOptimizerAdvisoryAction {
  id: string;
  type: 'DRAWDOWN_INCREASE' | 'DRAWDOWN_DECREASE' | 'ROUTE_DIVERT' | 'BYPASS_ACTIVATE' | 'LAST_RESORT_PROMPT';
  recommendedDrawdownBpd: number;
  incrementalDrawdownBpd: number;
  unit: string;
  targetSector: string;
  reason: string;
  humanApprovalRequired: boolean;
  reviewStatus: HumanReviewStatus;
  confidenceScore: number;
  provenance: ProvenanceRecord;
}

export interface ReserveTimelineRow {
  dayIndex: number;
  dateStr: string;
  openingReserveMbbl: number;
  confirmedInboundMbbl: number;
  riskAdjustedInboundMbbl: number;
  contingencySupplyMbbl: number;
  protectedDemandMbbl: number;
  demandReductionMbbl: number;
  reserveDrawdownMbbl: number;
  additionalDrawdownMbbl: number;
  closingReserveMbbl: number;
  reserveFloorMarginDays: number;
  unmetDemandMbbl: number;
}

export interface SectorDemandStatus {
  sector: 'POWER' | 'FERTILIZER' | 'TRANSPORT' | 'REFINING' | 'STRATEGIC_RESERVE';
  criticality: 'CRITICAL' | 'HIGH' | 'MEDIUM';
  baselineRequirementBpd: number;
  minimumServiceTargetBpd: number;
  servedDemandBpd: number;
  demandReductionBpd: number;
  unmetDemandBpd: number;
  protectionStatus: AvailabilityState;
}

export interface ReserveOptimizerPlan {
  planVersion: string;
  generatedAt: string;
  controlLoopStatus: 'ACTIVE' | 'PAUSED' | 'DEGRADED';
  solverStatus: SolverStatus;
  optimizationProfile: 'MAXIMUM_RESERVE_PROTECTION' | 'BALANCED_STABILIZATION' | 'MINIMUM_COST';
  triggerEvent: string;
  usableReserveMbbl: number;
  reserveFloorMbbl: number;
  maxDailyDrawdownMbbl: number;
  todaysOptimizedDrawdownMbbl: number;
  todaysAdditionalDrawdownMbbl: number;
  todaysReducedDrawdownMbbl: number;
  currentProtectedDemandBpd: number;
  unmetDemandBpd: number;
  advisoryActions: ReserveOptimizerAdvisoryAction[];
  sectors: SectorDemandStatus[];
  timeline: ReserveTimelineRow[];
  bindingConstraints: string[];
  objectivePriorities: string[];
  delayImpactSummary: string;
  vulnerabilityImpactSummary: string;
  estimatedCostImpactUSD: number;
  aiExplanation?: string;
  provenance: ProvenanceRecord;
}

export interface ContingencyCandidate {
  id: string;
  name: string;
  fuelType: FuelType;
  leverType: 'BYPASS_PIPELINE' | 'BILATERAL_SWAP' | 'FLOATING_STORAGE' | 'SPR_DRAWDOWN' | 'SHADOW_FLEET_LAST_RESORT';
  maxCapacityBpd: number;
  capacityUnit: string;
  leadTimeDays: number;
  expectedArrivalWindowDays: number;
  incrementalCostUSDPerBbl: number;
  confidenceScore: number;
  availabilityState: AvailabilityState;
  dataMode: DataMode;
  refineryCompatible: boolean;
  active: boolean;
  lastResortStatus: boolean;
  description: string;
  warnings?: string[];
  provenance: ProvenanceRecord;
}

export interface ShadowFleetCandidate {
  id: string;
  vesselName: string;
  imoNumber: string;
  flagState: string;
  cargoVolumeMbbl: number;
  aisVisibilityState: 'ACTIVE_TRANSPONDER' | 'INTERMITTENT' | 'SUSPENDED_AIS' | 'GHOST';
  verificationStatus: 'PUBLIC_TELEMETRY' | 'SATELLITE_VERIFIED' | 'UNVERIFIED_THIRD_PARTY' | 'HIGH_RISK';
  confidenceScore: number;
  lastResortStatus: boolean;
  complianceFlags: string[];
  provenance: ProvenanceRecord;
}

export interface MolecularCompatibilityResult {
  crudeGrade: string;
  apiGravity: number;
  sulfurPct: number;
  targetRefineryName: string;
  compatibleStatus: 'COMPATIBLE' | 'BLEND_REQUIRED' | 'HIGH_SULFUR_WARNING' | 'INCOMPATIBLE';
  recommendedBlendRatio?: string;
  acceptedVolumeBpd: number;
  rejectedVolumeBpd: number;
  constraints: string[];
  rejectionReasons?: string[];
  confidenceScore: number;
  provenance: ProvenanceRecord;
}

export interface IntelligenceSignal {
  id: string;
  title: string;
  summary: string;
  category: 'Geopolitical' | 'Chokepoints' | 'AIS & Maritime' | 'Market & Pricing' | 'Policy & Sanctions';
  source: string;
  timestamp: string;
  urgency: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'INFO';
  location?: string;
  impactSummary: string;
  aiExplanation?: string;
  provenance: ProvenanceRecord;
}

export interface DataHealthStatus {
  component: string;
  status: 'HEALTHY' | 'DEGRADED' | 'UNAVAILABLE';
  latencyMs: number;
  lastSuccessfulSync: string;
  staleRecordCount: number;
  activeAlerts: number;
}

export interface StreamingEvent {
  eventId: string;
  eventType: 
    | 'vessel_position_updated'
    | 'shipment_eta_updated'
    | 'shipment_risk_updated'
    | 'provider_status_changed'
    | 'optimizer_started'
    | 'optimizer_completed'
    | 'optimizer_no_change'
    | 'optimizer_infeasible'
    | 'reserve_plan_updated'
    | 'additional_drawdown_changed'
    | 'reserve_floor_warning'
    | 'critical_demand_warning'
    | 'alert_created';
  timestamp: string;
  payload: Record<string, any>;
}

export interface DownstreamSectorImpacts {
  householdTransportInflationAvoidedPct: number;
  publicTransportFareHikePreventedPct: number;
  agricultureDieselPumpCostSubsidyCrores: number;
  freightLogisticsSurchargeMitigatedPct: number;
}

export interface TrajectoryTimelinePoint {
  dayIndex: number;
  dateStr: string;
  internationalLandedPrice: number;
  unmitigatedRetailPrice: number;
  aiStabilizedRetailPrice: number;
}

export interface FuelPriceOptimizationResult {
  commodity: string;
  commodityDisplayName: string;
  unit: string;
  retailUnit: string;
  baselineRetailPrice: number;
  unmitigatedPeakRetailPrice: number;
  aiStabilizedPeakRetailPrice: number;
  publicPriceShieldPct: number;
  totalGovernmentRevenueSacrificedCrores: number;
  centralTaxReliefCrores: number;
  stateVatReliefCrores: number;
  omcMarginAbsorptionCrores: number;
  stabilizationFundBufferCrores: number;
  downstreamSectorImpacts: DownstreamSectorImpacts;
  aiPolicyRecommendation: string;
  trajectoryTimeline: TrajectoryTimelinePoint[];
}
