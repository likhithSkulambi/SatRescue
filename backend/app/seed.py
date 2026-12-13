"""Idempotent Karnataka Demonstration Seed Data for SatRescue (100% fictional identities)."""

from sqlalchemy.orm import Session

from app.models import (
    DisasterScenario,
    GroundGateway,
    LinkBudgetRecord,
    LocationHistory,
    RescueTeam,
    Satellite,
    SimulationRun,
    Subscriber,
)
from app.schemas import EmergencySOSCreate, LinkParametersInput, MultiHopLinkBudgetRequest
from app.services.link_budget import evaluate_multihop_link_budget
from app.services.simulation_engine import (
    apply_disaster_conditions,
    recompute_network_state,
    transmit_emergency_message,
)


def seed_database(db: Session) -> None:
    """Populate database with illustrative Karnataka simulation presets if empty."""
    if db.query(Satellite).count() > 0:
        return

    # 1. Satellite Presets (LEO default L-band satellite-phone, MEO, GEO)
    sat_leo = Satellite(
        name="SatRescue-LEO-1 (L-Band)",
        orbit_type="LEO",
        altitude_km=780.0,
        latitude_deg=13.45,
        longitude_deg=76.25,
        initial_latitude_deg=13.45,
        initial_longitude_deg=76.25,
        inclination_deg=86.4,
        orbital_phase_deg=0.0,
        uplink_freq_ghz=1.621,
        downlink_freq_ghz=1.545,
        feeder_uplink_freq_ghz=6.95,
        feeder_downlink_freq_ghz=5.15,
        tx_power_watts=2.0,
        tx_antenna_gain_dbi=14.0,
        rx_antenna_gain_dbi=14.0,
        system_noise_temp_k=500.0,
        bandwidth_hz=25000.0,
        data_rate_bps=9600.0,
        min_elevation_deg=10.0,
        receiver_sensitivity_dbw=-156.0,
        required_eb_n0_db=6.5,
        max_subscribers=250,
        regenerative_payload=True,
        is_active=True,
    )
    sat_meo = Satellite(
        name="SatRescue-MEO-2 (O3b-Class)",
        orbit_type="MEO",
        altitude_km=8000.0,
        latitude_deg=12.80,
        longitude_deg=77.10,
        initial_latitude_deg=12.80,
        initial_longitude_deg=77.10,
        inclination_deg=55.0,
        orbital_phase_deg=0.0,
        uplink_freq_ghz=1.621,
        downlink_freq_ghz=2.190,
        feeder_uplink_freq_ghz=6.95,
        feeder_downlink_freq_ghz=5.15,
        tx_power_watts=8.0,
        tx_antenna_gain_dbi=24.0,
        rx_antenna_gain_dbi=24.0,
        system_noise_temp_k=450.0,
        bandwidth_hz=50000.0,
        data_rate_bps=9600.0,
        min_elevation_deg=10.0,
        receiver_sensitivity_dbw=-156.0,
        required_eb_n0_db=6.5,
        max_subscribers=500,
        regenerative_payload=True,
        is_active=False,
    )
    sat_geo = Satellite(
        name="SatRescue-GEO-3 (INSAT-MSS Class)",
        orbit_type="GEO",
        altitude_km=35786.0,
        latitude_deg=0.20,
        longitude_deg=77.50,
        initial_latitude_deg=0.20,
        initial_longitude_deg=77.50,
        inclination_deg=0.5,
        orbital_phase_deg=0.0,
        uplink_freq_ghz=1.621,
        downlink_freq_ghz=1.545,
        feeder_uplink_freq_ghz=6.40,
        feeder_downlink_freq_ghz=4.10,
        tx_power_watts=25.0,
        tx_antenna_gain_dbi=38.0,
        rx_antenna_gain_dbi=38.0,
        system_noise_temp_k=400.0,
        bandwidth_hz=25000.0,
        data_rate_bps=4800.0,
        min_elevation_deg=10.0,
        receiver_sensitivity_dbw=-156.0,
        required_eb_n0_db=6.0,
        max_subscribers=1200,
        regenerative_payload=False,
        is_active=False,
    )
    db.add_all([sat_leo, sat_meo, sat_geo])
    db.flush()

    # 2. Ground Gateways in Karnataka & Southern India
    gateways = [
        GroundGateway(
            gateway_code="GW-BLR-01",
            name="Bengaluru Peenya SatGateway",
            city="Bengaluru",
            latitude=13.0285,
            longitude=77.5197,
            antenna_gain_dbi=42.0,
            tx_power_watts=50.0,
            noise_temp_k=180.0,
            min_elevation_deg=5.0,
            receiver_sensitivity_dbw=-148.0,
            is_operational=True,
            backhaul_available=True,
        ),
        GroundGateway(
            gateway_code="GW-HSN-02",
            name="Hassan Master Control Gateway",
            city="Hassan",
            latitude=13.0068,
            longitude=76.0996,
            antenna_gain_dbi=44.0,
            tx_power_watts=60.0,
            noise_temp_k=170.0,
            min_elevation_deg=5.0,
            receiver_sensitivity_dbw=-150.0,
            is_operational=True,
            backhaul_available=True,
        ),
        GroundGateway(
            gateway_code="GW-MLR-03",
            name="Mangaluru Coastal Relay Gateway",
            city="Mangaluru",
            latitude=12.9141,
            longitude=74.8560,
            antenna_gain_dbi=40.0,
            tx_power_watts=45.0,
            noise_temp_k=190.0,
            min_elevation_deg=5.0,
            receiver_sensitivity_dbw=-146.0,
            is_operational=True,
            backhaul_available=True,
        ),
    ]
    db.add_all(gateways)
    db.flush()

    # 3. Fictional Demonstration Subscribers across Karnataka (including 2 distant edge nodes to show out-of-coverage dynamics)
    demo_subs = [
        ("SUB-KA-001", "Aarav Kulkarni (Demo)", "SATSIM-8816-0001", "Bengaluru", 12.9716, 77.5946, 92.0, 1.5, 0.0, "current_reported"),
        ("SUB-KA-002", "Meera Deshpande (Demo)", "SATSIM-8816-0002", "Bengaluru", 13.0827, 77.5877, 78.0, 1.5, 0.0, "current_reported"),
        ("SUB-KA-003", "Rohan Gowda (Demo)", "SATSIM-8816-0003", "Tumakuru", 13.3379, 77.1173, 64.0, 1.5, 0.0, "current_reported"),
        ("SUB-KA-004", "Ananya Shetty (Demo)", "SATSIM-8816-0004", "Chikkaballapur", 13.4355, 77.7315, 81.0, 1.5, 0.0, "current_reported"),
        ("SUB-KA-005", "Vikram Bopanna (Demo)", "SATSIM-8816-0005", "Kodagu", 12.4244, 75.7382, 24.0, 1.5, 0.0, "current_reported"),
        ("SUB-KA-006", "Kavya Cariappa (Demo)", "SATSIM-8816-0006", "Kodagu", 12.3375, 75.8069, 41.0, 1.5, 0.0, "last_known"),
        ("SUB-KA-007", "Pranav Pai (Demo)", "SATSIM-8816-0007", "Udupi", 13.3409, 74.7421, 55.0, 1.5, 0.0, "current_reported"),
        ("SUB-KA-008", "Sneha Bhat (Demo)", "SATSIM-8816-0008", "Udupi", 13.6288, 74.6910, 18.0, 1.2, 0.0, "current_reported"),
        ("SUB-KA-009", "Karthik Hegde (Demo)", "SATSIM-8816-0009", "Uttara Kannada", 14.7950, 74.6869, 36.0, 1.5, 0.0, "stale"),
        ("SUB-KA-010", "Divya Naik (Demo)", "SATSIM-8816-0010", "Uttara Kannada", 14.5479, 74.3188, 72.0, 1.5, 0.0, "current_reported"),
        ("SUB-KA-011", "Nikhil Rao (Demo)", "SATSIM-8816-0011", "Kodagu", 12.1820, 75.8750, 12.0, 1.0, 0.0, "current_reported"),
        ("SUB-KA-012", "Farhan Mirza (Demo Edge)", "SATSIM-8816-0012", "Ladakh (Out-of-Footprint Demo)", 34.1526, 77.5771, 68.0, 1.5, 0.0, "last_known"),
    ]
    sub_objs: list[Subscriber] = []
    for code, name, pid, region, lat, lon, batt, ptx, gtx, loc_stat in demo_subs:
        sub = Subscriber(
            subscriber_code=code,
            name=name,
            phone_identifier=pid,
            region_name=region,
            latitude=lat,
            longitude=lon,
            location_accuracy_m=12.0 if loc_stat == "current_reported" else 85.0,
            location_status=loc_stat,
            battery_percent=batt,
            handset_tx_power_watts=ptx,
            handset_antenna_gain_dbi=gtx,
            assigned_satellite_id=sat_leo.id,
            is_demo=True,
        )
        db.add(sub)
        sub_objs.append(sub)
    db.flush()

    for sub in sub_objs:
        db.add(
            LocationHistory(
                subscriber_id=sub.id,
                latitude=sub.latitude,
                longitude=sub.longitude,
                accuracy_m=sub.location_accuracy_m,
                location_status=sub.location_status,
                source="initial_demo_seed",
            )
        )

    # 4. Disaster Scenarios
    dis_kodagu_flood = DisasterScenario(
        name="Kodagu & Coastal Monsoon Flood",
        disaster_type="Flood",
        severity="Severe",
        center_latitude=12.4244,
        center_longitude=75.7382,
        affected_radius_km=125.0,
        affected_subscribers_target=5,
        terrestrial_outage_pct=85.0,
        atmospheric_attenuation_db=0.6,
        rain_attenuation_db=1.8,
        obstruction_loss_db=3.2,
        sos_generation_rate_per_min=1.2,
        satellite_channel_capacity=25,
        gateway_availability_pct=100.0,
        rescue_team_availability_pct=85.0,
        is_active=True,
        description="Severe Western Ghats monsoon flooding disrupting terrestrial cellular backhaul across Kodagu and Udupi.",
    )
    dis_cyclone = DisasterScenario(
        name="Karwar-Udupi Arabian Sea Cyclone",
        disaster_type="Cyclone",
        severity="Critical",
        center_latitude=13.85,
        center_longitude=74.65,
        affected_radius_km=160.0,
        affected_subscribers_target=6,
        terrestrial_outage_pct=92.0,
        atmospheric_attenuation_db=0.9,
        rain_attenuation_db=3.5,
        obstruction_loss_db=4.5,
        sos_generation_rate_per_min=2.0,
        satellite_channel_capacity=18,
        gateway_availability_pct=66.7,
        rescue_team_availability_pct=70.0,
        is_active=False,
        description="Cyclonic storm causing coastal tower collapse, heavy rain fade (frequency-scaled), and power outages.",
    )
    dis_landslide = DisasterScenario(
        name="Uttara Kannada Ghat Landslide",
        disaster_type="Landslide",
        severity="Severe",
        center_latitude=14.65,
        center_longitude=74.55,
        affected_radius_km=80.0,
        affected_subscribers_target=4,
        terrestrial_outage_pct=80.0,
        atmospheric_attenuation_db=0.5,
        rain_attenuation_db=0.8,
        obstruction_loss_db=6.5,
        sos_generation_rate_per_min=1.0,
        satellite_channel_capacity=20,
        gateway_availability_pct=100.0,
        rescue_team_availability_pct=75.0,
        is_active=False,
        description="Terrain blockage and dense canopy shadowing across steep Western Ghats valleys.",
    )
    dis_blackout = DisasterScenario(
        name="Statewide Terrestrial Grid Blackout",
        disaster_type="Complete terrestrial network blackout",
        severity="Critical",
        center_latitude=13.20,
        center_longitude=76.50,
        affected_radius_km=450.0,
        affected_subscribers_target=12,
        terrestrial_outage_pct=100.0,
        atmospheric_attenuation_db=0.4,
        rain_attenuation_db=0.2,
        obstruction_loss_db=1.5,
        sos_generation_rate_per_min=2.5,
        satellite_channel_capacity=15,
        gateway_availability_pct=66.7,
        rescue_team_availability_pct=80.0,
        is_active=False,
        description="Total terrestrial cellular and fiber backhaul outage across Karnataka; satellite links remain sole emergency carrier.",
    )
    db.add_all([dis_kodagu_flood, dis_cyclone, dis_landslide, dis_blackout])
    db.flush()

    # 5. Rescue Teams across Karnataka
    teams = [
        RescueTeam(
            team_code="RT-KDG-01",
            name="NDRF Kodagu Swiftwater Unit",
            base_location="Madikeri, Kodagu",
            latitude=12.4200,
            longitude=75.7397,
            capabilities="Boat, Flood, Evacuation, Swiftwater, Medical",
            availability="Available",
            rescue_status="Standby",
        ),
        RescueTeam(
            team_code="RT-UDP-02",
            name="Coastal Marine & Airlift Squad",
            base_location="Udupi",
            latitude=13.3409,
            longitude=74.7421,
            capabilities="Boat, Helicopter, Evacuation, Medical, Paramedic",
            availability="Available",
            rescue_status="Standby",
        ),
        RescueTeam(
            team_code="RT-BLR-03",
            name="SDRF Bengaluru Trauma & USAR",
            base_location="Bengaluru",
            latitude=12.9716,
            longitude=77.5946,
            capabilities="USAR, Heavy Rescue, Medical, Paramedic, Collapse, Drone",
            availability="Available",
            rescue_status="Standby",
        ),
        RescueTeam(
            team_code="RT-TMK-04",
            name="Tumakuru Rapid Relief & Comms",
            base_location="Tumakuru",
            latitude=13.3392,
            longitude=77.1140,
            capabilities="Relief, Logistics, Engineering, Search, Fire",
            availability="Available",
            rescue_status="Standby",
        ),
        RescueTeam(
            team_code="RT-UKD-05",
            name="Uttara Kannada Mountain & Forest Rescue",
            base_location="Karwar / Sirsi",
            latitude=14.6200,
            longitude=74.8350,
            capabilities="Mountain, USAR, Search, Rope, Fire, Canine",
            availability="Available",
            rescue_status="Standby",
        ),
    ]
    db.add_all(teams)
    db.flush()

    # 6. Initial Simulation Run
    sim_run = SimulationRun(
        run_code="RUN-001",
        status="Paused",
        speed_multiplier=1.0,
        elapsed_sim_seconds=0.0,
        random_seed=42,
        tick_count=0,
        active_satellite_id=sat_leo.id,
        disaster_scenario_id=dis_kodagu_flood.id,
    )
    db.add(sim_run)
    db.flush()

    # 7. Baseline Link Budget Record for What-If Experiments
    baseline_req = MultiHopLinkBudgetRequest(
        uplink=LinkParametersInput(
            frequency_ghz=1.621,
            tx_power_watts=1.5,
            tx_antenna_gain_dbi=0.0,
            rx_antenna_gain_dbi=14.0,
            satellite_altitude_km=780.0,
            elevation_angle_deg=30.0,
            system_noise_temp_k=500.0,
            bandwidth_hz=25000.0,
            data_rate_bps=9600.0,
            required_eb_n0_db=6.5,
            receiver_sensitivity_dbw=-156.0,
        ),
        downlink=LinkParametersInput(
            frequency_ghz=1.545,
            tx_power_watts=2.0,
            tx_antenna_gain_dbi=14.0,
            rx_antenna_gain_dbi=0.0,
            satellite_altitude_km=780.0,
            elevation_angle_deg=30.0,
            system_noise_temp_k=320.0,
            bandwidth_hz=25000.0,
            data_rate_bps=9600.0,
            required_eb_n0_db=6.5,
            receiver_sensitivity_dbw=-156.0,
        ),
        experiment_name="Baseline: L-Band LEO Clear Sky (30° Elevation)",
        is_baseline=True,
        satellite_id=sat_leo.id,
        notes="Reference handheld satellite-phone link budget for What-If comparisons.",
    )
    baseline_eval = evaluate_multihop_link_budget(baseline_req)
    db.add(
        LinkBudgetRecord(
            satellite_id=sat_leo.id,
            experiment_name=baseline_req.experiment_name or "Baseline",
            is_baseline=True,
            link_direction="bidirectional",
            uplink_margin_db=baseline_eval.uplink.link_margin_db,
            downlink_margin_db=baseline_eval.downlink.link_margin_db,
            end_to_end_margin_db=baseline_eval.end_to_end_margin_db,
            overall_status=baseline_eval.overall_status,
            input_params_json=baseline_req.model_dump(exclude={"experiment_name", "save_record", "is_baseline", "notes"}),
            results_json=baseline_eval.model_dump(exclude={"uplink": {"formula_steps"}, "downlink": {"formula_steps"}}),
            notes=baseline_req.notes,
        )
    )

    db.commit()

    # Apply disaster & compute live network link margins before initial SOS
    apply_disaster_conditions(db, dis_kodagu_flood, seed=42)
    recompute_network_state(db)

    # 8. Seed two realistic demo SOS messages (1 inside Kodagu flood, 1 edge out-of-coverage store-and-forward)
    kodagu_sub = db.query(Subscriber).filter(Subscriber.subscriber_code == "SUB-KA-005").first()
    edge_sub = db.query(Subscriber).filter(Subscriber.subscriber_code == "SUB-KA-012").first()
    udupi_sub = db.query(Subscriber).filter(Subscriber.subscriber_code == "SUB-KA-008").first()

    if kodagu_sub:
        transmit_emergency_message(
            db,
            EmergencySOSCreate(
                subscriber_id=kodagu_sub.id,
                emergency_type="Medical emergency",
                message_text="[DEMO] Rising floodwaters near Madikeri; patient requires insulin & boat evacuation.",
                reported_severity="Critical",
                share_gps=True,
            ),
        )
    if udupi_sub:
        transmit_emergency_message(
            db,
            EmergencySOSCreate(
                subscriber_id=udupi_sub.id,
                emergency_type="Evacuation request",
                message_text="[DEMO] Family stranded on rooftop in coastal Udupi; terrestrial towers down.",
                reported_severity="High",
                share_gps=True,
            ),
        )
    if edge_sub:
        transmit_emergency_message(
            db,
            EmergencySOSCreate(
                subscriber_id=edge_sub.id,
                emergency_type="Missing person",
                message_text="[DEMO] Edge terminal beyond LEO footprint demonstrating store-and-forward queuing.",
                reported_severity="Moderate",
                share_gps=True,
            ),
        )
