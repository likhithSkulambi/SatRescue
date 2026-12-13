"""Pydantic v2 schemas for API request validation and typed responses."""

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


# ---------------------------------------------------------------------------
# Link Budget Schemas
# ---------------------------------------------------------------------------
class LinkParametersInput(BaseModel):
    """Single directional satellite RF link input parameters."""

    frequency_ghz: float = Field(..., gt=0, le=100, description="Carrier frequency in GHz")
    tx_power_watts: float | None = Field(None, gt=0, le=100000, description="Transmitter power in Watts")
    tx_power_dbw: float | None = Field(None, ge=-60, le=60, description="Transmitter power in dBW")
    tx_antenna_gain_dbi: float = Field(..., ge=-20, le=80, description="Tx antenna gain in dBi")
    rx_antenna_gain_dbi: float = Field(..., ge=-20, le=80, description="Rx antenna gain in dBi")
    satellite_altitude_km: float = Field(..., gt=50, le=50000, description="Satellite altitude in km")
    elevation_angle_deg: float = Field(..., ge=0, le=90, description="Elevation angle in degrees (0-90)")
    min_elevation_angle_deg: float = Field(10.0, ge=0, le=89, description="Minimum operational elevation angle")
    atmospheric_attenuation_db: float = Field(0.4, ge=0, le=50)
    rain_attenuation_db: float = Field(0.2, ge=0, le=60)
    polarization_loss_db: float = Field(0.5, ge=0, le=20)
    tx_feeder_loss_db: float = Field(0.5, ge=0, le=20, description="Transmitter cable and feeder loss in dB")
    rx_feeder_loss_db: float = Field(0.5, ge=0, le=20, description="Receiver cable and feeder loss in dB")
    obstruction_loss_db: float = Field(1.5, ge=0, le=60, description="Obstruction and shadowing loss in dB")
    system_noise_temp_k: float = Field(..., gt=0, le=50000, description="System noise temperature in Kelvin")
    bandwidth_hz: float = Field(..., gt=0, le=1e10, description="Channel bandwidth in Hz")
    data_rate_bps: float = Field(..., gt=0, le=1e10, description="Data transmission rate in bps")
    required_eb_n0_db: float = Field(6.5, ge=-10, le=40, description="Required Eb/N0 threshold in dB")
    receiver_sensitivity_dbw: float = Field(-156.0, ge=-220, le=0, description="Required receiver sensitivity in dBW")
    is_visible: bool = Field(True, description="Geometric satellite visibility flag")
    margin_excellent_db: float = Field(10.0, ge=0, le=50)
    margin_good_db: float = Field(3.0, ge=0, le=40)
    margin_marginal_db: float = Field(0.0, ge=-10, le=30)

    @model_validator(mode="after")
    def validate_power(self) -> "LinkParametersInput":
        if self.tx_power_watts is None and self.tx_power_dbw is None:
            raise ValueError("Provide either tx_power_watts (> 0) or tx_power_dbw.")
        return self


class FormulaVariable(BaseModel):
    symbol: str
    description: str
    value: float
    unit: str


class FormulaStep(BaseModel):
    name: str
    symbol: str
    formula: str
    variables: list[FormulaVariable]
    substituted: str
    result: float
    unit: str
    interpretation: str


class WaterfallItem(BaseModel):
    label: str
    delta_db: float
    cumulative_dbw: float
    kind: Literal["start", "gain", "loss", "total"]


class LinkCalculationResult(BaseModel):
    tx_power_watts: float
    tx_power_dbw: float
    slant_range_km: float
    eirp_dbw: float
    fspl_db: float
    total_propagation_loss_db: float
    received_power_dbw: float
    received_power_dbm: float
    noise_power_dbw: float
    snr_db: float
    cn0_db_hz: float
    eb_n0_db: float
    g_over_t_db_k: float
    link_margin_db: float
    sensitivity_margin_db: float
    propagation_delay_s: float
    propagation_delay_ms: float
    status: str
    operational: bool
    failure_reasons: list[str]
    waterfall: list[WaterfallItem]
    formula_steps: list[FormulaStep]


class MultiHopLinkBudgetRequest(BaseModel):
    uplink: LinkParametersInput
    downlink: LinkParametersInput
    gateway_feeder_downlink: LinkParametersInput | None = None
    gateway_feeder_uplink: LinkParametersInput | None = None
    regenerative_payload: bool = True
    experiment_name: str | None = None
    save_record: bool = False
    is_baseline: bool = False
    satellite_id: int | None = None
    notes: str | None = None


