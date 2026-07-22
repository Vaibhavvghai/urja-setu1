from datetime import date, datetime
from pydantic import BaseModel, Field, ConfigDict
from app.models import DataSource, ChokepointStatus, RouteCommodity, ShipmentStatus, TransponderStatus

class PortSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str
    unlocode: str = Field(..., min_length=5, max_length=5)
    country: str
    lat: float
    lon: float
    is_chokepoint_adjacent: bool
    data_source: DataSource

class ChokepointSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str
    lat: float
    lon: float
    status: ChokepointStatus
    severity_score: int = Field(..., ge=1, le=5)
    data_source: DataSource

class ChokepointUpdate(BaseModel):
    status: ChokepointStatus | None = None
    severity_score: int | None = Field(None, ge=1, le=5)

class RouteConfidenceSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    score: int | None = None
    basis: dict | None = None
    computed_at: datetime | None = None
    dark_fleet_alternative_confidence: int | None = None

class RouteSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    origin_port_id: int
    origin_port_name: str
    destination_port_id: int
    destination_port_name: str
    chokepoint_id: int | None
    distance_km: float
    transit_days: float
    commodity: RouteCommodity
    is_alternate_of: int | None
    data_source: DataSource
    confidence: RouteConfidenceSchema | None = None

class DrawdownPlanSchema(BaseModel):
    required_drawdown_rate: float
    suggested_drawdown_rate: float
    safety_floor_volume: float
    remaining_volume: float
    breached: bool
    warning: str | None = None

class RouteAlternateSchema(RouteSchema):
    extra_cost_estimate: float
    distance_diff_km: float
    transit_days_diff: float
    substitutable: bool
    note: str | None = None
    drawdown_plan: DrawdownPlanSchema | None = None

class ShipmentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    route_id: int
    vessel_id: int | None = None
    volume: float
    departure_date: date
    eta: date
    status: ShipmentStatus
    data_source: DataSource
    route: RouteSchema | None = None


class ShipmentCreate(BaseModel):
    route_id: int
    volume: float = Field(..., gt=0)
    departure_date: date
    eta: date
    status: ShipmentStatus = ShipmentStatus.SCHEDULED
    data_source: DataSource = DataSource.SIMULATED

class CommodityConstraintSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    commodity: RouteCommodity
    chokepoint_id: int
    dependency_pct: float = Field(..., ge=0.0, le=100.0)
    substitutable: bool
    data_source: DataSource

class StrategicReserveSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    facility_name: str
    capacity_mmt: float = Field(..., gt=0.0)
    target_days: int = Field(..., gt=0)
    data_source: DataSource

class VesselSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    imo_id: str = Field(..., min_length=7, max_length=7)
    name: str
    flag: str
    lat: float
    lon: float
    transponder_status: TransponderStatus
    data_source: DataSource

class AISGapSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    vessel_id: int
    gap_start: datetime
    gap_end: datetime | None
    last_lat: float
    last_lon: float
    reappear_lat: float | None
    reappear_lon: float | None
    data_source: DataSource

class ConfidenceScoreSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    shipment_id: int | None = None
    route_id: int | None = None
    vessel_id: int | None = None
    corridor_id: int | None = None
    score: float = Field(..., ge=0.0, le=100.0)
    basis: dict | str
    channel_type: str | None = None
    computed_at: datetime | None = None
    data_source: str

class ConfidenceScoreCreate(BaseModel):
    shipment_id: int | None = None
    route_id: int | None = None
    vessel_id: int | None = None
    score: float = Field(..., ge=0.0, le=100.0)
    basis: str
    data_source: DataSource = DataSource.SIMULATED

class CrisisCommoditySummary(BaseModel):
    commodity: RouteCommodity
    routes_count: int
    substitutable_count: int
    non_substitutable_count: int
    avg_extra_cost: float

class CrisisSummarySchema(BaseModel):
    chokepoint_id: int
    chokepoint_name: str
    total_shipments_affected: int
    commodities: list[CrisisCommoditySummary]
    note: str | None = None

class CommodityReserveSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    commodity: RouteCommodity
    total_capacity: float
    current_reserve_volume: float
    daily_consumption_rate: float
    days_of_cover: float
    status: str
    last_updated: date
    data_source: DataSource

class NewsEventCreate(BaseModel):
    raw_summary: str
    source_url: str

class NewsEventSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    raw_summary: str
    source_url: str
    detected_at: datetime

class SeveritySignalCreate(BaseModel):
    severity_score: int = Field(..., ge=1, le=5)
    status: ChokepointStatus
    news_event_id: int | None = None

class SeveritySignalSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    chokepoint_id: int
    news_event_id: int | None = None
    severity_score: int
    status: ChokepointStatus
    detected_at: datetime

class FlaggedVesselSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    imo_id: str
    flag: str
    transponder_status: str
    last_known_lat: float | None = None
    last_known_lon: float | None = None
    flag_reasons: list[str]

class SarObservationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    vessel_id: int | None = None
    pass_timestamp: datetime
    detected_vessel_count: int
    location_lat: float
    location_lon: float
    data_source: str

class DarkFleetSupplySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    corridor_id: int
    commodity: RouteCommodity
    estimated_volume: float
    confidence_score_id: int | None = None
    computed_at: datetime
    data_source: str

class RoutePairPolicyCreate(BaseModel):
    primary_route_id: int
    secondary_route_id: int
    commodity: RouteCommodity
    origin_port_id: int
    data_source: str

class RoutePairPolicySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    primary_route_id: int
    secondary_route_id: int
    commodity: RouteCommodity
    origin_port_id: int
    independence_score: int | None = None
    current_diversion_units: int
    cycles_since_last_increment: int
    ceiling_reached: bool
    status: str
    locked_at: datetime
    data_source: str

    primary_route_name: str | None = None
    secondary_route_name: str | None = None
    origin_port_name: str | None = None
    primary_route_total_cost: float | None = None
    secondary_route_total_cost: float | None = None
    incremental_cost: float | None = None
    marginal_cost: float | None = None
    marginal_expected_benefit: float | None = None
    cost_direction: str | None = None
    cost_per_floating_tonne: float | None = None
    cost_per_reserve_day: float | None = None
    recommend_ceiling: bool | None = None
    release_pattern: str | None = None
    bootstrap_epochs_remaining: int | None = None
    cycle_length_days: int | None = None

class DispatchCycleSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    route_pair_policy_id: int
    cycle_length_days: int | None = None
    release_pattern: str | None = None
    bootstrap_epochs_remaining: int | None = None
    computed_at: datetime | None = None
    data_source: str

class RollingReserveLedgerSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    route_pair_policy_id: int
    dispatch_date: date
    volume_primary: float
    volume_secondary: float
    cumulative_in_transit_secondary: float
    data_source: str

class PolicyReviewFlagCreate(BaseModel):
    route_pair_policy_id: int
    reason: str
    data_source: str = "simulated"

class PolicyReviewFlagUpdate(BaseModel):
    resolved: bool = True

class PolicyReviewFlagSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    route_pair_policy_id: int
    reason: str
    raised_at: datetime
    resolved: bool
    resolved_at: datetime | None = None
    data_source: str

class RollingReserveStatusSchema(BaseModel):
    policy_id: int
    commodity: RouteCommodity
    origin_port_id: int
    primary_route_id: int
    secondary_route_id: int
    current_diversion_units: int
    status: str
    cumulative_in_transit_secondary: float
    ceiling_reached: bool
    data_source: str

class CostBenefitBasisSchema(BaseModel):
    disruption_probability_per_day: float | None = None
    days_of_history_used: int | None = None
    extra_cost_estimate: float | None = None
    cycle_length_days: int | None = None
    reason: str | None = None

class CostBenefitResponseSchema(BaseModel):
    status: str
    marginal_cost: float | None = None
    marginal_expected_benefit: float | None = None
    recommend_ceiling: bool | None = None
    basis: CostBenefitBasisSchema

class RollingReserveCommodityResponseSchema(BaseModel):
    commodity: str
    total_floating_reserve: float
    policies: list[RollingReserveStatusSchema]

