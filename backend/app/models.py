"""SQLAlchemy ORM models for the 11 relational tables of SatRescue."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Satellite(Base):
    """Satellite configuration and simulated sub-satellite orbital state."""

    __tablename__ = "satellites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    orbit_type: Mapped[str] = mapped_column(String(16), nullable=False, index=True)  # LEO, MEO, GEO
    altitude_km: Mapped[float] = mapped_column(Float, nullable=False)
    latitude_deg: Mapped[float] = mapped_column(Float, nullable=False, default=13.5)
    longitude_deg: Mapped[float] = mapped_column(Float, nullable=False, default=76.5)
    initial_latitude_deg: Mapped[float] = mapped_column(Float, nullable=False, default=13.5)
    initial_longitude_deg: Mapped[float] = mapped_column(Float, nullable=False, default=76.5)
    inclination_deg: Mapped[float] = mapped_column(Float, nullable=False, default=86.4)
    orbital_phase_deg: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    uplink_freq_ghz: Mapped[float] = mapped_column(Float, nullable=False, default=1.621)
    downlink_freq_ghz: Mapped[float] = mapped_column(Float, nullable=False, default=1.545)
    feeder_uplink_freq_ghz: Mapped[float] = mapped_column(Float, nullable=False, default=6.95)
    feeder_downlink_freq_ghz: Mapped[float] = mapped_column(Float, nullable=False, default=5.15)
    tx_power_watts: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    tx_antenna_gain_dbi: Mapped[float] = mapped_column(Float, nullable=False, default=14.0)
    rx_antenna_gain_dbi: Mapped[float] = mapped_column(Float, nullable=False, default=14.0)
    system_noise_temp_k: Mapped[float] = mapped_column(Float, nullable=False, default=500.0)
    bandwidth_hz: Mapped[float] = mapped_column(Float, nullable=False, default=25000.0)
    data_rate_bps: Mapped[float] = mapped_column(Float, nullable=False, default=9600.0)
    min_elevation_deg: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)
    receiver_sensitivity_dbw: Mapped[float] = mapped_column(Float, nullable=False, default=-156.0)
    required_eb_n0_db: Mapped[float] = mapped_column(Float, nullable=False, default=6.5)
    max_subscribers: Mapped[int] = mapped_column(Integer, nullable=False, default=250)
    regenerative_payload: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    subscribers: Mapped[list["Subscriber"]] = relationship("Subscriber", back_populates="assigned_satellite")
    link_budget_records: Mapped[list["LinkBudgetRecord"]] = relationship(
        "LinkBudgetRecord", back_populates="satellite"
    )


class GroundGateway(Base):
    """Terrestrial satellite ground gateway stations."""

    __tablename__ = "ground_gateways"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    gateway_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    antenna_gain_dbi: Mapped[float] = mapped_column(Float, nullable=False, default=42.0)
    tx_power_watts: Mapped[float] = mapped_column(Float, nullable=False, default=50.0)
    noise_temp_k: Mapped[float] = mapped_column(Float, nullable=False, default=180.0)
    min_elevation_deg: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    receiver_sensitivity_dbw: Mapped[float] = mapped_column(Float, nullable=False, default=-148.0)
    is_operational: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    backhaul_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    communication_logs: Mapped[list["CommunicationLog"]] = relationship(
        "CommunicationLog", back_populates="gateway"
    )


class Subscriber(Base):
    """Fictional emergency satellite-phone subscriber profiles and live telemetry."""

    __tablename__ = "subscribers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subscriber_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone_identifier: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    region_name: Mapped[str] = mapped_column(String(80), nullable=False, default="Karnataka", index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    location_accuracy_m: Mapped[float] = mapped_column(Float, nullable=False, default=12.0)
    location_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="current_reported", index=True
    )  # current_reported, last_known, stale, unknown
    last_location_update: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    battery_percent: Mapped[float] = mapped_column(Float, nullable=False, default=85.0)
    handset_tx_power_watts: Mapped[float] = mapped_column(Float, nullable=False, default=1.5)
    handset_antenna_gain_dbi: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    assigned_satellite_id: Mapped[int | None] = mapped_column(
        ForeignKey("satellites.id", ondelete="SET NULL"), nullable=True, index=True
    )
    communication_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="Reliable", index=True
    )  # Reliable, Marginal, Failed, Out of Coverage, No Gateway
    link_margin_db: Mapped[float | None] = mapped_column(Float, nullable=True)
    received_power_dbw: Mapped[float | None] = mapped_column(Float, nullable=True)
    elevation_angle_deg: Mapped[float | None] = mapped_column(Float, nullable=True)
    terrestrial_signal_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    in_disaster_zone: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    emergency_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="Normal", index=True
    )
    emergency_priority: Mapped[str] = mapped_column(
        String(16), nullable=False, default="None", index=True
    )  # None, P1, P2, P3, P4
    rescue_status: Mapped[str] = mapped_column(String(32), nullable=False, default="None")
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    assigned_satellite: Mapped["Satellite | None"] = relationship("Satellite", back_populates="subscribers")
    location_history: Mapped[list["LocationHistory"]] = relationship(
        "LocationHistory", back_populates="subscriber", cascade="all, delete-orphan"
    )
    emergency_requests: Mapped[list["EmergencyRequest"]] = relationship(
        "EmergencyRequest", back_populates="subscriber", cascade="all, delete-orphan"
    )
    communication_logs: Mapped[list["CommunicationLog"]] = relationship(
        "CommunicationLog", back_populates="subscriber", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_subscribers_coords", "latitude", "longitude"),)


class LocationHistory(Base):
    """Historical GPS / simulated location updates for subscribers."""

    __tablename__ = "location_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subscriber_id: Mapped[int] = mapped_column(
        ForeignKey("subscribers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    accuracy_m: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)
    location_status: Mapped[str] = mapped_column(String(32), nullable=False, default="current_reported")
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="simulated_gps")
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )

    subscriber: Mapped["Subscriber"] = relationship("Subscriber", back_populates="location_history")


class LinkBudgetRecord(Base):
    """Saved engineering link budget evaluations and What-If baselines."""

    __tablename__ = "link_budget_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    satellite_id: Mapped[int | None] = mapped_column(
        ForeignKey("satellites.id", ondelete="SET NULL"), nullable=True, index=True
    )
    experiment_name: Mapped[str] = mapped_column(String(140), nullable=False, index=True)
    is_baseline: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    link_direction: Mapped[str] = mapped_column(String(24), nullable=False, default="bidirectional")
    uplink_margin_db: Mapped[float] = mapped_column(Float, nullable=False)
    downlink_margin_db: Mapped[float] = mapped_column(Float, nullable=False)
    gateway_margin_db: Mapped[float | None] = mapped_column(Float, nullable=True)
    end_to_end_margin_db: Mapped[float] = mapped_column(Float, nullable=False)
    overall_status: Mapped[str] = mapped_column(String(32), nullable=False)
    input_params_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    results_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )

    satellite: Mapped["Satellite | None"] = relationship("Satellite", back_populates="link_budget_records")


class DisasterScenario(Base):
    """Configurable disaster scenarios affecting terrestrial infrastructure and propagation."""

    __tablename__ = "disaster_scenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    disaster_type: Mapped[str] = mapped_column(
        String(48), nullable=False, index=True
    )  # Flood, Earthquake, Cyclone, Landslide, Forest fire, Complete blackout, Custom
    severity: Mapped[str] = mapped_column(String(24), nullable=False, default="Severe")  # Low, Moderate, Severe, Critical
    center_latitude: Mapped[float] = mapped_column(Float, nullable=False, default=12.42)
    center_longitude: Mapped[float] = mapped_column(Float, nullable=False, default=75.74)
    affected_radius_km: Mapped[float] = mapped_column(Float, nullable=False, default=65.0)
    affected_subscribers_target: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    terrestrial_outage_pct: Mapped[float] = mapped_column(Float, nullable=False, default=85.0)
    atmospheric_attenuation_db: Mapped[float] = mapped_column(Float, nullable=False, default=0.6)
    rain_attenuation_db: Mapped[float] = mapped_column(Float, nullable=False, default=1.2)
    obstruction_loss_db: Mapped[float] = mapped_column(Float, nullable=False, default=3.0)
    sos_generation_rate_per_min: Mapped[float] = mapped_column(Float, nullable=False, default=1.5)
    satellite_channel_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    gateway_availability_pct: Mapped[float] = mapped_column(Float, nullable=False, default=75.0)
    rescue_team_availability_pct: Mapped[float] = mapped_column(Float, nullable=False, default=75.0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    simulation_runs: Mapped[list["SimulationRun"]] = relationship(
        "SimulationRun", back_populates="disaster_scenario"
    )
    emergency_requests: Mapped[list["EmergencyRequest"]] = relationship(
        "EmergencyRequest", back_populates="disaster_scenario"
    )


class EmergencyRequest(Base):
    """Emergency SOS requests raised by subscribers."""

    __tablename__ = "emergency_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    subscriber_id: Mapped[int] = mapped_column(
        ForeignKey("subscribers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    disaster_scenario_id: Mapped[int | None] = mapped_column(
        ForeignKey("disaster_scenarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    emergency_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    location_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    reported_severity: Mapped[str] = mapped_column(String(24), nullable=False, default="High")
    priority_code: Mapped[str] = mapped_column(String(8), nullable=False, default="P2", index=True)
    priority_score: Mapped[float] = mapped_column(Float, nullable=False, default=50.0)
    priority_overridden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    priority_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    transmission_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="Pending", index=True
    )  # Pending, Queued, Transmitting, Delivered, Failed, Retrying, Acknowledged
    rescue_workflow_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="SOS Received", index=True
    )  # SOS Received, Acknowledged, Team Assigned, Rescue In Progress, Resolved
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    message_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=256)
    simulated_response_time_s: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    subscriber: Mapped["Subscriber"] = relationship("Subscriber", back_populates="emergency_requests")
    disaster_scenario: Mapped["DisasterScenario | None"] = relationship(
        "DisasterScenario", back_populates="emergency_requests"
    )
    communication_logs: Mapped[list["CommunicationLog"]] = relationship(
        "CommunicationLog", back_populates="emergency_request", cascade="all, delete-orphan"
    )
    rescue_assignments: Mapped[list["RescueAssignment"]] = relationship(
        "RescueAssignment", back_populates="emergency_request", cascade="all, delete-orphan"
    )


class CommunicationLog(Base):
    """Per-hop satellite transmission log records including store-and-forward retries."""

    __tablename__ = "communication_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subscriber_id: Mapped[int] = mapped_column(
        ForeignKey("subscribers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    emergency_request_id: Mapped[int | None] = mapped_column(
        ForeignKey("emergency_requests.id", ondelete="CASCADE"), nullable=True, index=True
    )
    satellite_id: Mapped[int | None] = mapped_column(
        ForeignKey("satellites.id", ondelete="SET NULL"), nullable=True
    )
    gateway_id: Mapped[int | None] = mapped_column(
        ForeignKey("ground_gateways.id", ondelete="SET NULL"), nullable=True
    )
    message_type: Mapped[str] = mapped_column(String(24), nullable=False, default="SOS")  # SOS, TEXT, GPS_PING
    payload_preview: Mapped[str] = mapped_column(String(280), nullable=False)
    message_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=256)
    status: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    uplink_margin_db: Mapped[float | None] = mapped_column(Float, nullable=True)
    downlink_margin_db: Mapped[float | None] = mapped_column(Float, nullable=True)
    propagation_delay_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    transmission_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    packet_error_prob: Mapped[float | None] = mapped_column(Float, nullable=True)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hop_trace_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )

    subscriber: Mapped["Subscriber"] = relationship("Subscriber", back_populates="communication_logs")
    emergency_request: Mapped["EmergencyRequest | None"] = relationship(
        "EmergencyRequest", back_populates="communication_logs"
    )
    gateway: Mapped["GroundGateway | None"] = relationship(
        "GroundGateway", back_populates="communication_logs"
    )


class RescueTeam(Base):
    """Virtual emergency rescue response units."""

    __tablename__ = "rescue_teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    team_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    base_location: Mapped[str] = mapped_column(String(80), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    capabilities: Mapped[str] = mapped_column(String(255), nullable=False)
    availability: Mapped[str] = mapped_column(
        String(24), nullable=False, default="Available", index=True
    )  # Available, Dispatched, Busy, Unavailable
    rescue_status: Mapped[str] = mapped_column(String(32), nullable=False, default="Standby")
    assigned_emergency_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    assignments: Mapped[list["RescueAssignment"]] = relationship(
        "RescueAssignment", back_populates="rescue_team", cascade="all, delete-orphan"
    )


class RescueAssignment(Base):
    """Assignment linking an emergency SOS request to a rescue team."""

    __tablename__ = "rescue_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    emergency_request_id: Mapped[int] = mapped_column(
        ForeignKey("emergency_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rescue_team_id: Mapped[int] = mapped_column(
        ForeignKey("rescue_teams.id", ondelete="CASCADE"), nullable=False, index=True
    )
    straight_line_distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="Team Assigned", index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    emergency_request: Mapped["EmergencyRequest"] = relationship(
        "EmergencyRequest", back_populates="rescue_assignments"
    )
    rescue_team: Mapped["RescueTeam"] = relationship("RescueTeam", back_populates="assignments")


class SimulationRun(Base):
    """Centralized simulation run state and snapshot metrics."""

    __tablename__ = "simulation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="Paused")  # Running, Paused, Reset
    speed_multiplier: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    elapsed_sim_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    random_seed: Mapped[int] = mapped_column(Integer, nullable=False, default=42)
    tick_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active_satellite_id: Mapped[int | None] = mapped_column(
        ForeignKey("satellites.id", ondelete="SET NULL"), nullable=True
    )
    disaster_scenario_id: Mapped[int | None] = mapped_column(
        ForeignKey("disaster_scenarios.id", ondelete="SET NULL"), nullable=True
    )
    summary_metrics_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    disaster_scenario: Mapped["DisasterScenario | None"] = relationship(
        "DisasterScenario", back_populates="simulation_runs"
    )
