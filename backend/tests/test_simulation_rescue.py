"""Tests for Disaster Effects, Frequency-Dependent Attenuation, Simulation Stepping, and Gateway Failures."""


def test_disaster_activation_gateway_failure_and_simulation_step(client):
    disasters = client.get("/api/disasters").json()
    blackout = next(d for d in disasters if d["disaster_type"] == "Complete terrestrial network blackout")

    act = client.post(f"/api/disasters/{blackout['id']}/activate")
    assert act.status_code == 200

    dash = client.get("/api/analytics/overview").json()
    assert dash["kpis"]["terrestrial_network_availability_pct"] == 0.0

    # Turn off all ground gateways -> subscribers inside footprint transition to "No Gateway"
    gws = client.get("/api/coverage/gateways").json()
    for gw in gws:
        r = client.patch(f"/api/coverage/gateways/{gw['id']}", json={"is_operational": False})
        assert r.status_code == 200

    subs = client.get("/api/subscribers").json()
    blr = next(s for s in subs if s["subscriber_code"] == "SUB-KA-001")
    assert blr["communication_status"] == "No Gateway"

    # Re-enable one gateway -> Bengaluru link recovers
    client.patch(f"/api/coverage/gateways/{gws[0]['id']}", json={"is_operational": True, "backhaul_available": True})
    subs2 = client.get("/api/subscribers").json()
    blr2 = next(s for s in subs2 if s["subscriber_code"] == "SUB-KA-001")
    assert blr2["communication_status"] in {"Reliable", "Marginal"}

    # Step simulation and verify satellite advances & resets cleanly
    sat_before = client.get("/api/satellites/active").json()
    step = client.post("/api/simulation/step", json={"step_seconds": 30.0})
    assert step.status_code == 200
    assert step.json()["run"]["tick_count"] == 1

    sat_after = client.get("/api/satellites/active").json()
    assert (sat_after["latitude_deg"], sat_after["longitude_deg"]) != (
        sat_before["latitude_deg"],
        sat_before["longitude_deg"],
    )

    reset = client.post("/api/simulation/reset")
    assert reset.status_code == 200
    assert reset.json()["tick_count"] == 0
    sat_reset = client.get("/api/satellites/active").json()
    assert sat_reset["latitude_deg"] == sat_before["latitude_deg"]
