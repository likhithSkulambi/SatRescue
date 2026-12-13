"""Centralized Satellite-Phone Emergency Network Simulation Engine."""

from datetime import datetime, timezone
import math
import random
from scipy.special import erfc
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    CommunicationLog,
    DisasterScenario,
    EmergencyRequest,
    GroundGateway,
    LocationHistory,
    RescueTeam,
    Satellite,
    SimulationRun,
    Subscriber,
)
from app.schemas import EmergencySOSCreate, LinkParametersInput
from app.services.geometry import (
    advance_simplified_orbit,
    compute_footprint_polygon,
    compute_satellite_look_angles,
    haversine_distance_km,
)
from app.services.link_budget import compute_link_budget
from app.services.prioritization import compute_emergency_priority


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_active_satellite(db: Session) -> Satellite | None:
    sat = db.query(Satellite).filter(Satellite.is_active.is_(True)).first()
    if sat is None:
        sat = db.query(Satellite).order_by(Satellite.id.asc()).first()
        if sat is not None:
            sat.is_active = True
            db.commit()
            db.refresh(sat)
    return sat


def get_active_disaster(db: Session) -> DisasterScenario | None:
    return db.query(DisasterScenario).filter(DisasterScenario.is_active.is_(True)).first()


def get_or_create_sim_run(db: Session) -> SimulationRun:
    run = db.query(SimulationRun).order_by(SimulationRun.id.desc()).first()
    if run is None:
        sat = get_active_satellite(db)
        dis = get_active_disaster(db)
        run = SimulationRun(
            run_code="RUN-001",
            status="Paused",
            speed_multiplier=1.0,
            elapsed_sim_seconds=0.0,
            random_seed=42,
            tick_count=0,
            active_satellite_id=sat.id if sat else None,
            disaster_scenario_id=dis.id if dis else None,
        )
        db.add(run)
        db.commit()
        db.refresh(run)
    return run


def frequency_scaled_rain_loss_db(base_rain_db: float, frequency_ghz: float, disaster_type: str | None) -> float:
    """Scale rain attenuation by frequency so L-band vs Ku/Ka-band do not share identical rain loss.

    Educational approximation: at L-band (~1.6 GHz) rain fade is small, while at higher bands it scales
    super-linearly (~ (f / 1.621)^1.75). Clearly documented as an educational model.
    """
    if base_rain_db <= 0:
        return 0.0
    if disaster_type in {"Cyclone", "Flood", "Custom disaster scenario"}:
        freq_factor = max(0.25, min(6.0, (frequency_ghz / 1.621) ** 1.75))
        return round(base_rain_db * freq_factor, 4)
    # Non-precipitation disasters (Earthquake/Landslide/Blackout) retain modest clear/haze rain baseline
    return round(min(base_rain_db, 0.35) * max(0.3, min(3.0, frequency_ghz / 1.621)), 4)


def compute_educational_packet_error_prob(eb_n0_db: float, message_size_bytes: int, congestion_ratio: float) -> float:
    """Educational BPSK/QPSK AWGN packet error probability approximation + congestion factor.

    Explicitly labeled as an educational approximation rather than a validated real satellite modem model.
    """
    eb_n0_linear = 10.0 ** (max(-10.0, min(30.0, eb_n0_db)) / 10.0)
    # Coherent BPSK/QPSK BER approximation: 0.5 * erfc(sqrt(Eb/N0))
    ber = float(0.5 * erfc(math.sqrt(max(1e-9, eb_n0_linear))))
    bits = max(64, message_size_bytes * 8)
    pep_awgn = 1.0 - ((1.0 - min(0.5, ber)) ** min(bits, 2048))
    # Add modest congestion contention drop probability when utilization > 80%
    congestion_drop = max(0.0, (congestion_ratio - 0.8) * 0.65)
    return round(max(0.0, min(0.99, pep_awgn + congestion_drop)), 6)