class ContractValidationResultSchema(BaseModel):
    valid: bool
    policy_id: int
    errors: list[str] = []
    warnings: list[str] = []
    details: dict = {}

class DaysOfCoverBasisSchema(BaseModel):
    daily_consumption: float | None = None
    volume_unit: str = "MMT"
    as_of_date: str | None = None
    source_method: str = "CommodityReserve.daily_consumption_rate"

class FloatingReserveDaysOfCoverResponseSchema(BaseModel):
    status: str
    commodity: str
    floating_reserve: float | None = None
    floating_reserve_days_of_cover: float | None = None
    basis: DaysOfCoverBasisSchema

class P2ValidationResultSchema(BaseModel):
    status: str
    policy_id: int
    errors: list[str] = []
    warnings: list[str] = []
    available_fields: list[str] = []
    missing_fields: list[str] = []

class AnnualizedCostSchema(BaseModel):
    status: str
    policy_id: int
    incremental_cost_per_dispatch: float | None = None
    secondary_dispatches_per_cycle: int | None = None
    cycle_length_days: int | None = None
    cycles_per_year: float | None = None
    annual_secondary_dispatches: float | None = None
    current_diversion_units: int | None = None
    annualized_incremental_cost: float | None = None
    cost_direction: str | None = None
    basis: dict = {}

class PolicyEconomicsSchema(BaseModel):
    status: str
    policy_id: int
    primary_route_total_cost: float
    secondary_route_total_cost: float
    incremental_cost: float
    estimated_saving: float | None = None
    cost_direction: str
    annualized_cost: AnnualizedCostSchema
    cost_per_floating_tonne: float | None = None
    cost_per_reserve_day: float | None = None
    break_even: dict = {}
    comparison_mode: str
    cost_benefit: dict = {}
    basis: dict = {}

class PhysicalReserveBenchmarkSchema(BaseModel):
    available: bool = False
    benchmark_name: str | None = None
    commodity: str | None = None
    facility_type: str | None = None
    capacity_mmt: float | None = None
    capital_cost_usd: float | None = None
    operating_cost_per_year_usd: float | None = None
    equivalent_capital_cost: float | None = None
    annualized_equivalent_capital_cost: float | None = None
    warnings: list[str] = []

class RollingReserveEconomicSummarySchema(BaseModel):
    status: str
    commodity: str
    floating_reserve_mmt: float
    floating_reserve_tonnes: float
    days_of_cover: float | None = None
    primary_route_cost: float
    secondary_route_cost: float
    incremental_cost_per_dispatch: float
    annualized_incremental_cost: float | None = None
    cost_per_floating_tonne: float | None = None
    cost_per_reserve_day: float | None = None
    physical_reserve_benchmark: PhysicalReserveBenchmarkSchema
    pitch_statement: str | None = None


class LinkedRouteSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    route_id: int
    origin_port_id: int
    destination_port_id: int
    origin_port_name: str
    destination_port_name: str
    commodity: str
    transit_days: float
    supply_confidence: int | float | None = None
    confidence_status: str = "unavailable"


class BypassPipelineResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lever_type: str = "bypass_pipeline"
    pipeline_id: int
    pipeline_code: str
    name: str
    origin_port_id: int | None = None
    dest_port_id: int | None = None
    origin_port_name: str | None = None
    dest_port_name: str | None = None
    max_capacity_bpd: float
    current_utilization_bpd: float
    remaining_capacity_bpd: float
    eligible_remaining_capacity_bpd: float = 0.0
    utilization_pct: float
    capacity_status: str
    availability_status: str = "available"
    transit_days_to_india: int
    linked_routes: list[LinkedRouteSchema] = []
    supply_confidence: int | float | None = None
    confidence_status: str = "unavailable"
    blocking_reasons: list[str] = []
    warnings: list[str] = []
    data_source: str
    source_note: str


