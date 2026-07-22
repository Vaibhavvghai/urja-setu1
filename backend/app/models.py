from enum import Enum
import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, Date, DateTime, Text, TypeDecorator, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import relationship, backref, validates
from app.database import Base

class EnumValue(TypeDecorator):
    impl = String
    cache_ok = True
    
    def __init__(self, enum_class, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.enum_class = enum_class
        
    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, Enum):
            return value.value
        return str(value)
        
    def process_result_value(self, value, dialect):
        if value is None:
            return None
        try:
            return self.enum_class(value)
        except ValueError:
            for member in self.enum_class:
                if member.name == value or member.value == value:
                    return member
            raise ValueError(f"Invalid value {value} for Enum {self.enum_class}")

SQLEnum = EnumValue

class DataSource(str, Enum):
    REAL = "real"
    ESTIMATED = "estimated"
    SIMULATED = "simulated"

class ChokepointStatus(str, Enum):
    OPEN = "open"
    RESTRICTED = "restricted"
    CLOSED = "closed"

class RouteCommodity(str, Enum):
    CRUDE = "crude"
    LNG = "lng"
    LPG = "lpg"

class ShipmentStatus(str, Enum):
    SCHEDULED = "scheduled"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

class Port(Base):
    __tablename__ = "ports"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    unlocode = Column(String(5), unique=True, index=True, nullable=False)
    country = Column(String, nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    is_chokepoint_adjacent = Column(Boolean, default=False, nullable=False)
    data_source = Column(SQLEnum(DataSource), nullable=False)

class Chokepoint(Base):
    __tablename__ = "chokepoints"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    status = Column(SQLEnum(ChokepointStatus), nullable=False)
    severity_score = Column(Integer, nullable=False)  # 1 to 5
    data_source = Column(SQLEnum(DataSource), nullable=False)

class Route(Base):
    __tablename__ = "routes"
    
    id = Column(Integer, primary_key=True, index=True)
    origin_port_id = Column(Integer, ForeignKey("ports.id"), nullable=False)
    destination_port_id = Column(Integer, ForeignKey("ports.id"), nullable=False)
    chokepoint_id = Column(Integer, ForeignKey("chokepoints.id"), nullable=True)
    distance_km = Column(Float, nullable=False)
    transit_days = Column(Float, nullable=False)
    commodity = Column(SQLEnum(RouteCommodity), nullable=False)
    is_alternate_of = Column(Integer, ForeignKey("routes.id"), nullable=True)
    data_source = Column(SQLEnum(DataSource), nullable=False)
    
    # Relationships
    origin_port = relationship("Port", foreign_keys=[origin_port_id])
    destination_port = relationship("Port", foreign_keys=[destination_port_id])
    chokepoint = relationship("Chokepoint")
    
    # Self-referencing relationship for alternate routes
    alternates = relationship(
        "Route",
        backref=backref("original_route", remote_side=[id]),
        foreign_keys=[is_alternate_of]
    )

    @property
    def origin_port_name(self) -> str:
        return self.origin_port.name if self.origin_port else ""

    @property
    def destination_port_name(self) -> str:
        return self.destination_port.name if self.destination_port else ""


class Shipment(Base):
    __tablename__ = "shipments"
    
    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    vessel_id = Column(Integer, ForeignKey("vessels.id"), nullable=True)
    volume = Column(Float, nullable=False)
    departure_date = Column(Date, nullable=False)
    eta = Column(Date, nullable=False)
    status = Column(SQLEnum(ShipmentStatus), nullable=False)
    data_source = Column(SQLEnum(DataSource), nullable=False)
    
    route = relationship("Route")
    vessel = relationship("Vessel")

class CommodityConstraint(Base):
    __tablename__ = "commodity_constraints"
    
    id = Column(Integer, primary_key=True, index=True)
    commodity = Column(SQLEnum(RouteCommodity), nullable=False)
    chokepoint_id = Column(Integer, ForeignKey("chokepoints.id"), nullable=False)
    dependency_pct = Column(Float, nullable=False)
    substitutable = Column(Boolean, nullable=False)
    data_source = Column(SQLEnum(DataSource), nullable=False)
    
    chokepoint = relationship("Chokepoint")

class StrategicReserve(Base):
    __tablename__ = "strategic_reserves"
    
    id = Column(Integer, primary_key=True, index=True)
    facility_name = Column(String, unique=True, nullable=False)
    capacity_mmt = Column(Float, nullable=False)
    target_days = Column(Integer, nullable=False)
    data_source = Column(SQLEnum(DataSource), nullable=False)

class TransponderStatus(str, Enum):
    ON = "on"
    OFF = "off"
    ACTIVE = "active"
    DARK = "dark"
    INTERMITTENT = "intermittent"

class Vessel(Base):
    __tablename__ = "vessels"
    
    id = Column(Integer, primary_key=True, index=True)
    imo_id = Column(String(7), unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    flag = Column(String, nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    transponder_status = Column(String, nullable=False)
    data_source = Column(String, nullable=False)
    
    # New columns for Shadow Fleet
    last_known_lat = Column(Float, nullable=True)
    last_known_lon = Column(Float, nullable=True)

class AISGap(Base):
    __tablename__ = "ais_gaps"
    
    id = Column(Integer, primary_key=True, index=True)
    vessel_id = Column(Integer, ForeignKey("vessels.id"), nullable=False)
    gap_start = Column(DateTime, nullable=False)
    gap_end = Column(DateTime, nullable=True)
    last_lat = Column(Float, nullable=False)
    last_lon = Column(Float, nullable=False)
    reappear_lat = Column(Float, nullable=True)
    reappear_lon = Column(Float, nullable=True)
    data_source = Column(String, nullable=False)
    
    # New columns for Shadow Fleet
    last_position_lat = Column(Float, nullable=True)
    last_position_lon = Column(Float, nullable=True)
    reappear_position_lat = Column(Float, nullable=True)
    reappear_position_lon = Column(Float, nullable=True)
    
    vessel = relationship("Vessel")
    
    @validates("gap_start", "gap_end")
    def validate_dates(self, key, value):
        if key == "gap_start":
            if self.gap_end is not None and value >= self.gap_end:
                raise ValueError("gap_start must be before gap_end")
        elif key == "gap_end":
            if value is not None and self.gap_start is not None and value <= self.gap_start:
                raise ValueError("gap_end must be after gap_start")
        return value

class ConfidenceScore(Base):
    __tablename__ = "confidence_scores"
    
    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id"), nullable=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=True)
    vessel_id = Column(Integer, ForeignKey("vessels.id"), nullable=True)
    score = Column(Float, nullable=False)
    basis = Column(String, nullable=False)
    data_source = Column(String, nullable=False)
    
    # New columns for Shadow Fleet
    corridor_id = Column(Integer, ForeignKey("corridors.id"), nullable=True)
    channel_type = Column(String, nullable=True)
    computed_at = Column(DateTime, nullable=True, default=datetime.datetime.utcnow)
    
    shipment = relationship("Shipment")
    route = relationship("Route")
    vessel = relationship("Vessel")
    corridor = relationship("Corridor")
    
    @validates("score")
    def validate_score(self, key, value):
        if value is not None:
            if value < 0 or value > 100:
                raise ValueError("score must be between 0 and 100 inclusive")
        return value

class CommodityReserve(Base):
    __tablename__ = "commodity_reserves"
    
    id = Column(Integer, primary_key=True, index=True)
    commodity = Column(SQLEnum(RouteCommodity), unique=True, nullable=False)
    total_capacity = Column(Float, nullable=False)
    current_reserve_volume = Column(Float, nullable=False)
    daily_consumption_rate = Column(Float, nullable=False)
    last_updated = Column(Date, nullable=False)
    data_source = Column(SQLEnum(DataSource), nullable=False)

class NewsEvent(Base):
    __tablename__ = "news_events"
    
    id = Column(Integer, primary_key=True, index=True)
    raw_summary = Column(String, nullable=False)
    source_url = Column(String, nullable=False)
    detected_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

class SeveritySignal(Base):
    __tablename__ = "severity_signals"
    
    id = Column(Integer, primary_key=True, index=True)
    chokepoint_id = Column(Integer, ForeignKey("chokepoints.id"), nullable=False)
    news_event_id = Column(Integer, ForeignKey("news_events.id"), nullable=True)
    severity_score = Column(Integer, nullable=False)
    status = Column(SQLEnum(ChokepointStatus), nullable=False)
    detected_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    
    chokepoint = relationship("Chokepoint")
    news_event = relationship("NewsEvent")

class Corridor(Base):
    __tablename__ = "corridors"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    corridor_type = Column(String, nullable=False)
    data_source = Column(String, nullable=False)

class CorridorChokepoint(Base):
    __tablename__ = "corridor_chokepoints"
    
    id = Column(Integer, primary_key=True, index=True)
    corridor_id = Column(Integer, ForeignKey("corridors.id"), nullable=False)
    chokepoint_id = Column(Integer, ForeignKey("chokepoints.id"), nullable=False)
    sequence_order = Column(Integer, nullable=False)
    data_source = Column(String, nullable=False)
    
    __table_args__ = (
        UniqueConstraint('corridor_id', 'chokepoint_id', name='_corridor_chokepoint_uc'),
    )
    
    corridor = relationship("Corridor")
    chokepoint = relationship("Chokepoint")

class SarObservation(Base):
    __tablename__ = "sar_observations"
    
    id = Column(Integer, primary_key=True, index=True)
    vessel_id = Column(Integer, ForeignKey("vessels.id"), nullable=True)
    pass_timestamp = Column(DateTime, nullable=False)
    detected_vessel_count = Column(Integer, nullable=False)
    location_lat = Column(Float, nullable=False)
    location_lon = Column(Float, nullable=False)
    data_source = Column(String, nullable=False)
    
    vessel = relationship("Vessel")

class CorridorRiskTransit(Base):
    __tablename__ = "corridor_risk_transits"
    
    id = Column(Integer, primary_key=True, index=True)
    vessel_id = Column(Integer, ForeignKey("vessels.id"), nullable=False)
    corridor_id = Column(Integer, ForeignKey("corridors.id"), nullable=False)
    ais_gap_id = Column(Integer, ForeignKey("ais_gaps.id"), nullable=True)
    chokepoint_status_at_entry = Column(String, nullable=False)
    entry_timestamp = Column(DateTime, nullable=False)
    entry_lat = Column(Float, nullable=False)
    entry_lon = Column(Float, nullable=False)
    exit_timestamp = Column(DateTime, nullable=True)
    exit_lat = Column(Float, nullable=True)
    exit_lon = Column(Float, nullable=True)
    zone_status = Column(String, nullable=False)
    data_source = Column(String, nullable=False)
    
    vessel = relationship("Vessel")
    corridor = relationship("Corridor")
    ais_gap = relationship("AISGap")
    
    @validates("entry_timestamp", "exit_timestamp")
    def validate_dates(self, key, value):
        if key == "entry_timestamp":
            if self.exit_timestamp is not None and value >= self.exit_timestamp:
                raise ValueError("entry_timestamp must be before exit_timestamp")
        elif key == "exit_timestamp":
            if value is not None and self.entry_timestamp is not None and value <= self.entry_timestamp:
                raise ValueError("exit_timestamp must be after entry_timestamp")
        return value

class DarkFleetSupply(Base):
    __tablename__ = "dark_fleet_supply"
    
    id = Column(Integer, primary_key=True, index=True)
    corridor_id = Column(Integer, ForeignKey("corridors.id"), nullable=False)
    commodity = Column(String, nullable=False)
    estimated_volume = Column(Float, nullable=False)
    confidence_score_id = Column(Integer, ForeignKey("confidence_scores.id"), nullable=True)
    computed_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    data_source = Column(String, nullable=False)
    
    corridor = relationship("Corridor")
    confidence_score = relationship("ConfidenceScore")


class RoutePairPolicy(Base):
    __tablename__ = "route_pair_policy"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    primary_route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    secondary_route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    commodity = Column(String, nullable=False)
    origin_port_id = Column(Integer, ForeignKey("ports.id"), nullable=False)
    independence_score = Column(Integer, nullable=True)
    current_diversion_units = Column(Integer, nullable=False, default=1)
    cycles_since_last_increment = Column(Integer, nullable=False, default=0)
    ceiling_reached = Column(Boolean, nullable=False, default=False)
    status = Column(String, nullable=False, default="bootstrapping")
    locked_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    data_source = Column(String, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "primary_route_id", "secondary_route_id", "commodity", "origin_port_id",
            name="uq_route_pair_policy"
        ),
    )

    primary_route = relationship("Route", foreign_keys=[primary_route_id])
    secondary_route = relationship("Route", foreign_keys=[secondary_route_id])
    origin_port = relationship("Port", foreign_keys=[origin_port_id])
    cycles = relationship("DispatchCycle", back_populates="policy", cascade="all, delete-orphan")
    ledger_entries = relationship("RollingReserveLedger", back_populates="policy", cascade="all, delete-orphan")
    flags = relationship("PolicyReviewFlag", back_populates="policy", cascade="all, delete-orphan")


class DispatchCycle(Base):
    __tablename__ = "dispatch_cycles"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    route_pair_policy_id = Column(Integer, ForeignKey("route_pair_policy.id"), nullable=False)
    cycle_length_days = Column(Integer, nullable=True)
    release_pattern = Column(Text, nullable=True)
    bootstrap_epochs_remaining = Column(Integer, nullable=True)
    computed_at = Column(DateTime, nullable=True)
    data_source = Column(String, nullable=False)

    policy = relationship("RoutePairPolicy", back_populates="cycles")


class RollingReserveLedger(Base):
    __tablename__ = "rolling_reserve_ledger"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    route_pair_policy_id = Column(Integer, ForeignKey("route_pair_policy.id"), nullable=False)
    dispatch_date = Column(Date, nullable=False)
    # Stored in Float MMT (million metric tonnes), matching Shipment and StrategicReserve volume convention
    volume_primary = Column(Float, nullable=False)
    volume_secondary = Column(Float, nullable=False)
    cumulative_in_transit_secondary = Column(Float, nullable=False)
    data_source = Column(String, nullable=False)

    policy = relationship("RoutePairPolicy", back_populates="ledger_entries")


class PolicyReviewFlag(Base):
    __tablename__ = "policy_review_flags"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    route_pair_policy_id = Column(Integer, ForeignKey("route_pair_policy.id"), nullable=False)
    reason = Column(String, nullable=False)
    raised_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    resolved = Column(Boolean, nullable=False, default=False)
    resolved_at = Column(DateTime, nullable=True)
    data_source = Column(String, nullable=False)

    policy = relationship("RoutePairPolicy", back_populates="flags")


class BypassPipeline(Base):
    __tablename__ = "bypass_pipelines"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    pipeline_code = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    origin_port_id = Column(Integer, ForeignKey("ports.id"), nullable=True)
    dest_port_id = Column(Integer, ForeignKey("ports.id"), nullable=True)
    max_capacity_bpd = Column(Float, nullable=False)
    current_utilization_bpd = Column(Float, nullable=False)
    transit_days_to_india = Column(Integer, nullable=False)
    data_source = Column(SQLEnum(DataSource), nullable=False)
    source_note = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    __table_args__ = (
        CheckConstraint("max_capacity_bpd > 0", name="ck_bypass_pipelines_max_capacity_pos"),
        CheckConstraint("current_utilization_bpd >= 0", name="ck_bypass_pipelines_util_nonneg"),
        CheckConstraint("current_utilization_bpd <= max_capacity_bpd", name="ck_bypass_pipelines_util_lte_max"),
        CheckConstraint("transit_days_to_india > 0", name="ck_bypass_pipelines_transit_days_pos"),
    )

    origin_port = relationship("Port", foreign_keys=[origin_port_id])
    dest_port = relationship("Port", foreign_keys=[dest_port_id])


class InTransitShipment(Base):
    __tablename__ = "intransit_shipments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id"), unique=True, nullable=False)
    origin_region = Column(String, nullable=True)
    commodity = Column(SQLEnum(RouteCommodity), nullable=False)
    # Stored in MMT (Million Metric Tonnes), matching Shipment.volume lot size
    volume = Column(Float, nullable=False)
    eta = Column(Date, nullable=False)
    hormuz_dependent = Column(Boolean, nullable=False, default=False)
    data_source = Column(SQLEnum(DataSource), nullable=False)
    source_note = Column(Text, nullable=False)

    __table_args__ = (
        CheckConstraint("volume > 0", name="ck_intransit_shipments_volume_pos"),
    )

    shipment = relationship("Shipment", backref=backref("contingency_intransit", uselist=False))