def evaluate_subscriber_links(
    db: Session,
    subscriber: Subscriber,
    satellite: Satellite,
    disaster: DisasterScenario | None,
    gateways: list[GroundGateway],
) -> dict:
    """Evaluate geometric visibility, uplink, downlink, and gateway feeder connectivity for one subscriber."""
    look = compute_satellite_look_angles(
        sat_lat_deg=satellite.latitude_deg,
        sat_lon_deg=satellite.longitude_deg,
        sat_alt_km=satellite.altitude_km,
        ground_lat_deg=subscriber.latitude,
        ground_lon_deg=subscriber.longitude,
        min_elevation_deg=satellite.min_elevation_deg,
    )

    in_zone = False
    if disaster is not None:
        dist_to_epicenter = haversine_distance_km(
            subscriber.latitude, subscriber.longitude, disaster.center_latitude, disaster.center_longitude
        )
        in_zone = dist_to_epicenter <= disaster.affected_radius_km

    # Environmental propagation losses depend on whether terminal is inside active disaster zone & frequency
    if disaster is not None and in_zone:
        atm_loss_up = disaster.atmospheric_attenuation_db
        atm_loss_down = disaster.atmospheric_attenuation_db
        rain_loss_up = frequency_scaled_rain_loss_db(
            disaster.rain_attenuation_db, satellite.uplink_freq_ghz, disaster.disaster_type
        )
        rain_loss_down = frequency_scaled_rain_loss_db(
            disaster.rain_attenuation_db, satellite.downlink_freq_ghz, disaster.disaster_type
        )
        obstruction_loss = disaster.obstruction_loss_db
    else:
        atm_loss_up = 0.4
        atm_loss_down = 0.4
        rain_loss_up = 0.15
        rain_loss_down = 0.15
        obstruction_loss = 1.0

    # Clamp negative elevation angle to 0 for LinkParametersInput validation while flagging visibility=False
    eval_elev = max(0.0, look.elevation_deg)

    uplink_params = LinkParametersInput(
        frequency_ghz=satellite.uplink_freq_ghz,
        tx_power_watts=subscriber.handset_tx_power_watts,
        tx_antenna_gain_dbi=subscriber.handset_antenna_gain_dbi,
        rx_antenna_gain_dbi=satellite.rx_antenna_gain_dbi,
        satellite_altitude_km=satellite.altitude_km,
        elevation_angle_deg=eval_elev,
        min_elevation_angle_deg=satellite.min_elevation_deg,
        atmospheric_attenuation_db=atm_loss_up,
        rain_attenuation_db=rain_loss_up,
        polarization_loss_db=0.5,
        tx_feeder_loss_db=0.5,
        rx_feeder_loss_db=1.0,
        obstruction_loss_db=obstruction_loss,
        system_noise_temp_k=satellite.system_noise_temp_k,
        bandwidth_hz=satellite.bandwidth_hz,
        data_rate_bps=satellite.data_rate_bps,
        required_eb_n0_db=satellite.required_eb_n0_db,
        receiver_sensitivity_dbw=satellite.receiver_sensitivity_dbw,
        is_visible=look.visible_above_horizon,
        margin_excellent_db=settings.MARGIN_EXCELLENT_DB,
        margin_good_db=settings.MARGIN_GOOD_DB,
        margin_marginal_db=settings.MARGIN_MARGINAL_DB,
    )
    uplink_res = compute_link_budget(uplink_params)

    downlink_params = LinkParametersInput(
        frequency_ghz=satellite.downlink_freq_ghz,
        tx_power_watts=satellite.tx_power_watts,
        tx_antenna_gain_dbi=satellite.tx_antenna_gain_dbi,
        rx_antenna_gain_dbi=subscriber.handset_antenna_gain_dbi,
        satellite_altitude_km=satellite.altitude_km,
        elevation_angle_deg=eval_elev,
        min_elevation_angle_deg=satellite.min_elevation_deg,
        atmospheric_attenuation_db=atm_loss_down,
        rain_attenuation_db=rain_loss_down,
        polarization_loss_db=0.5,
        tx_feeder_loss_db=1.0,
        rx_feeder_loss_db=0.5,
        obstruction_loss_db=obstruction_loss,
        system_noise_temp_k=320.0,
        bandwidth_hz=satellite.bandwidth_hz,
        data_rate_bps=satellite.data_rate_bps,
        required_eb_n0_db=satellite.required_eb_n0_db,
        receiver_sensitivity_dbw=satellite.receiver_sensitivity_dbw,
        is_visible=look.visible_above_horizon,
        margin_excellent_db=settings.MARGIN_EXCELLENT_DB,
        margin_good_db=settings.MARGIN_GOOD_DB,
        margin_marginal_db=settings.MARGIN_MARGINAL_DB,
    )
    downlink_res = compute_link_budget(downlink_params)

    # Evaluate best operational ground gateway visible to active satellite
    best_gw = None
    best_gw_res = None
    best_gw_margin = -999.0
    for gw in gateways:
        if not (gw.is_operational and gw.backhaul_available):
            continue
        gw_look = compute_satellite_look_angles(
            sat_lat_deg=satellite.latitude_deg,
            sat_lon_deg=satellite.longitude_deg,
            sat_alt_km=satellite.altitude_km,
            ground_lat_deg=gw.latitude,
            ground_lon_deg=gw.longitude,
            min_elevation_deg=gw.min_elevation_deg,
        )
        if not gw_look.operational_visible:
            continue
        gw_rain = (
            frequency_scaled_rain_loss_db(disaster.rain_attenuation_db, satellite.feeder_downlink_freq_ghz, disaster.disaster_type)
            if disaster
            else 0.3
        )
        gw_params = LinkParametersInput(
            frequency_ghz=satellite.feeder_downlink_freq_ghz,
            tx_power_watts=max(satellite.tx_power_watts, 10.0),
            tx_antenna_gain_dbi=max(satellite.tx_antenna_gain_dbi, 20.0),
            rx_antenna_gain_dbi=gw.antenna_gain_dbi,
            satellite_altitude_km=satellite.altitude_km,
            elevation_angle_deg=max(0.0, gw_look.elevation_deg),
            min_elevation_angle_deg=gw.min_elevation_deg,
            atmospheric_attenuation_db=0.5,
            rain_attenuation_db=gw_rain,
            polarization_loss_db=0.5,
            tx_feeder_loss_db=1.0,
            rx_feeder_loss_db=1.0,
            obstruction_loss_db=0.2,
            system_noise_temp_k=gw.noise_temp_k,
            bandwidth_hz=satellite.bandwidth_hz,
            data_rate_bps=satellite.data_rate_bps,
            required_eb_n0_db=satellite.required_eb_n0_db,
            receiver_sensitivity_dbw=gw.receiver_sensitivity_dbw,
            is_visible=gw_look.visible_above_horizon,
        )
        gw_res = compute_link_budget(gw_params)
        if gw_res.operational and gw_res.link_margin_db > best_gw_margin:
            best_gw_margin = gw_res.link_margin_db
            best_gw = gw
            best_gw_res = gw_res

    worst_user_margin = min(uplink_res.link_margin_db, downlink_res.link_margin_db)
    if not look.operational_visible:
        comm_status = "Out of Coverage"
    elif not (uplink_res.operational and downlink_res.operational):
        comm_status = "Failed"
    elif best_gw is None:
        comm_status = "No Gateway"
    elif worst_user_margin < settings.MARGIN_GOOD_DB:
        comm_status = "Marginal"
    else:
        comm_status = "Reliable"

    return {
        "look": look,
        "in_disaster_zone": in_zone,
        "uplink": uplink_res,
        "downlink": downlink_res,
        "gateway": best_gw,
        "gateway_result": best_gw_res,
        "worst_margin_db": round(worst_user_margin, 3),
        "communication_status": comm_status,
    }


