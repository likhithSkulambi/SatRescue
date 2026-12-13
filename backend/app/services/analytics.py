"""Live Database-Driven Simulation Analytics and Dashboard KPIs."""

from sqlalchemy.orm import Session

from app.models import (
    CommunicationLog,
    DisasterScenario,
    EmergencyRequest,
    GroundGateway,
    LinkBudgetRecord,
    RescueAssignment,
    RescueTeam,
    Satellite,
    SimulationRun,
    Subscriber,
)
from app.services.link_budget import compare_orbits
from app.schemas import OrbitComparisonRequest
from app.services.simulation_engine import get_active_disaster, get_active_satellite, get_or_create_sim_run


def compute_dashboard_overview(db: Session) -> dict:
    """Compute all Overview Dashboard KPIs strictly from SQLite records and simulation engine."""
    subscribers = db.query(Subscriber).all()
    sos_requests = db.query(EmergencyRequest).order_by(EmergencyRequest.created_at.desc()).all()
    comm_logs = db.query(CommunicationLog).order_by(CommunicationLog.created_at.desc()).all()
    teams = db.query(RescueTeam).all()
    gateways = db.query(GroundGateway).all()
    sat = get_active_satellite(db)
    disaster = get_active_disaster(db)
    run = get_or_create_sim_run(db)

    total_subs = len(subscribers)
    active_conns = sum(1 for s in subscribers if s.communication_status in {"Reliable", "Marginal"})
    outside_cov = sum(1 for s in subscribers if s.communication_status == "Out of Coverage")
    without_comm = sum(1 for s in subscribers if s.communication_status in {"Out of Coverage", "Failed", "No Gateway"})
    terrestrial_up = sum(1 for s in subscribers if s.terrestrial_signal_available)
    terrestrial_pct = round((terrestrial_up / total_subs) * 100.0, 1) if total_subs else 100.0

    margins = [s.link_margin_db for s in subscribers if s.link_margin_db is not None]
    rx_powers = [s.received_power_dbw for s in subscribers if s.received_power_dbw is not None]
    avg_margin = round(sum(margins) / len(margins), 2) if margins else 0.0
    avg_rx_power = round(sum(rx_powers) / len(rx_powers), 2) if rx_powers else 0.0

    delays = [c.propagation_delay_ms for c in comm_logs if c.propagation_delay_ms is not None]
    avg_delay = round(sum(delays) / len(delays), 2) if delays else (
        round((sat.altitude_km * 1000.0 / 299_792_458.0) * 1000.0 * 2.0, 2) if sat else 0.0
    )

    active_sos = sum(1 for r in sos_requests if r.rescue_workflow_status != "Resolved")
    critical_sos = sum(1 for r in sos_requests if r.priority_code == "P1" and r.rescue_workflow_status != "Resolved")

    total_logs = len(comm_logs)
    delivered_logs = sum(1 for c in comm_logs if c.status in {"Delivered", "Acknowledged"})
    failed_logs = sum(1 for c in comm_logs if c.status == "Failed")
    queued_logs = sum(1 for c in comm_logs if c.status in {"Queued", "Retrying"})
    comm_success_pct = round((delivered_logs / total_logs) * 100.0, 1) if total_logs else (
        round((active_conns / total_subs) * 100.0, 1) if total_subs else 0.0
    )

    avail_teams = sum(1 for t in teams if t.availability == "Available")
    op_gateways = sum(1 for g in gateways if g.is_operational and g.backhaul_available)

    # Status distribution for charts
    comm_status_counts: dict[str, int] = {}
    for s in subscribers:
        comm_status_counts[s.communication_status] = comm_status_counts.get(s.communication_status, 0) + 1

    priority_counts = {"P1": 0, "P2": 0, "P3": 0, "P4": 0}
    for r in sos_requests:
        if r.priority_code in priority_counts:
            priority_counts[r.priority_code] += 1

    recent_activities = [
        {
            "id": r.id,
            "request_code": r.request_code,
            "subscriber_id": r.subscriber_id,
            "emergency_type": r.emergency_type,
            "priority_code": r.priority_code,
            "transmission_status": r.transmission_status,
            "rescue_workflow_status": r.rescue_workflow_status,
            "message_text": r.message_text,
            "created_at": r.created_at.isoformat(),
        }
        for r in sos_requests[:8]
    ]

    return {
        "kpis": {
            "total_subscribers": total_subs,
            "active_satellite_connections": active_conns,
            "subscribers_outside_coverage": outside_cov,
            "subscribers_without_communication": without_comm,
            "active_sos_requests": active_sos,
            "critical_emergency_requests": critical_sos,
            "successful_communication_pct": comm_success_pct,
            "avg_link_margin_db": avg_margin,
            "avg_signal_strength_dbw": avg_rx_power,
            "avg_communication_delay_ms": avg_delay,
            "available_rescue_teams": avail_teams,
            "total_rescue_teams": len(teams),
            "operational_gateways": op_gateways,
            "total_gateways": len(gateways),
            "terrestrial_network_availability_pct": terrestrial_pct,
            "total_messages_logged": total_logs,
            "delivered_messages": delivered_logs,
            "failed_messages": failed_logs,
            "queued_messages": queued_logs,
        },
        "active_satellite": {
            "id": sat.id,
            "name": sat.name,
            "orbit_type": sat.orbit_type,
            "altitude_km": sat.altitude_km,
            "latitude_deg": sat.latitude_deg,
            "longitude_deg": sat.longitude_deg,
        }
        if sat
        else None,
        "current_disaster": {
            "id": disaster.id,
            "name": disaster.name,
            "disaster_type": disaster.disaster_type,
            "severity": disaster.severity,
            "terrestrial_outage_pct": disaster.terrestrial_outage_pct,
        }
        if disaster
        else None,
        "simulation_run": {
            "status": run.status,
            "speed_multiplier": run.speed_multiplier,
            "elapsed_sim_seconds": round(run.elapsed_sim_seconds, 1),
            "tick_count": run.tick_count,
            "random_seed": run.random_seed,
        },
        "comm_status_distribution": [{"status": k, "count": v} for k, v in comm_status_counts.items()],
        "priority_distribution": [{"priority": k, "count": v} for k, v in priority_counts.items()],
        "recent_activities": recent_activities,
        "simulation_disclaimer": "All telemetry, subscriber records, and emergency alerts shown above are simulated academic data.",
    }


