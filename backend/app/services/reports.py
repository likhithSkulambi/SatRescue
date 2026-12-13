"""Export & Academic PDF Simulation Summary Report Generator (ReportLab)."""

import csv
from datetime import datetime, timezone
import io
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    CommunicationLog,
    EmergencyRequest,
    LinkBudgetRecord,
    RescueAssignment,
    Subscriber,
)
from app.services.analytics import compute_detailed_analytics
from app.services.link_budget import compute_link_budget
from app.schemas import LinkParametersInput
from app.services.simulation_engine import get_active_disaster, get_active_satellite


def _mask_identifier(raw_id: str) -> str:
    """Mask fictional phone identifier tail for privacy demonstration in CSV exports."""
    if not settings.MASK_EXPORT_IDENTIFIERS or len(raw_id) <= 4:
        return raw_id
    return f"{raw_id[:-4]}XXXX"


def export_subscribers_csv(db: Session, mask_identifiers: bool = True) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "subscriber_code",
            "name",
            "phone_identifier",
            "region_name",
            "latitude",
            "longitude",
            "location_accuracy_m",
            "location_status",
            "battery_percent",
            "communication_status",
            "link_margin_db",
            "received_power_dbw",
            "elevation_angle_deg",
            "terrestrial_signal_available",
            "in_disaster_zone",
            "emergency_status",
            "emergency_priority",
            "rescue_status",
            "last_location_update",
        ]
    )
    subs = db.query(Subscriber).order_by(Subscriber.id.asc()).all()
    for s in subs:
        pid = _mask_identifier(s.phone_identifier) if mask_identifiers else s.phone_identifier
        writer.writerow(
            [
                s.subscriber_code,
                s.name,
                pid,
                s.region_name,
                s.latitude,
                s.longitude,
                s.location_accuracy_m,
                s.location_status,
                s.battery_percent,
                s.communication_status,
                s.link_margin_db,
                s.received_power_dbw,
                s.elevation_angle_deg,
                s.terrestrial_signal_available,
                s.in_disaster_zone,
                s.emergency_status,
                s.emergency_priority,
                s.rescue_status,
                s.last_location_update.isoformat(),
            ]
        )
    return buf.getvalue()


def export_comm_logs_csv(db: Session) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "subscriber_id",
            "emergency_request_id",
            "message_type",
            "status",
            "uplink_margin_db",
            "downlink_margin_db",
            "propagation_delay_ms",
            "transmission_time_ms",
            "packet_error_prob",
            "attempt_number",
            "failure_reason",
            "created_at",
        ]
    )
    logs = db.query(CommunicationLog).order_by(CommunicationLog.created_at.desc()).all()
    for c in logs:
        writer.writerow(
            [
                c.id,
                c.subscriber_id,
                c.emergency_request_id,
                c.message_type,
                c.status,
                c.uplink_margin_db,
                c.downlink_margin_db,
                c.propagation_delay_ms,
                c.transmission_time_ms,
                c.packet_error_prob,
                c.attempt_number,
                c.failure_reason or "",
                c.created_at.isoformat(),
            ]
        )
    return buf.getvalue()


def export_rescue_assignments_csv(db: Session) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "assignment_id",
            "emergency_request_id",
            "rescue_team_id",
            "straight_line_distance_km",
            "status",
            "notes",
            "assigned_at",
            "resolved_at",
        ]
    )
    rows = db.query(RescueAssignment).order_by(RescueAssignment.assigned_at.desc()).all()
    for r in rows:
        writer.writerow(
            [
                r.id,
                r.emergency_request_id,
                r.rescue_team_id,
                r.straight_line_distance_km,
                r.status,
                r.notes or "",
                r.assigned_at.isoformat(),
                r.resolved_at.isoformat() if r.resolved_at else "",
            ]
        )
    return buf.getvalue()


