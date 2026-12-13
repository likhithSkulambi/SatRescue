import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { LinkBudgetSimulatorPage } from "../pages/LinkBudgetSimulatorPage";

vi.mock("../api/client", () => ({
  api: {
    calculateMultiHop: vi.fn(async () => ({
      uplink: {
        tx_power_watts: 1.5,
        tx_power_dbw: 1.76,
        slant_range_km: 1363.2,
        eirp_dbw: 1.26,
        fspl_db: 159.34,
        total_propagation_loss_db: 162.44,
        received_power_dbw: -148.18,
        received_power_dbm: -118.18,
        noise_power_dbw: -157.63,
        snr_db: 9.45,
        cn0_db_hz: 53.43,
        eb_n0_db: 13.61,
        g_over_t_db_k: -12.99,
        link_margin_db: 7.11,
        sensitivity_margin_db: 7.82,
        propagation_delay_s: 0.00455,
        propagation_delay_ms: 4.547,
        status: "Good",
        operational: true,
        failure_reasons: [],
        waterfall: [
          { label: "Tx Power (Ptx)", delta_db: 1.76, cumulative_dbw: 1.76, kind: "start" },
          { label: "Received Power (Pr)", delta_db: -148.18, cumulative_dbw: -148.18, kind: "total" },
        ],
        formula_steps: [
          {
            name: "4. Free Space Path Loss (ITU-R P.525)",
            symbol: "FSPL",
            formula: "FSPL = 92.45 + 20 log10(f_GHz) + 20 log10(d_km)",
            variables: [{ symbol: "f_GHz", description: "Carrier frequency", value: 1.621, unit: "GHz" }],
            substituted: "92.45 + 20*log10(1.621) + 20*log10(1363.2)",
            result: 159.34,
            unit: "dB",
            interpretation: "Free space spreading loss.",
          },
        ],
      },
      downlink: {
        link_margin_db: 10.72,
        eb_n0_db: 17.22,
        fspl_db: 158.92,
        status: "Excellent",
        operational: true,
        failure_reasons: [],
        waterfall: [],
        formula_steps: [],
      },
      gateway_feeder_downlink: null,
      end_to_end_margin_db: 7.11,
      end_to_end_delay_ms: 9.09,
      overall_status: "Good",
      regenerative_payload: true,
      recommendations: ["All evaluated hops meet operational link budget criteria."],
    })),
    sweepParameter: vi.fn(async () => ({
      parameter: "elevation_angle_deg",
      points: [
        { x: 10, link_margin_db: 2.1, slant_range_km: 2248 },
        { x: 30, link_margin_db: 7.1, slant_range_km: 1363 },
      ],
    })),
    compareOrbits: vi.fn(async () => ({
      orbits: [
        { orbit_type: "LEO", fspl_db: 159.3, one_way_delay_ms: 4.5, typical_payload_margin_db: 7.1 },
        { orbit_type: "MEO", fspl_db: 179.4, one_way_delay_ms: 33.1, typical_payload_margin_db: 6.2 },
        { orbit_type: "GEO", fspl_db: 188.2, one_way_delay_ms: 129.8, typical_payload_margin_db: 5.5 },
      ],
    })),
  },
}));

describe("LinkBudgetSimulatorPage", () => {
  it("renders calculated link budget metrics and viva formula steps", async () => {
    render(<LinkBudgetSimulatorPage />);
    expect(screen.getByText(/Engineering Link Budget Simulator/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getAllByText(/\+7\.11 dB/i).length).toBeGreaterThan(0);
      expect(screen.getByText(/4\. Free Space Path Loss \(ITU-R P\.525\)/i)).toBeInTheDocument();
      expect(screen.getByText(/All evaluated hops meet operational link budget criteria/i)).toBeInTheDocument();
    });
  });
});