def compute_detailed_analytics(db: Session) -> dict:
    """Compute detailed analytics (Section 13) from persisted database records."""
    overview = compute_dashboard_overview(db)
    subscribers = db.query(Subscriber).all()
    sos_requests = db.query(EmergencyRequest).all()
    comm_logs = db.query(CommunicationLog).all()
    assignments = db.query(RescueAssignment).all()
    sat = get_active_satellite(db)
    disaster = get_active_disaster(db)

    total_sos = len(sos_requests)
    resolved_sos = sum(1 for r in sos_requests if r.rescue_workflow_status == "Resolved")
    rescue_completion_pct = round((resolved_sos / total_sos) * 100.0, 1) if total_sos else 0.0

    response_times = [r.simulated_response_time_s for r in sos_requests if r.simulated_response_time_s is not None]
    avg_response_time_s = round(sum(response_times) / len(response_times), 1) if response_times else None

    # Link margin distribution buckets across subscribers
    buckets = {"< 0 dB (Failed)": 0, "0 to < 3 dB (Marginal)": 0, "3 to < 10 dB (Good)": 0, ">= 10 dB (Excellent)": 0}
    for sub in subscribers:
        m = sub.link_margin_db
        if m is None or sub.communication_status == "Out of Coverage":
            buckets["< 0 dB (Failed)"] += 1
        elif m < 0:
            buckets["< 0 dB (Failed)"] += 1
        elif m < 3.0:
            buckets["0 to < 3 dB (Marginal)"] += 1
        elif m < 10.0:
            buckets["3 to < 10 dB (Good)"] += 1
        else:
            buckets[">= 10 dB (Excellent)"] += 1

    capacity = disaster.satellite_channel_capacity if disaster else (sat.max_subscribers if sat else 100)
    active_queue = sum(1 for r in sos_requests if r.transmission_status in {"Queued", "Retrying", "Transmitting"})
    congestion_pct = round((active_queue / max(1, capacity)) * 100.0, 1)

    total_subs = len(subscribers)
    covered_subs = sum(1 for s in subscribers if s.communication_status != "Out of Coverage")
    coverage_pct = round((covered_subs / total_subs) * 100.0, 1) if total_subs else 0.0

    orbit_perf = compare_orbits(
        OrbitComparisonRequest(
            frequency_ghz=sat.uplink_freq_ghz if sat else 1.621,
            elevation_angle_deg=25.0,
            tx_power_watts=2.0,
            tx_antenna_gain_dbi=0.0,
            rx_antenna_gain_dbi=sat.rx_antenna_gain_dbi if sat else 14.0,
            data_rate_bps=sat.data_rate_bps if sat else 9600.0,
        )
    )

    saved_experiments = (
        db.query(LinkBudgetRecord).order_by(LinkBudgetRecord.created_at.desc()).limit(20).all()
    )

    return {
        "overview": overview,
        "metrics": {
            "total_sos_messages": total_sos,
            "successful_transmissions": sum(1 for c in comm_logs if c.status in {"Delivered", "Acknowledged"}),
            "failed_transmissions": sum(1 for c in comm_logs if c.status == "Failed"),
            "queued_or_retrying_transmissions": sum(1 for c in comm_logs if c.status in {"Queued", "Retrying"}),
            "message_delivery_rate_pct": overview["kpis"]["successful_communication_pct"],
            "avg_end_to_end_delay_ms": overview["kpis"]["avg_communication_delay_ms"],
            "satellite_coverage_pct": coverage_pct,
            "subscribers_without_comm": overview["kpis"]["subscribers_without_communication"],
            "network_congestion_pct": congestion_pct,
            "rescue_completion_pct": rescue_completion_pct,
            "avg_simulated_response_time_s": avg_response_time_s,
            "total_rescue_assignments": len(assignments),
        },
        "link_margin_distribution": [{"bucket": k, "count": v} for k, v in buckets.items()],
        "orbit_performance_comparison": orbit_perf,
        "saved_experiments": [
            {
                "id": e.id,
                "experiment_name": e.experiment_name,
                "is_baseline": e.is_baseline,
                "uplink_margin_db": e.uplink_margin_db,
                "downlink_margin_db": e.downlink_margin_db,
                "end_to_end_margin_db": e.end_to_end_margin_db,
                "overall_status": e.overall_status,
                "created_at": e.created_at.isoformat(),
            }
            for e in saved_experiments
        ],
        "disclaimer": "Analytical summary derived from simulated SQLite records; not field operational measurements.",
    }