class BypassCapacityEnvelopeSchema(BaseModel):
    lever_type: str = "bypass_pipeline"
    count: int
    total_max_capacity_bpd: float
    total_current_utilization_bpd: float
    total_remaining_capacity_bpd: float
    total_eligible_remaining_capacity_bpd: float = 0.0
    available_pipeline_count: int = 0
    constrained_pipeline_count: int = 0
    unavailable_pipeline_count: int = 0
    invalid_pipeline_count: int = 0
    pipelines: list[BypassPipelineResponseSchema]


class InTransitContingencySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lever_type: str = "intransit_shipment"
    contingency_id: int
    shipment_id: int
    origin_region: str | None = None
    commodity: str
    volume: float
    volume_unit: str = "MMT"
    eta: date
    hormuz_dependent: bool
    shipment_status: str
    route_id: int
    origin_port_id: int
    destination_port_id: int
    origin_port_name: str
    destination_port_name: str
    supply_confidence: int | float | None = None
    confidence_status: str = "unavailable"
    data_source: str
    source_note: str


class InTransitEnvelopeSchema(BaseModel):
    lever_type: str = "intransit_shipment"
    filters: dict = {}
    count: int
    total_volume: float
    volume_unit: str = "MMT"
    shipments: list[InTransitContingencySchema]


class SPRBufferResponseSchema(BaseModel):
    status: str = "ok"
    lever_type: str = "spr_buffer"
    as_of_date: date
    commodity: str | None = None
    reserve_days_cover: float
    daily_consumption_rate: float
    consumption_rate_unit: str = "MMT/day"
    implied_reserve_volume: float
    volume_unit: str = "MMT"
    data_source: str
    source_note: str
    reason: str | None = None


class BilateralArrangementResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lever_type: str = "bilateral_arrangement"
    arrangement_id: int
    id: int | None = None
    country: str
    agreement_type: str
    max_volume: float
    volume_unit: str = "MMT"
    activation_lead_time_days: int
    activation_precedent_available: bool = False
    activation_status: str = "not_evaluated"
    availability_status: str = "insufficient_data"
    blocking_reasons: list[str] = []
    warnings: list[str] = []
    data_source: str
    source_note: str
    pitch_statement: str | None = None
    limitations: list[str] = []
    policies: list[dict] = []


class BilateralEnvelopeSchema(BaseModel):
    lever_type: str = "bilateral_arrangement"
    count: int
    arrangements: list[BilateralArrangementResponseSchema]


class CandidateOriginSchema(BaseModel):
    port_id: int | None = None
    port_name: str | None = None
    country: str | None = None


class CandidateDestinationSchema(BaseModel):
    port_id: int | None = None
    port_name: str | None = None
    country: str | None = None


class MolecularCompatibilitySchema(BaseModel):
    commodity: str
    crude_grade: str | None = None
    api_gravity: float | None = None
    sulfur_content: float | None = None
    source_region: str | None = None
    available_volume: float
    volume_unit: str = "MMT"
    route_id: int | None = None
    eta: date | None = None
    supply_confidence: int | float | None = None
    compatibility_status: str = "insufficient_data"
    notes: str | None = None


class ContingencySupplyCandidateSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lever_id: str
    lever_type: str
    source_record_id: int
    route_id: int | None = None
    shipment_id: int | None = None
    commodity: str
    available_volume: float
    volume_unit: str
    original_volume: float | None = None
    original_volume_unit: str | None = None
    capacity_unit: str | None = None
    origin: CandidateOriginSchema = Field(default_factory=CandidateOriginSchema)
    destination: CandidateDestinationSchema = Field(default_factory=CandidateDestinationSchema)
    transit_days: float | None = None
    eta: date | None = None
    supply_confidence: int | float | None = None
    confidence_scale: str = "0-100"
    confidence_status: str = "unavailable"
    confidence_basis: dict | None = None
    confidence_source: str | None = None
    last_evaluated_at: datetime | None = None
    data_source: str
    source_note: str
    availability_status: str = "available"
    eligibility_status: str = "available"
    last_resort: bool = False
    blocking_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    data_completeness: str = "complete"
    data_freshness: str = "unknown"
    molecular_compatibility: MolecularCompatibilitySchema | None = None
    basis_details: dict = Field(default_factory=dict)