def apply_disaster_conditions(db: Session, disaster: DisasterScenario | None, seed: int = 42) -> None:
    """Apply active disaster outage percentages to subscribers, gateways, and rescue teams."""
    rng = random.Random(seed)
    subscribers = db.query(Subscriber).order_by(Subscriber.id.asc()).all()
    gateways = db.query(GroundGateway).order_by(GroundGateway.id.asc()).all()
    teams = db.query(RescueTeam).order_by(RescueTeam.id.asc()).all()

    if disaster is None:
        for sub in subscribers:
            sub.terrestrial_signal_available = True
            sub.in_disaster_zone = False
        for gw in gateways:
            gw.is_operational = True
            gw.backhaul_available = True
        for tm in teams:
            if tm.availability == "Unavailable":
                tm.availability = "Available"
        return

    for sub in subscribers:
        dist_km = haversine_distance_km(
            sub.latitude, sub.longitude, disaster.center_latitude, disaster.center_longitude
        )
        in_zone = dist_km <= disaster.affected_radius_km
        sub.in_disaster_zone = in_zone
        if disaster.disaster_type == "Complete terrestrial network blackout":
            sub.terrestrial_signal_available = rng.random() * 100.0 >= disaster.terrestrial_outage_pct
        elif in_zone:
            sub.terrestrial_signal_available = rng.random() * 100.0 >= disaster.terrestrial_outage_pct
        else:
            # Outside epicenter: minor cascading outage only at extreme severity
            edge_outage = max(0.0, (disaster.terrestrial_outage_pct - 70.0) * 0.4)
            sub.terrestrial_signal_available = rng.random() * 100.0 >= edge_outage

    # Gateway availability based on gateway_availability_pct (always keep deterministic order)
    target_gw_up = max(0, round(len(gateways) * (disaster.gateway_availability_pct / 100.0)))
    for idx, gw in enumerate(gateways):
        gw_up = idx < target_gw_up
        gw.is_operational = gw_up
        gw.backhaul_available = gw_up

    # Rescue team availability (never force already Dispatched/Busy teams back to Available)
    target_teams_avail = max(0, round(len(teams) * (disaster.rescue_team_availability_pct / 100.0)))
    for idx, tm in enumerate(teams):
        if tm.availability in {"Dispatched", "Busy"}:
            continue
        tm.availability = "Available" if idx < target_teams_avail else "Unavailable"