class MultiHopLinkBudgetResponse(BaseModel):
    uplink: LinkCalculationResult
    downlink: LinkCalculationResult
    gateway_feeder_downlink: LinkCalculationResult | None = None
    gateway_feeder_uplink: LinkCalculationResult | None = None
    end_to_end_margin_db: float
    end_to_end_delay_ms: float
    overall_status: str
    regenerative_payload: bool
    recommendations: list[str]
    saved_record_id: int | None = None


class SweepRequest(BaseModel):
    base_params: LinkParametersInput
    parameter: Literal[
        "satellite_altitude_km",
        "frequency_ghz",
        "elevation_angle_deg",
        "tx_power_watts",
        "rain_attenuation_db",
        "data_rate_bps",
        "tx_antenna_gain_dbi",
        "rx_antenna_gain_dbi",
        "obstruction_loss_db",
    ]
    start: float = Field(..., gt=0)
    stop: float = Field(..., gt=0)
    steps: int = Field(15, ge=3, le=60)


class OrbitComparisonRequest(BaseModel):
    frequency_ghz: float = Field(1.621, gt=0)
    elevation_angle_deg: float = Field(25.0, ge=1, le=90)
    tx_power_watts: float = Field(2.0, gt=0)
    tx_antenna_gain_dbi: float = 0.0
    rx_antenna_gain_dbi: float = 14.0
    data_rate_bps: float = Field(9600.0, gt=0)


class ExperimentSaveSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    satellite_id: int | None
    experiment_name: str
    is_baseline: bool
    link_direction: str
    uplink_margin_db: float
    downlink_margin_db: float
    gateway_margin_db: float | None
    end_to_end_margin_db: float
    overall_status: str
    input_params_json: dict[str, Any]
    results_json: dict[str, Any]
    notes: str | None
    created_at: datetime


# ---------------------------------------------------------------------------
# Satellite Schemas
# ---------------------------------------------------------------------------
class SatelliteBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    orbit_type: Literal["LEO", "MEO", "GEO"]
    altitude_km: float = Field(..., gt=100, le=50000)
    latitude_deg: float = Field(..., ge=-90, le=90)
    longitude_deg: float = Field(..., ge=-180, le=180)
    inclination_deg: float = Field(..., ge=0, le=180)
    uplink_freq_ghz: float = Field(..., gt=0, le=100)
    downlink_freq_ghz: float = Field(..., gt=0, le=100)
    feeder_uplink_freq_ghz: float = Field(6.95, gt=0, le=100)
    feeder_downlink_freq_ghz: float = Field(5.15, gt=0, le=100)
    tx_power_watts: float = Field(..., gt=0, le=100000)
    tx_antenna_gain_dbi: float = Field(..., ge=-20, le=80)
    rx_antenna_gain_dbi: float = Field(..., ge=-20, le=80)
    system_noise_temp_k: float = Field(..., gt=0, le=50000)
    bandwidth_hz: float = Field(..., gt=0, le=1e10)
    data_rate_bps: float = Field(..., gt=0, le=1e10)
    min_elevation_deg: float = Field(..., ge=0, le=85)
    receiver_sensitivity_dbw: float = Field(..., ge=-220, le=0)
    required_eb_n0_db: float = Field(..., ge=-10, le=40)
    max_subscribers: int = Field(..., ge=1, le=100000)
    regenerative_payload: bool = True


class SatelliteCreate(SatelliteBase):
    is_active: bool = False


class SatelliteUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=120)
    orbit_type: Literal["LEO", "MEO", "GEO"] | None = None
    altitude_km: float | None = Field(None, gt=100, le=50000)
    latitude_deg: float | None = Field(None, ge=-90, le=90)
    longitude_deg: float | None = Field(None, ge=-180, le=180)
    inclination_deg: float | None = Field(None, ge=0, le=180)
    uplink_freq_ghz: float | None = Field(None, gt=0, le=100)
    downlink_freq_ghz: float | None = Field(None, gt=0, le=100)
    feeder_uplink_freq_ghz: float | None = Field(None, gt=0, le=100)
    feeder_downlink_freq_ghz: float | None = Field(None, gt=0, le=100)
    tx_power_watts: float | None = Field(None, gt=0, le=100000)
    tx_antenna_gain_dbi: float | None = Field(None, ge=-20, le=80)
    rx_antenna_gain_dbi: float | None = Field(None, ge=-20, le=80)
    system_noise_temp_k: float | None = Field(None, gt=0, le=50000)
    bandwidth_hz: float | None = Field(None, gt=0, le=1e10)
    data_rate_bps: float | None = Field(None, gt=0, le=1e10)
    min_elevation_deg: float | None = Field(None, ge=0, le=85)
    receiver_sensitivity_dbw: float | None = Field(None, ge=-220, le=0)
    required_eb_n0_db: float | None = Field(None, ge=-10, le=40)
    max_subscribers: int | None = Field(None, ge=1, le=100000)
    regenerative_payload: bool | None = None
    is_active: bool | None = None