class ContingencySummarySchema(BaseModel):
    candidate_count: int
    verified_candidate_count: int
    partial_confidence_candidate_count: int
    unverified_candidate_count: int
    available_candidate_count: int
    constrained_candidate_count: int
    unavailable_candidate_count: int
    last_resort_candidate_count: int
    corridor_status: str
    warnings: list[str] = Field(default_factory=list)


class ContingencySupplyCandidatesEnvelopeSchema(BaseModel):
    count: int
    filters: dict = Field(default_factory=dict)
    summary: ContingencySummarySchema | None = None
    candidates: list[ContingencySupplyCandidateSchema]


class DataHealthIssueSchema(BaseModel):
    lever_type: str
    lever_id: str
    severity: str
    code: str
    message: str


class DataHealthResponseSchema(BaseModel):
    status: str
    checked_at: datetime
    summary: dict
    issues: list[DataHealthIssueSchema]


# --- RESERVE ADDR DRAWDOWN & PRICE STABILIZATION ADVISOR SCHEMAS ---

class SourceMetadataSchema(BaseModel):
    source_id: str
    publisher: str
    document_title: str
    publication_date: str
    data_as_of: str
    retrieved_at: str
    page_or_table: str
    source_type: str = "official"
    extracted_value: float | None = None
    unit: str
    extraction_method: str = "structured"
    confidence: float
    notes: list[str] = []

class ReserveOverrideSchema(BaseModel):
    enabled: bool = False
    value: float | None = None
    unit: str = "MMT"
    as_of_date: str | None = None
    reason: str | None = None

class ReserveSnapshotSchema(BaseModel):
    country: str = "India"
    commodity: str
    installed_capacity: float | None = None
    installed_capacity_unit: str = "MMT"
    reported_stock: float | None = None
    reported_stock_unit: str = "MMT"
    usable_stock: float | None = None
    usable_stock_unit: str = "MMT"
    fill_percentage: float | None = None
    as_of_date: str | None = None
    source_type: str  # official | manual | estimated | simulated | unavailable
    source_title: str
    source_publisher: str
    source_reference: str
    confidence: float | None = None
    freshness_status: str = "unknown"  # current | stale | unknown
    warnings: list[str] = []

class ReserveSnapshotEnvelopeSchema(BaseModel):
    authoritative_snapshot: ReserveSnapshotSchema
    effective_snapshot: ReserveSnapshotSchema
    override_applied: bool
    override_reason: str | None = None

class DemandProductSchema(BaseModel):
    product: str
    period_consumption: float
    period_unit: str = "MMT"
    period_days: int = 30
    daily_demand: float
    daily_unit: str = "MMT/day"
    source_id: str
    freshness_status: str = "current"

class DemandSnapshotSchema(BaseModel):
    country: str = "India"
    as_of_date: str
    products: list[DemandProductSchema]

class SectorDemandRequirementSchema(BaseModel):
    sector: str
    product: str
    estimated_daily_requirement: float
    unit: str = "MMT/day"
    minimum_service_level_pct: float
    criticality: str  # critical | high | medium | discretionary
    source_type: str  # official | estimated | manual
    source_id: str
    assumptions: list[str] = []

class DrawdownTimelineRowSchema(BaseModel):
    day: int
    opening_reserve: float
    incoming_supply: float
    protected_demand: float
    demand_reduction: float
    reserve_drawdown: float
    closing_reserve: float
    unmet_demand: float

class DrawdownScenarioResponseSchema(BaseModel):
    profile_name: str
    reserve_coverage_days: float | None = None
    remaining_gap: float
    timeline: list[DrawdownTimelineRowSchema]
    sector_allocations: list[SectorDemandRequirementSchema] = []

class ImportCostImpactSchema(BaseModel):
    incremental_cost_per_unit: float
    daily_incremental_import_cost: float
    disruption_period_incremental_cost: float
    annualized_cost: float | None = None
    currency: str = "USD"
    calculation_basis: str
    source_ids: list[str] = []
    warnings: list[str] = []

