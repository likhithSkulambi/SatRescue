import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "../App";

vi.mock("../api/client", () => ({
  api: {
    getOverview: vi.fn(async () => ({
      kpis: {
        total_subscribers: 12,
        active_satellite_connections: 11,
        subscribers_outside_coverage: 1,
        subscribers_without_communication: 1,
        active_sos_requests: 3,
        critical_emergency_requests: 1,
        successful_communication_pct: 66.7,
        avg_link_margin_db: 6.4,
        avg_signal_strength_dbw: -148.5,
        avg_communication_delay_ms: 11.2,
        available_rescue_teams: 5,
        total_rescue_teams: 5,
        operational_gateways: 3,
        total_gateways: 3,
        terrestrial_network_availability_pct: 58.3,
        total_messages_logged: 3,
        delivered_messages: 2,
        failed_messages: 0,
        queued_messages: 1,
      },
      active_satellite: { id: 1, name: "SatRescue-LEO-1 (L-Band)", orbit_type: "LEO", altitude_km: 780, latitude_deg: 13.45, longitude_deg: 76.25 },
      current_disaster: { id: 1, name: "Kodagu & Coastal Monsoon Flood", disaster_type: "Flood", severity: "Severe", terrestrial_outage_pct: 85 },
      simulation_run: { status: "Paused", speed_multiplier: 1, elapsed_sim_seconds: 0, tick_count: 0, random_seed: 42 },
      comm_status_distribution: [{ status: "Reliable", count: 10 }, { status: "Marginal", count: 1 }],
      priority_distribution: [{ priority: "P1", count: 1 }, { priority: "P2", count: 1 }],
      recent_activities: [],
      simulation_disclaimer: "Simulated academic data.",
    })),
    getSimulationStatus: vi.fn(async () => ({
      id: 1, run_code: "RUN-001", status: "Paused", speed_multiplier: 1, elapsed_sim_seconds: 0, random_seed: 42, tick_count: 0,
    })),
    getCoverageSnapshot: vi.fn(async () => ({
      satellite: { id: 1, name: "SatRescue-LEO-1", orbit_type: "LEO", altitude_km: 780, latitude_deg: 13.45, longitude_deg: 76.25, min_elevation_deg: 10 },
      footprint: { surface_radius_km: 2076, polygon: [[13, 76], [14, 77], [13, 78]] },
      disaster: null,
      gateways: [],
      subscribers: [],
      rescue_teams: [],
      visibility_note: "Spherical geometry check",
    })),
    listSubscribers: vi.fn(async () => [
      {
        id: 1,
        subscriber_code: "SUB-KA-001",
        name: "Aarav Kulkarni (Demo)",
        phone_identifier: "SATSIM-8816-0001",
        region_name: "Bengaluru",
        latitude: 12.9716,
        longitude: 77.5946,
        location_accuracy_m: 12,
        location_status: "current_reported",
        last_location_update: "2026-12-13T10:00:00Z",
        battery_percent: 92,
        communication_status: "Reliable",
        link_margin_db: 7.4,
        received_power_dbw: -147.8,
        elevation_angle_deg: 45,
        terrestrial_signal_available: true,
        in_disaster_zone: false,
        emergency_status: "Normal",
        emergency_priority: "None",
        rescue_status: "None",
      },
    ]),
    listSatellites: vi.fn(async () => []),
    listDisasters: vi.fn(async () => []),
    getSeverityPresets: vi.fn(async () => ({})),
    listEmergencyRequests: vi.fn(async () => []),
    listCommLogs: vi.fn(async () => []),
    listRescueTeams: vi.fn(async () => []),
    listAssignments: vi.fn(async () => []),
    listExperiments: vi.fn(async () => []),
    listGateways: vi.fn(async () => []),
    calculateMultiHop: vi.fn(async () => ({
      uplink: { fspl_db: 159.34, link_margin_db: 7.11, eb_n0_db: 13.61, propagation_delay_ms: 4.55, received_power_dbw: -148.18, slant_range_km: 1363.2, status: "Good", operational: true },
      downlink: { link_margin_db: 10.72, status: "Excellent", operational: true },
      recommendations: ["Operational."],
    })),
    getDetailedAnalytics: vi.fn(async () => ({
      overview: { kpis: { message_delivery_rate_pct: 66.7 } },
      metrics: {
        total_sos_messages: 3,
        successful_transmissions: 2,
        failed_transmissions: 0,
        message_delivery_rate_pct: 66.7,
        avg_end_to_end_delay_ms: 11.2,
        satellite_coverage_pct: 91.7,
        subscribers_without_comm: 1,
        network_congestion_pct: 4.0,
        rescue_completion_pct: 0,
        avg_simulated_response_time_s: null,
      },
      link_margin_distribution: [],
      orbit_performance_comparison: [],
      disclaimer: "Simulated records.",
    })),
    getSummaryJson: vi.fn(async () => ({ project: "SatRescue" })),
  },
}));

describe("App Navigation and Core Pages", () => {
  it("renders Overview Dashboard KPIs and navigates to Subscriber Location DB", async () => {
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Emergency Network Overview Dashboard/i)).toBeInTheDocument();
      expect(screen.getByText("12")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/Subscriber Location DB/i));
    await waitFor(() => {
      expect(screen.getByText(/SUB-KA-001/i)).toBeInTheDocument();
      expect(screen.getByText(/Aarav Kulkarni \(Demo\)/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/About the Project/i));
    await waitFor(() => {
      expect(screen.getByText(/ITU-R Recommendation P\.525-4/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/What-If Experiments/i));
    await waitFor(() => {
      expect(screen.getByText(/Interactive What-If Experiment Comparison/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/Disaster Simulation/i));
    await waitFor(() => {
      expect(screen.getByText(/Disaster Simulation Engine/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/Emergency Communication/i));
    await waitFor(() => {
      expect(screen.getByText(/Virtual SatPhone Terminal/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/Rescue Operations/i));
    await waitFor(() => {
      expect(screen.getByText(/Emergency Prioritization & Rescue Operations/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/Simulation Analytics/i));
    await waitFor(() => {
      expect(screen.getByText(/Simulation Analytics & Performance Metrics/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/Reports and Export/i));
    await waitFor(() => {
      expect(screen.getByText(/Reports & Data Export Center/i)).toBeInTheDocument();
    });
  });
});
