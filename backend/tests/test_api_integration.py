"""API Integration Tests: Subscribers, Location History, SOS, Retries, Rescue, Persistence & Reports."""


def test_health_and_seeded_dashboard(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    dash = client.get("/api/analytics/overview")
    assert dash.status_code == 200
    data = dash.json()
    assert data["kpis"]["total_subscribers"] == 12
    assert data["kpis"]["active_sos_requests"] >= 2


def test_subscriber_registration_location_history_and_persistence(client):
    payload = {
        "name": "Test Responder (Demo)",
        "phone_identifier": "SATSIM-9999-1234",
        "region_name": "Hassan",
        "latitude": 13.01,
        "longitude": 76.10,
        "location_accuracy_m": 8.0,
        "location_status": "current_reported",
        "battery_percent": 90.0,
        "handset_tx_power_watts": 1.5,
        "handset_antenna_gain_dbi": 0.0,
    }
    create_res = client.post("/api/subscribers", json=payload)
    assert create_res.status_code == 201
    sub = create_res.json()
    sub_id = sub["id"]
    assert sub["communication_status"] in {"Reliable", "Marginal"}

    # Update simulated location and verify history recorded
    loc_res = client.post(
        f"/api/subscribers/{sub_id}/location",
        json={
            "latitude": 13.05,
            "longitude": 76.15,
            "accuracy_m": 6.5,
            "location_status": "current_reported",
            "source": "pytest_gps_sim",
        },
    )
    assert loc_res.status_code == 200
    assert loc_res.json()["latitude"] == 13.05

    hist_res = client.get(f"/api/subscribers/{sub_id}/location-history")
    assert hist_res.status_code == 200
    hist = hist_res.json()
    assert len(hist) == 2
    assert any(h["source"] == "pytest_gps_sim" for h in hist)


def test_sos_delivery_failure_and_store_and_forward_retry(client):
    # 1. Subscriber in Bengaluru under LEO satellite should succeed (Delivered)
    subs = client.get("/api/subscribers").json()
    blr_sub = next(s for s in subs if s["subscriber_code"] == "SUB-KA-001")
    edge_sub = next(s for s in subs if s["subscriber_code"] == "SUB-KA-012")

    ok_sos = client.post(
        "/api/emergency/send",
        json={
            "subscriber_id": blr_sub["id"],
            "emergency_type": "Medical emergency",
            "message_text": "Test medical SOS in Bengaluru",
            "reported_severity": "Critical",
            "share_gps": True,
        },
    )
    assert ok_sos.status_code == 200
    assert ok_sos.json()["transmission_log"]["status"] == "Delivered"
    assert ok_sos.json()["emergency_request"]["priority_code"] == "P1"

    # 2. Edge subscriber outside LEO footprint should enter store-and-forward Queued
    queued_sos = client.post(
        "/api/emergency/send",
        json={
            "subscriber_id": edge_sub["id"],
            "emergency_type": "Trapped person",
            "message_text": "Out of LEO footprint store-and-forward test",
            "reported_severity": "High",
            "max_retries": 1,
        },
    )
    assert queued_sos.status_code == 200
    q_req_id = queued_sos.json()["emergency_request"]["id"]
    assert queued_sos.json()["transmission_log"]["status"] == "Queued"

    # Retry while still out of footprint -> exhausts retry_count -> Failed
    retry_fail = client.post(f"/api/emergency/requests/{q_req_id}/retry")
    assert retry_fail.status_code == 200
    assert retry_fail.json()["transmission_log"]["status"] == "Failed"

    # Now switch active satellite to GEO (which covers all of India including Ladakh!) and retry -> Delivered!
    sats = client.get("/api/satellites").json()
    geo_sat = next(s for s in sats if s["orbit_type"] == "GEO")
    act = client.post(f"/api/satellites/{geo_sat['id']}/activate")
    assert act.status_code == 200

    retry_ok = client.post(f"/api/emergency/requests/{q_req_id}/retry")
    assert retry_ok.status_code == 200
    assert retry_ok.json()["transmission_log"]["status"] == "Delivered"


def test_rescue_assignment_and_workflow_resolution(client):
    reqs = client.get("/api/emergency/requests").json()
    target_req = reqs[0]

    rec_res = client.get(f"/api/rescue/recommendations/{target_req['id']}")
    assert rec_res.status_code == 200
    candidates = rec_res.json()["candidates"]
    assert len(candidates) >= 3
    assert any(c["recommended"] for c in candidates)

    assign_res = client.post(
        "/api/rescue/assign",
        json={"emergency_request_id": target_req["id"], "notes": "Auto dispatch test"},
    )
    assert assign_res.status_code == 201
    assign_id = assign_res.json()["id"]
    assert assign_res.json()["status"] == "Team Assigned"

    prog_res = client.patch(
        f"/api/rescue/assignments/{assign_id}/status",
        json={"workflow_status": "Rescue In Progress"},
    )
    assert prog_res.status_code == 200
    assert prog_res.json()["status"] == "Rescue In Progress"

    done_res = client.patch(
        f"/api/rescue/assignments/{assign_id}/status",
        json={"workflow_status": "Resolved"},
    )
    assert done_res.status_code == 200
    assert done_res.json()["status"] == "Resolved"
    assert done_res.json()["resolved_at"] is not None


def test_invalid_inputs_and_reports_export(client):
    bad_lb = client.post(
        "/api/link-budget/calculate-single",
        json={
            "frequency_ghz": 0.0,
            "tx_power_watts": -1.0,
            "tx_antenna_gain_dbi": 0.0,
            "rx_antenna_gain_dbi": 14.0,
            "satellite_altitude_km": 780.0,
            "elevation_angle_deg": 30.0,
            "system_noise_temp_k": 500.0,
            "bandwidth_hz": 0.0,
            "data_rate_bps": 9600.0,
        },
    )
    assert bad_lb.status_code == 422

    csv_res = client.get("/api/reports/subscribers.csv")
    assert csv_res.status_code == 200
    assert "SUB-KA-001" in csv_res.text
    assert "XXXX" in csv_res.text  # Privacy identifier masking active by default

    pdf_res = client.get("/api/reports/simulation-summary.pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content[:4] == b"%PDF"