class PriceStabilizationScenarioSchema(BaseModel):
    scenario_name: str
    maximum_retail_increase_per_litre: float
    consumer_pass_through: float
    central_support: float
    state_support: float
    omc_absorption: float
    other_support: float
    unabsorbed_cost: float
    stabilization_requirement: float
    warnings: list[str] = []

class AIBriefingScenarioSchema(BaseModel):
    scenario_id: str
    title: str
    advantages: list[str]
    tradeoffs: list[str]
    protected_sectors: list[str]
    reserve_coverage_days: float | None = None
    estimated_fiscal_cost: float
    remaining_gap: float

class AIBriefingSchema(BaseModel):
    situation_summary: str
    reserve_assessment: str
    demand_assessment: str
    cost_assessment: str
    scenario_comparison: list[AIBriefingScenarioSchema]
    data_gaps: list[str]
    human_review_required: bool = True
    citations: list[str] = []

class ProvenanceInputSchema(BaseModel):
    name: str
    value: float | None = None
    unit: str
    origin: str  # official | manual | estimated | simulated | computed
    source_id: str

class ProvenanceSchema(BaseModel):
    result_name: str
    value: float | None = None
    unit: str
    formula: str
    inputs: list[ProvenanceInputSchema]
    assumptions: list[str] = []
    warnings: list[str] = []

class ReservePolicyAnalyzeRequestSchema(BaseModel):
    country: str = "India"
    commodity: str = "crude_oil"  # crude_oil | lng | lpg
    route_scenario_id: str | None = None  # Route ID or simulation identifier
    disruption_days: int = 30
    reserve_override: ReserveOverrideSchema | None = None
    policy_profiles: list[str] = Field(
        default_factory=lambda: [
            "essential_services_first",
            "balanced_stabilization",
            "maximum_market_stability"
        ]
    )
    maximum_retail_increase_per_litre: float = 2.0
    consumer_pass_through_pct: float = 25.0
    central_support_pct: float = 25.0
    state_support_pct: float = 20.0
    omc_absorption_pct: float = 15.0
    other_support_pct: float = 15.0

class ReservePolicyAnalyzeResponseSchema(BaseModel):
    reserve_snapshot: ReserveSnapshotEnvelopeSchema
    demand_snapshot: DemandSnapshotSchema
    route_cost_impact: ImportCostImpactSchema
    drawdown_scenarios: list[DrawdownScenarioResponseSchema]
    price_stabilization_scenarios: list[PriceStabilizationScenarioSchema]
    ai_briefing: AIBriefingSchema
    provenance: list[ProvenanceSchema]
    warnings: list[str] = []


# --- LIVE RESERVE CONTROL LOOP SCHEMAS ---

class VesselStateSchema(BaseModel):
    shipment_id: int | None = None
    vessel_id: int | None = None
    imo: str
    mmsi: str | None = None
    latitude: float
    longitude: float
    speed_knots: float
    course_degrees: float | None = None
    heading_degrees: float | None = None
    navigation_status: str | None = None
    reported_destination: str | None = None
    position_timestamp: str  # AIS position time
    received_at: str  # receipt time
    provider: str
    source_type: str  # live | cached | simulated
    position_age_minutes: float
    freshness_status: str  # current | delayed | stale | unknown
    warnings: list[str] = []

class VesselIdentityResolutionSchema(BaseModel):
    shipment_id: int
    imo: str | None = None
    mmsi: str | None = None
    provider_vessel_id: str | None = None
    match_status: str  # matched | partial | ambiguous | unmatched
    match_basis: str  # imo | mmsi | provider_id | manual_demo_mapping
    warnings: list[str] = []

class RouteProgressSchema(BaseModel):
    planned_route_id: int
    progress_pct: float
    distance_remaining_nm: float
    cross_track_distance_nm: float
    route_state: str  # on_route | minor_deviation | major_deviation | unknown
    next_chokepoint: str | None = None
    warnings: list[str] = []

class RerouteEvidenceSchema(BaseModel):
    signal: str
    value: float
    threshold: float
    duration_minutes: float