def recompute_network_state(db: Session) -> dict:
    """Recompute every subscriber's link budget, visibility, and status from current simulation state."""
    sat = get_active_satellite(db)
    if sat is None:
        return {"updated": 0}
    disaster = get_active_disaster(db)
    gateways = db.query(GroundGateway).all()
    subscribers = db.query(Subscriber).order_by(Subscriber.id.asc()).all()

    active_connections = 0
    for sub in subscribers:
        ev = evaluate_subscriber_links(db, sub, sat, disaster, gateways)
        sub.assigned_satellite_id = sat.id
        sub.in_disaster_zone = ev["in_disaster_zone"]
        sub.elevation_angle_deg = ev["look"].elevation_deg
        sub.link_margin_db = ev["worst_margin_db"]
        sub.received_power_dbw = ev["uplink"].received_power_dbw

        status = ev["communication_status"]
        # Enforce satellite capacity limit
        if status in {"Reliable", "Marginal"}:
            if active_connections >= sat.max_subscribers:
                status = "Failed"
            else:
                active_connections += 1
        sub.communication_status = status

    db.commit()
    return {
        "updated": len(subscribers),
        "active_satellite": sat.name,
        "active_connections": active_connections,
    }


def _build_hop_trace(
    sub: Subscriber,
    sat: Satellite,
    gw: GroundGateway | None,
    delivered: bool,
    status: str,
    uplink_delay_ms: float,
    gw_delay_ms: float,
    tx_time_ms: float,
    reason: str | None,
) -> dict:
    return {
        "sequence": [
            {"node": "Subscriber", "label": f"{sub.subscriber_code} ({sub.name})", "status": "Sent"},
            {
                "node": "Satellite",
                "label": f"{sat.name} ({sat.orbit_type})",
                "status": "Relayed" if status not in {"Out of Coverage", "Failed"} else "Blocked",
                "delay_ms": round(uplink_delay_ms, 2),
            },
            {
                "node": "Ground Gateway",
                "label": f"{gw.gateway_code} ({gw.city})" if gw else "No Operational Gateway",
                "status": "Received" if (gw and delivered) else ("Buffered" if not delivered else "Blocked"),
                "delay_ms": round(gw_delay_ms, 2),
            },
            {
                "node": "Emergency Control Centre",
                "label": "Karnataka State SatRescue ECC",
                "status": "Acknowledged" if delivered else "Pending",
                "processing_ms": round(tx_time_ms, 2),
            },
            {
                "node": "Rescue Team",
                "label": "Dispatch Readiness",
                "status": "Notified" if delivered else "Awaiting SOS",
            },
        ],
        "delivered": delivered,
        "reason": reason,
    }