class SPRBuffer(Base):
    __tablename__ = "spr_buffer"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    date = Column(Date, nullable=False)
    commodity = Column(SQLEnum(RouteCommodity), nullable=True)
    reserve_days_cover = Column(Float, nullable=False)
    daily_consumption_rate = Column(Float, nullable=False)
    data_source = Column(SQLEnum(DataSource), nullable=False)
    source_note = Column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint("date", "commodity", name="uq_spr_buffer_date_commodity"),
        CheckConstraint("reserve_days_cover >= 0", name="ck_spr_buffer_days_nonneg"),
        CheckConstraint("daily_consumption_rate > 0", name="ck_spr_buffer_consumption_pos"),
    )


class BilateralArrangement(Base):
    __tablename__ = "bilateral_arrangements"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    country = Column(String, nullable=False)
    agreement_type = Column(String, nullable=False)
    # Stored in MMT (Million Metric Tonnes), matching Shipment/Reserve volume convention
    max_volume = Column(Float, nullable=False)
    activation_lead_time_days = Column(Integer, nullable=False)
    data_source = Column(SQLEnum(DataSource), nullable=False)
    source_note = Column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint("country", "agreement_type", name="uq_bilateral_country_agreement"),
        CheckConstraint("max_volume > 0", name="ck_bilateral_max_volume_pos"),
        CheckConstraint("activation_lead_time_days >= 0", name="ck_bilateral_lead_time_nonneg"),
    )