class RerouteDetectionSchema(BaseModel):
    reroute_state: str  # no_reroute_detected | possible_reroute | confirmed_by_route_system | insufficient_data
    evidence: list[RerouteEvidenceSchema] = []
    human_review_required: bool = True

class LiveETASchema(BaseModel):
    baseline_eta: str
    live_eta: str
    eta_p50: str
    eta_p90: str
    delay_hours: float
    arrival_status: str  # early | on_time | minor_delay | major_delay | unknown
    eta_confidence: float
    calculation_basis: list[str] = []
    warnings: list[str] = []

class RiskFactorSchema(BaseModel):
    factor: str
    contribution: float
    evidence: str

class ShipmentVulnerabilitySchema(BaseModel):
    minimum_vulnerability: float = 0.10
    dynamic_vulnerability: float
    effective_vulnerability: float
    risk_level: str  # normal | elevated | high | critical
    risk_factors: list[RiskFactorSchema] = []

class LiveReserveTimelineRowSchema(BaseModel):
    date: str
    opening_reserve: float
    protected_demand: float
    confirmed_inbound: float
    expected_inbound: float
    risk_adjusted_inbound: float
    planned_drawdown: float
    additional_drawdown: float
    closing_reserve: float
    unmet_demand: float
    confidence: float
    triggering_events: list[str] = []

class LiveReservePlanSchema(BaseModel):
    plan_id: str
    plan_version: int
    generated_at: str
    trigger_event: str
    previous_plan_id: str | None = None
    input_fingerprint: str
    changed: bool
    change_summary: list[str] = []
    timeline: list[LiveReserveTimelineRowSchema] = []

class ControlLoopAlertSchema(BaseModel):
    alert_id: str
    severity: str  # info | warning | critical
    type: str
    shipment_id: int | None = None
    vessel_id: int | None = None
    created_at: str
    message: str
    evidence: list[str] = []
    recommended_review: str
    acknowledged: bool = False

class LiveControlLoopHealthSchema(BaseModel):
    control_loop_status: str  # running | paused | degraded | stopped
    provider_status: str  # connected | disconnected | degraded | simulation
    last_message_at: str | None = None
    last_recalculation_at: str | None = None
    tracked_shipments: int
    fresh_positions: int
    stale_positions: int
    active_alerts: int
    current_plan_version: int

class LiveExplainResponseSchema(BaseModel):
    situation_summary: str
    change_since_previous_plan: str
    shipment_assessment: list[str] = []
    reserve_effect: str
    policy_options: list[str] = []
    data_gaps: list[str] = []
    human_review_required: bool = True
    citations: list[str] = []


# --- ADAPTIVE ROLLING-HORIZON RESERVE OPTIMIZER SCHEMAS ---

class OptimizationInputSchema(BaseModel):
    scenario_id: str = "default_crisis"
    generated_at: str
    horizon_days: int = 30
    products: list[str] = ["crude_oil", "diesel", "petrol", "ATF", "fuel_oil", "lpg"]
    current_reserves: dict[str, float]
    minimum_reserve_floors: dict[str, float]
    maximum_daily_drawdown: dict[str, float]
    daily_demand: dict[str, float]
    sector_requirements: list[dict] = []
    confirmed_inbound: list[dict] = []
    risk_adjusted_inbound: list[dict] = []
    contingency_supply: list[dict] = []
    policy_mode: str = "balanced"  # balanced | reserve_conservation | critical_services_first | market_stability | conservative_arrival | confirmed_supply_only
    planning_mode: str = "expected"  # expected (P50) | conservative (P90) | confirmed_only
    warnings: list[str] = []

class OptimizationDecisionVariablesSchema(BaseModel):
    reserve_drawdown: dict[str, float]
    protected_demand_served: dict[str, float]
    demand_reduction: dict[str, float]
    confirmed_supply_used: dict[str, float]
    risk_adjusted_supply_used: dict[str, float]
    contingency_supply_used: dict[str, float]
    unmet_demand: dict[str, float]
    closing_reserve: dict[str, float]