class SatelliteRead(SatelliteBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    initial_latitude_deg: float
    initial_longitude_deg: float
    orbital_phase_deg: float
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Gateway & Subscriber Schemas
# ---------------------------------------------------------------------------
class GroundGatewayRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    gateway_code: str
    name: str
    city: str
    latitude: float
    longitude: float
    antenna_gain_dbi: float
    tx_power_watts: float
    noise_temp_k: float
    min_elevation_deg: float
    receiver_sensitivity_dbw: float
    is_operational: bool
    backhaul_available: bool


class GroundGatewayUpdate(BaseModel):
    is_operational: bool | None = None
    backhaul_available: bool | None = None


class SubscriberCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    phone_identifier: str = Field(..., min_length=4, max_length=64)
    region_name: str = Field("Karnataka", max_length=80)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    location_accuracy_m: float = Field(10.0, gt=0, le=10000)
    location_status: Literal["current_reported", "last_known", "stale", "unknown"] = "current_reported"
    battery_percent: float = Field(85.0, ge=0, le=100)
    handset_tx_power_watts: float = Field(1.5, gt=0, le=50)
    handset_antenna_gain_dbi: float = Field(0.0, ge=-10, le=30)


class SubscriberUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=120)
    region_name: str | None = Field(None, max_length=80)
    battery_percent: float | None = Field(None, ge=0, le=100)
    handset_tx_power_watts: float | None = Field(None, gt=0, le=50)
    handset_antenna_gain_dbi: float | None = Field(None, ge=-10, le=30)
    terrestrial_signal_available: bool | None = None