def transmit_emergency_message(db: Session, req: EmergencySOSCreate) -> tuple[EmergencyRequest, CommunicationLog]:
    """Create an emergency request (or text/GPS message) and run physical-layer transmission + store-and-forward."""
    sub = db.query(Subscriber).filter(Subscriber.id == req.subscriber_id).first()
    if sub is None:
        raise ValueError(f"Subscriber {req.subscriber_id} not found.")

    sat = get_active_satellite(db)
    if sat is None:
        raise ValueError("No active satellite configured.")

    disaster = get_active_disaster(db)
    gateways = db.query(GroundGateway).all()
    run = get_or_create_sim_run(db)

    ev = evaluate_subscriber_links(db, sub, sat, disaster, gateways)

    # Update subscriber telemetry from latest evaluation
    sub.assigned_satellite_id = sat.id
    sub.elevation_angle_deg = ev["look"].elevation_deg
    sub.link_margin_db = ev["worst_margin_db"]
    sub.received_power_dbw = ev["uplink"].received_power_dbw
    sub.communication_status = ev["communication_status"]

    # Determine priority transparently unless manually overridden
    location_avail = req.share_gps and sub.location_status != "unknown"
    if req.manual_priority:
        priority_code = req.manual_priority
        priority_score = {"P1": 95.0, "P2": 70.0, "P3": 45.0, "P4": 20.0}[priority_code]
        priority_rationale = f"Manual operator override to {priority_code}."
        overridden = True
    else:
        priority_code, priority_score, priority_rationale = compute_emergency_priority(
            emergency_type=req.emergency_type,
            reported_severity=req.reported_severity,
            waiting_minutes=0.0,
            battery_percent=sub.battery_percent,
            communication_status=ev["communication_status"],
            location_available=location_avail,
        )
        overridden = False

    # Count current queue / active transmissions for congestion ratio
    capacity = disaster.satellite_channel_capacity if disaster else sat.max_subscribers
    active_load = (
        db.query(EmergencyRequest)
        .filter(EmergencyRequest.transmission_status.in_(["Queued", "Transmitting", "Retrying"]))
        .count()
    )
    congestion_ratio = (active_load + 1) / max(1, capacity)

    count_existing = db.query(EmergencyRequest).count()
    request_code = f"SOS-{utcnow().strftime('%y%m')}-{count_existing + 1:04d}"

    emerg_req = EmergencyRequest(
        request_code=request_code,
        subscriber_id=sub.id,
        disaster_scenario_id=disaster.id if disaster else None,
        emergency_type=req.emergency_type,
        message_text=req.message_text,
        latitude=sub.latitude,
        longitude=sub.longitude,
        location_available=location_avail,
        reported_severity=req.reported_severity,
        priority_code=priority_code,
        priority_score=priority_score,
        priority_overridden=overridden,
        priority_rationale=priority_rationale,
        transmission_status="Pending",
        rescue_workflow_status="SOS Received",
        retry_count=0,
        max_retries=req.max_retries,
        message_size_bytes=req.message_size_bytes,
    )
    db.add(emerg_req)
    db.flush()

    log = _attempt_transmission(
        db=db,
        emerg_req=emerg_req,
        sub=sub,
        sat=sat,
        ev=ev,
        message_type=req.message_type,
        congestion_ratio=congestion_ratio,
        seed=run.random_seed,
    )

    if req.message_type == "SOS":
        sub.emergency_status = "SOS Active"
        sub.emergency_priority = priority_code
        sub.rescue_status = "SOS Received"

    db.commit()
    db.refresh(emerg_req)
    db.refresh(log)
    return emerg_req, log