def generate_pdf_summary(db: Session) -> bytes:
    """Build a comprehensive academic PDF simulation report using ReportLab."""
    analytics = compute_detailed_analytics(db)
    sat = get_active_satellite(db)
    disaster = get_active_disaster(db)
    experiments = db.query(LinkBudgetRecord).order_by(LinkBudgetRecord.created_at.desc()).limit(5).all()
    sos_list = db.query(EmergencyRequest).order_by(EmergencyRequest.created_at.desc()).limit(8).all()

    # Compute current satellite link budget at nominal 25 deg elevation
    nominal_link = compute_link_budget(
        LinkParametersInput(
            frequency_ghz=sat.uplink_freq_ghz if sat else 1.621,
            tx_power_watts=1.5,
            tx_antenna_gain_dbi=0.0,
            rx_antenna_gain_dbi=sat.rx_antenna_gain_dbi if sat else 14.0,
            satellite_altitude_km=sat.altitude_km if sat else 780.0,
            elevation_angle_deg=25.0,
            min_elevation_angle_deg=sat.min_elevation_deg if sat else 10.0,
            atmospheric_attenuation_db=disaster.atmospheric_attenuation_db if disaster else 0.4,
            rain_attenuation_db=disaster.rain_attenuation_db if disaster else 0.2,
            obstruction_loss_db=disaster.obstruction_loss_db if disaster else 1.5,
            system_noise_temp_k=sat.system_noise_temp_k if sat else 500.0,
            bandwidth_hz=sat.bandwidth_hz if sat else 25000.0,
            data_rate_bps=sat.data_rate_bps if sat else 9600.0,
            required_eb_n0_db=sat.required_eb_n0_db if sat else 6.5,
            receiver_sensitivity_dbw=sat.receiver_sensitivity_dbw if sat else -156.0,
        )
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title="SatRescue Simulation Summary Report",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SatTitle",
        parent=styles["Heading1"],
        fontSize=17,
        textColor=colors.HexColor("#0f2942"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "SatH2",
        parent=styles["Heading2"],
        fontSize=12.5,
        textColor=colors.HexColor("#0369a1"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle("SatBody", parent=styles["Normal"], fontSize=9.2, leading=13)
    mono_style = ParagraphStyle("SatMono", parent=styles["Code"], fontSize=8.2, leading=11)

    story = []
    story.append(Paragraph("SatRescue – Satellite-Phone Emergency Network", title_style))
    story.append(
        Paragraph(
            f"<b>Academic Engineering Simulation Summary</b> | Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            body_style,
        )
    )
    story.append(Spacer(1, 8))

    # 1. Simulation Configuration
    story.append(Paragraph("1. Active Satellite & Disaster Configuration", h2_style))
    cfg_rows = [
        ["Parameter", "Active Value", "Disaster Scenario", "Scenario Value"],
        [
            "Satellite Name / Orbit",
            f"{sat.name} ({sat.orbit_type})" if sat else "N/A",
            "Scenario Name",
            disaster.name if disaster else "Clear Sky Baseline",
        ],
        [
            "Altitude / Inclination",
            f"{sat.altitude_km} km / {sat.inclination_deg}°" if sat else "N/A",
            "Disaster Type / Severity",
            f"{disaster.disaster_type} ({disaster.severity})" if disaster else "None",
        ],
        [
            "Uplink / Downlink Freq",
            f"{sat.uplink_freq_ghz} / {sat.downlink_freq_ghz} GHz" if sat else "N/A",
            "Terrestrial Outage %",
            f"{disaster.terrestrial_outage_pct}%" if disaster else "0%",
        ],
        [
            "Data Rate / Bandwidth",
            f"{sat.data_rate_bps} bps / {sat.bandwidth_hz} Hz" if sat else "N/A",
            "Atm / Rain / Obs Loss",
            f"{disaster.atmospheric_attenuation_db} / {disaster.rain_attenuation_db} / {disaster.obstruction_loss_db} dB"
            if disaster
            else "0.4 / 0.2 / 1.0 dB",
        ],
    ]
    t_cfg = Table(cfg_rows, colWidths=[3.8 * cm, 4.8 * cm, 4.0 * cm, 4.8 * cm])
    t_cfg.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2942")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(t_cfg)

    # 2. Mathematical Formulas & Reference Link Budget
    story.append(Paragraph("2. Link Budget Equations & Calculated Results (Nominal 25° Elevation)", h2_style))
    story.append(
        Paragraph(
            "d = sqrt((R+h)^2 - R^2 cos^2(E)) - R sin(E) | "
            "FSPL = 92.45 + 20 log10(f_GHz) + 20 log10(d_km) | "
            "Pr = EIRP + Grx - Lprop - Lrx | "
            "Eb/N0 = Pr - 10 log10(kT) - 10 log10(Rb) | "
            "Margin = Eb/N0 - Required Eb/N0",
            mono_style,
        )
    )
    story.append(Spacer(1, 4))
    lb_rows = [
        ["Metric", "Value", "Unit", "Metric", "Value", "Unit"],
        ["Slant Range (d)", f"{nominal_link.slant_range_km:.2f}", "km", "FSPL", f"{nominal_link.fspl_db:.2f}", "dB"],
        ["EIRP", f"{nominal_link.eirp_dbw:.2f}", "dBW", "Total Prop Loss", f"{nominal_link.total_propagation_loss_db:.2f}", "dB"],
        ["Received Power (Pr)", f"{nominal_link.received_power_dbw:.2f}", "dBW", "Noise Power (N)", f"{nominal_link.noise_power_dbw:.2f}", "dBW"],
        ["C/N0", f"{nominal_link.cn0_db_hz:.2f}", "dB-Hz", "Available Eb/N0", f"{nominal_link.eb_n0_db:.2f}", "dB"],
        ["Link Margin", f"{nominal_link.link_margin_db:+.2f}", "dB", "Prop. Delay", f"{nominal_link.propagation_delay_ms:.2f}", "ms"],
        ["G/T", f"{nominal_link.g_over_t_db_k:.2f}", "dB/K", "Status", nominal_link.status, "-"],
    ]
    t_lb = Table(lb_rows, colWidths=[3.4 * cm, 2.3 * cm, 1.5 * cm, 3.4 * cm, 2.3 * cm, 1.5 * cm])
    t_lb.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0369a1")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f9ff")]),
            ]
        )
    )
    story.append(t_lb)

    # 3. Embedded Vector Chart: LEO vs MEO vs GEO Link Margin & Delay
    story.append(Paragraph("3. Engineering Graph: LEO vs MEO vs GEO Orbit Comparison", h2_style))
    orbit_data = analytics["orbit_performance_comparison"]
    drawing = Drawing(450, 155)
    chart = VerticalBarChart()
    chart.x = 45
    chart.y = 25
    chart.height = 105
    chart.width = 370
    chart.data = [
        [row["typical_payload_margin_db"] for row in orbit_data],
        [min(150.0, row["one_way_delay_ms"]) for row in orbit_data],
    ]
    chart.categoryAxis.categoryNames = [f"{r['orbit_type']} ({int(r['altitude_km'])} km)" for r in orbit_data]
    chart.valueAxis.valueMin = -15
    chart.valueAxis.valueMax = 150
    chart.bars[0].fillColor = colors.HexColor("#0284c7")
    chart.bars[1].fillColor = colors.HexColor("#f59e0b")
    drawing.add(chart)
    drawing.add(String(50, 140, "Blue: Link Margin (dB) | Amber: One-Way Propagation Delay (ms)", fontSize=8, fillColor=colors.HexColor("#334155")))
    story.append(drawing)

    # 4. Network Communication & Rescue Statistics
    story.append(Paragraph("4. Network Communication & Rescue Analytics", h2_style))
    kpis = analytics["overview"]["kpis"]
    m = analytics["metrics"]
    stat_rows = [
        ["Statistic", "Value", "Statistic", "Value"],
        ["Registered Subscribers", str(kpis["total_subscribers"]), "Satellite Coverage %", f"{m['satellite_coverage_pct']}%"],
        ["Active Sat Connections", str(kpis["active_satellite_connections"]), "Terrestrial Availability %", f"{kpis['terrestrial_network_availability_pct']}%"],
        ["Total SOS Messages", str(m["total_sos_messages"]), "Message Delivery Rate %", f"{m['message_delivery_rate_pct']}%"],
        ["Avg Link Margin", f"{kpis['avg_link_margin_db']} dB", "Avg End-to-End Delay", f"{m['avg_end_to_end_delay_ms']} ms"],
        ["Rescue Completion %", f"{m['rescue_completion_pct']}%", "Available Rescue Teams", f"{kpis['available_rescue_teams']}/{kpis['total_rescue_teams']}"],
    ]
    t_stat = Table(stat_rows, colWidths=[4.4 * cm, 3.8 * cm, 4.6 * cm, 3.8 * cm])
    t_stat.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2942")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ]
        )
    )
    story.append(t_stat)

    if experiments:
        story.append(Paragraph("5. Saved Experiment Baselines", h2_style))
        exp_rows = [["Experiment", "Uplink Margin", "Downlink Margin", "End-to-End", "Status"]]
        for e in experiments:
            exp_rows.append(
                [
                    e.experiment_name[:38],
                    f"{e.uplink_margin_db:+.2f} dB",
                    f"{e.downlink_margin_db:+.2f} dB",
                    f"{e.end_to_end_margin_db:+.2f} dB",
                    e.overall_status,
                ]
            )
        t_exp = Table(exp_rows, colWidths=[6.6 * cm, 2.6 * cm, 2.6 * cm, 2.6 * cm, 2.4 * cm])
        t_exp.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ]
            )
        )
        story.append(t_exp)

    if sos_list:
        story.append(Paragraph("6. Recent Emergency Requests", h2_style))
        sos_rows = [["Code", "Type", "Priority", "Tx Status", "Rescue Workflow"]]
        for r in sos_list[:5]:
            sos_rows.append([r.request_code, r.emergency_type, r.priority_code, r.transmission_status, r.rescue_workflow_status])
        t_sos = Table(sos_rows, colWidths=[2.8 * cm, 4.4 * cm, 2.0 * cm, 3.2 * cm, 4.2 * cm])
        t_sos.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#991b1b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ]
            )
        )
        story.append(t_sos)

    # Findings, Conclusion, Assumptions
    story.append(Paragraph("7. Engineering Findings & Conclusion", h2_style))
    story.append(
        Paragraph(
            f"Under the evaluated configuration ({sat.name if sat else 'LEO'}, elevation 25°), free-space spreading loss "
            f"of {nominal_link.fspl_db:.2f} dB dominates the total path budget ({nominal_link.total_propagation_loss_db:.2f} dB). "
            f"The nominal handheld uplink yields a {nominal_link.link_margin_db:+.2f} dB margin ({nominal_link.status}) with "
            f"{nominal_link.propagation_delay_ms:.2f} ms one-way propagation delay. Across {kpis['total_subscribers']} simulated "
            f"Karnataka subscribers, terrestrial infrastructure dropped to {kpis['terrestrial_network_availability_pct']}% availability "
            f"during the disaster scenario while satellite coverage reached {m['satellite_coverage_pct']}% of terminals.",
            body_style,
        )
    )
    story.append(Paragraph("8. Simulation Assumptions & Limitations", h2_style))
    story.append(
        Paragraph(
            "• Orbital propagation uses a simplified circular Keplerian ground-track model (not precision SGP4/SDP4).<br/>"
            "• Packet error probability uses an educational BPSK/QPSK AWGN approximation rather than a proprietary modem spec.<br/>"
            "• Rain attenuation is frequency-scaled from user-configured scenario assumptions; L-band suffers minimal rain fade compared to Ku/Ka bands.<br/>"
            "• Rescue team distances use Haversine straight-line geodesics, not navigable road networks.<br/>"
            "• All subscribers, phone identifiers, gateways, and emergency alerts are fictional academic simulation data.",
            body_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()