class LocationUpdateInput(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy_m: float = Field(10.0, gt=0, le=10000)
    location_status: Literal["current_reported", "last_known", "stale", "unknown"] = "current_reported"
    source: str = Field("manual_gps_sim", max_length=32)


class LocationHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subscriber_id: int
    latitude: float
    longitude: float
    accuracy_m: float
    location_status: str
    source: str
    recorded_at: datetime


class SubscriberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subscriber_code: str
    name: str
    phone_identifier: str
    region_name: str
    latitude: float
    longitude: float
    location_accuracy_m: float
    location_status: str
    last_location_update: datetime
    battery_percent: float
    handset_tx_power_watts: float
    handset_antenna_gain_dbi: float
    assigned_satellite_id: int | None
    communication_status: str
    link_margin_db: float | None
    received_power_dbw: float | None
    elevation_angle_deg: float | None
    terrestrial_signal_available: bool
    in_disaster_zone: bool
    emergency_status: str
    emergency_priority: str
    rescue_status: str
    is_demo: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Disaster & Simulation Schemas
# ---------------------------------------------------------------------------
class DisasterScenarioCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    disaster_type: Literal[
        "Flood",
        "Earthquake",
        "Cyclone",
        "Landslide",
        "Forest fire",
        "Complete terrestrial network blackout",
        "Custom disaster scenario",
    ]
    severity: Literal["Low", "Moderate", "Severe", "Critical"] = "Severe"
    center_latitude: float = Field(..., ge=-90, le=90)
    center_longitude: float = Field(..., ge=-180, le=180)
    affected_radius_km: float = Field(..., gt=0, le=2000)
    affected_subscribers_target: int = Field(6, ge=0, le=1000)
    terrestrial_outage_pct: float = Field(..., ge=0, le=100)
    atmospheric_attenuation_db: float = Field(..., ge=0, le=40)
    rain_attenuation_db: float = Field(0.5, ge=0, le=50)
    obstruction_loss_db: float = Field(..., ge=0, le=50)
    sos_generation_rate_per_min: float = Field(..., ge=0, le=60)
    satellite_channel_capacity: int = Field(..., ge=1, le=5000)
    gateway_availability_pct: float = Field(..., ge=0, le=100)
    rescue_team_availability_pct: float = Field(..., ge=0, le=100)
    description: str | None = None


class DisasterScenarioUpdate(BaseModel):
    name: str | None = None
    severity: Literal["Low", "Moderate", "Severe", "Critical"] | None = None
    center_latitude: float | None = Field(None, ge=-90, le=90)
    center_longitude: float | None = Field(None, ge=-180, le=180)
    affected_radius_km: float | None = Field(None, gt=0, le=2000)
    affected_subscribers_target: int | None = Field(None, ge=0, le=1000)
    terrestrial_outage_pct: float | None = Field(None, ge=0, le=100)
    atmospheric_attenuation_db: float | None = Field(None, ge=0, le=40)
    rain_attenuation_db: float | None = Field(None, ge=0, le=50)
    obstruction_loss_db: float | None = Field(None, ge=0, le=50)
    sos_generation_rate_per_min: float | None = Field(None, ge=0, le=60)
    satellite_channel_capacity: int | None = Field(None, ge=1, le=5000)
    gateway_availability_pct: float | None = Field(None, ge=0, le=100)
    rescue_team_availability_pct: float | None = Field(None, ge=0, le=100)
    description: str | None = None


class DisasterScenarioRead(DisasterScenarioCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_active: bool
    created_at: datetime


class SimulationControlRequest(BaseModel):
    speed_multiplier: float | None = Field(None, ge=0.25, le=20.0)
    random_seed: int | None = Field(None, ge=1, le=1_000_000)
    step_seconds: float | None = Field(None, gt=0, le=3600)


class SimulationRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    run_code: str
    status: str
    speed_multiplier: float
    elapsed_sim_seconds: float
    random_seed: int
    tick_count: int
    active_satellite_id: int | None
    disaster_scenario_id: int | None
    summary_metrics_json: dict[str, Any] | None
    started_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Emergency SOS & Communication Schemas
# ---------------------------------------------------------------------------
EMERGENCY_TYPES = Literal[
    "Medical emergency",
    "Trapped person",
    "Food and water shortage",
    "Evacuation request",
    "Missing person",
    "Infrastructure damage",
    "General assistance",
]


class EmergencySOSCreate(BaseModel):
    subscriber_id: int
    emergency_type: EMERGENCY_TYPES
    message_text: str = Field(..., min_length=2, max_length=1000)
    message_type: Literal["SOS", "TEXT", "GPS_PING"] = "SOS"
    reported_severity: Literal["Low", "Moderate", "High", "Critical"] = "High"
    share_gps: bool = True
    message_size_bytes: int = Field(256, ge=32, le=65536)
    max_retries: int = Field(3, ge=0, le=10)
    manual_priority: Literal["P1", "P2", "P3", "P4"] | None = None


class PriorityOverrideRequest(BaseModel):
    priority_code: Literal["P1", "P2", "P3", "P4"]
    rationale: str | None = None


class EmergencyRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    request_code: str
    subscriber_id: int
    disaster_scenario_id: int | None
    emergency_type: str
    message_text: str
    latitude: float
    longitude: float
    location_available: bool
    reported_severity: str
    priority_code: str
    priority_score: float
    priority_overridden: bool
    priority_rationale: str | None
    transmission_status: str
    rescue_workflow_status: str
    retry_count: int
    max_retries: int
    message_size_bytes: int
    simulated_response_time_s: float | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class CommunicationLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subscriber_id: int
    emergency_request_id: int | None
    satellite_id: int | None
    gateway_id: int | None
    message_type: str
    payload_preview: str
    message_size_bytes: int
    status: str
    uplink_margin_db: float | None
    downlink_margin_db: float | None
    propagation_delay_ms: float | None
    transmission_time_ms: float | None
    packet_error_prob: float | None
    attempt_number: int
    failure_reason: str | None
    hop_trace_json: dict[str, Any] | None
    created_at: datetime


# ---------------------------------------------------------------------------
# Rescue Team & Assignment Schemas
# ---------------------------------------------------------------------------
class RescueTeamCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    base_location: str = Field(..., min_length=2, max_length=80)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    capabilities: str = Field(..., min_length=2, max_length=255)
    availability: Literal["Available", "Dispatched", "Busy", "Unavailable"] = "Available"


class RescueTeamRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    team_code: str
    name: str
    base_location: str
    latitude: float
    longitude: float
    capabilities: str
    availability: str
    rescue_status: str
    assigned_emergency_id: int | None
    created_at: datetime


class RescueAssignRequest(BaseModel):
    emergency_request_id: int
    rescue_team_id: int | None = None
    notes: str | None = None


class RescueStatusUpdateRequest(BaseModel):
    workflow_status: Literal[
        "SOS Received",
        "Acknowledged",
        "Team Assigned",
        "Rescue In Progress",
        "Resolved",
    ]
    notes: str | None = None


class RescueAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    emergency_request_id: int
    rescue_team_id: int
    straight_line_distance_km: float
    status: str
    notes: str | None
    assigned_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