def _attempt_transmission(
    *,
    db: Session,
    emerg_req: EmergencyRequest,
    sub: Subscriber,
    sat: Satellite,
    ev: dict,
    message_type: str,
    congestion_ratio: float,
    seed: int,
) -> CommunicationLog:
    """Attempt single satellite transmission; buffer in store-and-forward queue or trigger retries if impaired."""
    attempt_num = emerg_req.retry_count + 1
    uplink_res = ev["uplink"]
    downlink_res = ev["downlink"]
    gw = ev["gateway"]
    gw_res = ev["gateway_result"]
    comm_status = ev["communication_status"]

    tx_time_ms = ((emerg_req.message_size_bytes * 8.0) / sat.data_rate_bps) * 1000.0
    gw_delay_ms = gw_res.propagation_delay_ms if gw_res else 0.0
    total_prop_delay_ms = uplink_res.propagation_delay_ms + gw_delay_ms

    # Hard physical / architectural blocks -> store-and-forward queue or failure
    if comm_status == "Out of Coverage":
        reason = f"Subscriber outside satellite visibility (elevation {ev['look'].elevation_deg:.1f}° < {sat.min_elevation_deg:.1f}°). Buffered in store-and-forward queue."
        if emerg_req.retry_count < emerg_req.max_retries:
            tx_status = "Queued"
        else:
            tx_status = "Failed"
        emerg_req.transmission_status = tx_status
        pep = 1.0
        delivered = False
    elif comm_status == "No Gateway":
        reason = "No operational ground gateway visible to satellite. Buffered in store-and-forward queue."
        if emerg_req.retry_count < emerg_req.max_retries:
            tx_status = "Queued"
        else:
            tx_status = "Failed"
        emerg_req.transmission_status = tx_status
        pep = 1.0
        delivered = False
    elif comm_status == "Failed":
        reason = "; ".join(uplink_res.failure_reasons or downlink_res.failure_reasons) or "Link margin below decoding threshold."
        if emerg_req.retry_count < emerg_req.max_retries:
            tx_status = "Retrying"
        else:
            tx_status = "Failed"
        emerg_req.transmission_status = tx_status
        pep = 1.0
        delivered = False
    elif congestion_ratio > 1.35:
        reason = f"Satellite channel congestion ({congestion_ratio*100:.0f}% load > 135% burst limit). Queued for next TDMA frame."
        tx_status = "Queued" if emerg_req.retry_count < emerg_req.max_retries else "Failed"
        emerg_req.transmission_status = tx_status
        pep = min(0.95, congestion_ratio - 0.5)
        delivered = False
    else:
        # Operational link: evaluate educational AWGN packet error probability
        limiting_eb_n0 = min(uplink_res.eb_n0_db, downlink_res.eb_n0_db)
        pep = compute_educational_packet_error_prob(limiting_eb_n0, emerg_req.message_size_bytes, congestion_ratio)
        rng = random.Random(seed * 1009 + emerg_req.id * 37 + attempt_num)
        roll = rng.random()
        if roll >= pep:
            delivered = True
            tx_status = "Delivered"
            reason = None
            emerg_req.transmission_status = "Delivered"
        else:
            delivered = False
            reason = f"Channel packet error / congestion drop (educational PEP={pep:.3f})."
            tx_status = "Retrying" if emerg_req.retry_count < emerg_req.max_retries else "Failed"
            emerg_req.transmission_status = tx_status

    hop_trace = _build_hop_trace(
        sub=sub,
        sat=sat,
        gw=gw,
        delivered=delivered,
        status=tx_status,
        uplink_delay_ms=uplink_res.propagation_delay_ms,
        gw_delay_ms=gw_delay_ms,
        tx_time_ms=tx_time_ms,
        reason=reason,
    )

    log = CommunicationLog(
        subscriber_id=sub.id,
        emergency_request_id=emerg_req.id,
        satellite_id=sat.id,
        gateway_id=gw.id if gw else None,
        message_type=message_type,
        payload_preview=emerg_req.message_text[:250],
        message_size_bytes=emerg_req.message_size_bytes,
        status=tx_status,
        uplink_margin_db=uplink_res.link_margin_db,
        downlink_margin_db=downlink_res.link_margin_db,
        propagation_delay_ms=round(total_prop_delay_ms, 3),
        transmission_time_ms=round(tx_time_ms, 3),
        packet_error_prob=pep,
        attempt_number=attempt_num,
        failure_reason=reason,
        hop_trace_json=hop_trace,
    )
    db.add(log)
    return log