class OptimizationAdvisoryActionSchema(BaseModel):
    date: str
    reserve_drawdown: dict[str, float]
    demand_reduction: dict[str, float]
    additional_drawdown: dict[str, float]
    reduced_drawdown: dict[str, float] = {}
    human_approval_required: bool = True

class OptimizationTimelineRowSchema(BaseModel):
    date: str
    opening_reserve: float
    confirmed_inbound: float
    risk_adjusted_inbound: float
    contingency_supply: float
    protected_demand: float
    demand_reduction: float
    reserve_drawdown: float
    additional_drawdown: float
    reduced_drawdown: float = 0.0
    closing_reserve: float
    unmet_demand: float
    reserve_floor_breach: bool = False
    triggering_events: list[str] = []

class OptimizationInfeasibilitySchema(BaseModel):
    solver_status: str = "infeasible"
    infeasibility_reasons: list[str] = []
    minimum_unmet_demand: dict[str, float] = {}
    minimum_required_extra_supply: dict[str, float] = {}
    minimum_required_floor_relaxation: dict[str, float] = {}
    human_review_required: bool = True

class OptimizationDriverSchema(BaseModel):
    driver: str
    shipment_id: int | str | None = None
    previous_eta: str | None = None
    new_eta: str | None = None
    reserve_effect: float
    unit: str = "MMT"
    affected_dates: list[str] = []

class OptimizationExplanationSchema(BaseModel):
    situation_summary: str
    reason_for_change: str
    affected_shipments: list[str] = []
    protected_sectors: list[str] = []
    important_constraints: list[str] = []
    cost_consequences: str
    uncertainty_and_data_gaps: list[str] = []
    human_decisions_required: list[str] = []

class OptimizationResultSchema(BaseModel):
    plan_id: str
    plan_version: int
    scenario_id: str
    generated_at: str
    solver_status: str  # optimal | feasible | infeasible | solver_error
    optimization_profile: str
    horizon_days: int
    advisory_action: OptimizationAdvisoryActionSchema
    timeline: list[OptimizationTimelineRowSchema]
    objective_values: dict[str, float]
    constraint_status: dict[str, str]
    additional_drawdown_breakdown: dict[str, float] = {}
    approval_status: str = "pending"  # pending | approved | rejected
    infeasibility_analysis: OptimizationInfeasibilitySchema | None = None
    warnings: list[str] = []
    provenance: list[dict] = []

class ProfileComparisonResponseSchema(BaseModel):
    profiles: list[dict]
    comparison_summary: str

class FuelPriceOptimizationRequestSchema(BaseModel):
    commodity: str = Field("crude_oil", description="Fuel type: crude_oil, lng, lpg")
    disruption_duration_days: int = Field(30, ge=1, le=180)
    central_excise_cut_pct: float = Field(50.0, ge=0.0, le=100.0)
    state_vat_cut_pct: float = Field(40.0, ge=0.0, le=100.0)
    omc_margin_absorption_pct: float = Field(30.0, ge=0.0, le=100.0)
    stabilization_fund_buffer_pct: float = Field(25.0, ge=0.0, le=100.0)
    max_consumer_pass_through_pct: float = Field(20.0, ge=0.0, le=100.0)

class PriceTrajectoryPointSchema(BaseModel):
    day: int
    date_offset: str
    international_landed_price: float
    unmitigated_retail_price: float
    ai_stabilized_retail_price: float
    absorbed_price_per_unit: float

class FuelPriceOptimizationResponseSchema(BaseModel):
    commodity: str
    commodity_display_name: str
    unit: str
    retail_unit: str
    baseline_retail_price: float
    unmitigated_peak_retail_price: float
    ai_stabilized_peak_retail_price: float
    public_price_shield_pct: float
    total_government_revenue_sacrificed_crores: float
    central_tax_relief_crores: float
    state_tax_relief_crores: float
    omc_margin_absorption_crores: float
    stabilization_fund_usage_crores: float
    price_trajectory: list[PriceTrajectoryPointSchema]
    downstream_sector_impacts: dict[str, str]
    ai_policy_recommendation: str
    generated_at: str