def retry_emergency_request(db: Session, emerg_req: EmergencyRequest) -> CommunicationLog:
    """Manually or automatically retry a Queued/Retrying/Failed emergency message."""
    sub = db.query(Subscriber).filter(Subscriber.id == emerg_req.subscriber_id).first()
    sat = get_active_satellite(db)
    disaster = get_active_disaster(db)
    gateways = db.query(GroundGateway).all()
    run = get_or_create_sim_run(db)
    assert sub is not None and sat is not None

    ev = evaluate_subscriber_links(db, sub, sat, disaster, gateways)
    capacity = disaster.satellite_channel_capacity if disaster else sat.max_subscribers
    active_load = (
        db.query(EmergencyRequest)
        .filter(EmergencyRequest.transmission_status.in_(["Queued", "Transmitting", "Retrying"]))
        .count()
    )
    congestion_ratio = max(1, active_load) / max(1, capacity)

    if emerg_req.transmission_status == "Failed" or emerg_req.retry_count >= emerg_req.max_retries:
        # Allow operator manual retry on a failed message by granting 1 extra retry budget
        emerg_req.max_retries = emerg_req.retry_count + 1
    emerg_req.retry_count += 1

    log = _attempt_transmission(
        db=db,
        emerg_req=emerg_req,
        sub=sub,
        sat=sat,
        ev=ev,
        message_type="SOS",
        congestion_ratio=congestion_ratio,
        seed=run.random_seed,
    )
    db.commit()
    db.refresh(emerg_req)
    db.refresh(log)
    return log


def step_simulation(db: Session, base_dt_seconds: float = 15.0) -> dict:
    """Advance centralized simulation by one time step: orbit, subscriber positions, retries, and SOS queue."""
    run = get_or_create_sim_run(db)
    sat = get_active_satellite(db)
    disaster = get_active_disaster(db)
    if sat is None:
        return {"error": "No active satellite"}

    dt = base_dt_seconds * run.speed_multiplier
    run.elapsed_sim_seconds += dt
    run.tick_count += 1

    new_lat, new_lon, new_phase = advance_simplified_orbit(
        orbit_type=sat.orbit_type,
        altitude_km=sat.altitude_km,
        inclination_deg=sat.inclination_deg,
        initial_lat_deg=sat.initial_latitude_deg,
        initial_lon_deg=sat.initial_longitude_deg,
        current_phase_deg=sat.orbital_phase_deg,
        dt_seconds=dt,
        total_elapsed_seconds=run.elapsed_sim_seconds,
    )
    sat.latitude_deg = new_lat
    sat.longitude_deg = new_lon
    sat.orbital_phase_deg = new_phase

    # Slight realistic battery drain and optional evacuation drift for subscribers in disaster zone
    rng = random.Random(run.random_seed + run.tick_count)
    subscribers = db.query(Subscriber).order_by(Subscriber.id.asc()).all()
    for sub in subscribers:
        if sub.emergency_status == "SOS Active":
            sub.battery_percent = max(1.0, round(sub.battery_percent - 0.35, 2))
        elif sub.in_disaster_zone:
            sub.battery_percent = max(5.0, round(sub.battery_percent - 0.1, 2))
            if run.tick_count % 3 == 0 and sub.location_status == "current_reported":
                sub.latitude = round(sub.latitude + rng.uniform(-0.004, 0.004), 5)
                sub.longitude = round(sub.longitude + rng.uniform(-0.004, 0.004), 5)
                sub.last_location_update = utcnow()
                db.add(
                    LocationHistory(
                        subscriber_id=sub.id,
                        latitude=sub.latitude,
                        longitude=sub.longitude,
                        accuracy_m=sub.location_accuracy_m,
                        location_status=sub.location_status,
                        source="auto_sim_drift",
                    )
                )

    db.flush()
    net_summary = recompute_network_state(db)

    # Process store-and-forward queue for Queued / Retrying messages
    pending_msgs = (
        db.query(EmergencyRequest)
        .filter(EmergencyRequest.transmission_status.in_(["Queued", "Retrying"]))
        .all()
    )
    retried = 0
    delivered_from_queue = 0
    gateways = db.query(GroundGateway).all()
    capacity = disaster.satellite_channel_capacity if disaster else sat.max_subscribers
    congestion_ratio = max(1, len(pending_msgs)) / max(1, capacity)

    for req in pending_msgs:
        sub = db.query(Subscriber).filter(Subscriber.id == req.subscriber_id).first()
        if sub is None:
            continue
        ev = evaluate_subscriber_links(db, sub, sat, disaster, gateways)
        if ev["communication_status"] in {"Reliable", "Marginal"} or req.transmission_status == "Retrying":
            req.retry_count += 1
            log = _attempt_transmission(
                db=db,
                emerg_req=req,
                sub=sub,
                sat=sat,
                ev=ev,
                message_type="SOS",
                congestion_ratio=congestion_ratio,
                seed=run.random_seed,
            )
            retried += 1
            if log.status == "Delivered":
                delivered_from_queue += 1

    # Optionally trigger a simulated SOS inside active disaster zone based on sos_generation_rate_per_min
    generated_sos = 0
    if disaster is not None and disaster.sos_generation_rate_per_min > 0:
        prob = min(0.75, (disaster.sos_generation_rate_per_min / 60.0) * dt * 0.25)
        candidates = [s for s in subscribers if s.in_disaster_zone and s.emergency_status == "Normal"]
        if candidates and rng.random() < prob:
            chosen = rng.choice(candidates)
            sos_types = {
                "Flood": "Evacuation request",
                "Earthquake": "Trapped person",
                "Cyclone": "Infrastructure damage",
                "Landslide": "Trapped person",
                "Forest fire": "Evacuation request",
            }
            e_type = sos_types.get(disaster.disaster_type, "Medical emergency")
            transmit_emergency_message(
                db,
                EmergencySOSCreate(
                    subscriber_id=chosen.id,
                    emergency_type=e_type,  # type: ignore[arg-type]
                    message_text=f"[AUTO-SIM] {disaster.disaster_type} emergency reported near {chosen.region_name}.",
                    reported_severity="Critical" if disaster.severity == "Critical" else "High",
                    share_gps=True,
                ),
            )
            generated_sos = 1

    db.commit()
    return {
        "tick": run.tick_count,
        "elapsed_sim_seconds": round(run.elapsed_sim_seconds, 2),
        "satellite_lat": sat.latitude_deg,
        "satellite_lon": sat.longitude_deg,
        "retried_queued": retried,
        "delivered_from_queue": delivered_from_queue,
        "generated_sos": generated_sos,
        "network": net_summary,
    }


def reset_simulation(db: Session) -> SimulationRun:
    """Reset simulation clock and restore active satellite to its initial sub-satellite coordinates."""
    run = get_or_create_sim_run(db)
    sat = get_active_satellite(db)
    if sat is not None:
        sat.latitude_deg = sat.initial_latitude_deg
        sat.longitude_deg = sat.initial_longitude_deg
        sat.orbital_phase_deg = 0.0
    run.status = "Paused"
    run.elapsed_sim_seconds = 0.0
    run.tick_count = 0
    db.commit()
    recompute_network_state(db)
    db.refresh(run)
    return run


def get_coverage_snapshot(db: Session) -> dict:
    """Return full geographical snapshot for Leaflet / fallback map rendering."""
    sat = get_active_satellite(db)
    disaster = get_active_disaster(db)
    gateways = db.query(GroundGateway).order_by(GroundGateway.id.asc()).all()
    subscribers = db.query(Subscriber).order_by(Subscriber.id.asc()).all()
    teams = db.query(RescueTeam).order_by(RescueTeam.id.asc()).all()

    footprint = (
        compute_footprint_polygon(
            sat_lat_deg=sat.latitude_deg,
            sat_lon_deg=sat.longitude_deg,
            sat_alt_km=sat.altitude_km,
            min_elevation_deg=sat.min_elevation_deg,
        )
        if sat
        else None
    )

    return {
        "satellite": sat,
        "footprint": footprint,
        "disaster": disaster,
        "gateways": gateways,
        "subscribers": subscribers,
        "rescue_teams": teams,
        "visibility_note": "Connectivity computed strictly from spherical Earth geometry, subscriber coordinates, satellite position, minimum elevation angle, and directional link budgets.",
    }
