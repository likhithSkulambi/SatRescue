import { useEffect, useState } from "react";
import { FlaskConical, Play, Trash2 } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";

const EXPERIMENT_SCENARIOS = [
  { id: "leo_vs_geo", label: "LEO (780 km) vs MEO (8000 km) vs GEO (35786 km)", param: "altitude_km", a: 780, b: 35786 },
  { id: "freq", label: "Low Freq (1.621 GHz L-Band) vs High Freq (14.2 GHz Ku-Band)", param: "frequency_ghz", a: 1.621, b: 14.2 },
  { id: "power", label: "Low Tx Power (0.5 W) vs High Tx Power (5.0 W)", param: "tx_power_watts", a: 0.5, b: 5.0 },
  { id: "sky", label: "Clear Sky (0.4 dB atm) vs Heavy Cyclone Loss (8.5 dB atm+rain)", param: "weather", a: "clear", b: "cyclone" },
  { id: "elev", label: "High Elevation (60°) vs Low Edge Elevation (10°)", param: "elevation_angle_deg", a: 60, b: 10 },
  { id: "gain", label: "Omni Handset (0 dBi) vs High-Gain Portable Dish (18 dBi)", param: "tx_antenna_gain_dbi", a: 0, b: 18 },
  { id: "rate", label: "Low SOS Rate (2400 bps) vs High Voice/Data Rate (38400 bps)", param: "data_rate_bps", a: 2400, b: 38400 },
];

const BASE_TPL = {
  frequency_ghz: 1.621,
  tx_power_watts: 1.5,
  tx_antenna_gain_dbi: 0.0,
  rx_antenna_gain_dbi: 14.0,
  satellite_altitude_km: 780.0,
  elevation_angle_deg: 30.0,
  min_elevation_angle_deg: 10.0,
  atmospheric_attenuation_db: 0.4,
  rain_attenuation_db: 0.2,
  polarization_loss_db: 0.5,
  tx_feeder_loss_db: 0.5,
  rx_feeder_loss_db: 1.0,
  obstruction_loss_db: 2.0,
  system_noise_temp_k: 500.0,
  bandwidth_hz: 25000.0,
  data_rate_bps: 9600.0,
  required_eb_n0_db: 6.5,
  receiver_sensitivity_dbw: -156.0,
  is_visible: true,
};

export function WhatIfExperimentsPage() {
  const [saved, setSaved] = useState([]);
  const [selectedExp, setSelectedExp] = useState(EXPERIMENT_SCENARIOS[0]);
  const [comparison, setComparison] = useState(null);
  const [networkFindings, setNetworkFindings] = useState([]);
  const [loading, setLoading] = useState(false);

  const loadSaved = async () => {
    try {
      const list = await api.listExperiments();
      setSaved(list);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadSaved();
    runComparison(EXPERIMENT_SCENARIOS[0]);
    runNetworkExperiments();
  }, []);

  const runComparison = async (exp) => {
    setSelectedExp(exp);
    setLoading(true);
    try {
      let varA = { ...BASE_TPL };
      let varB = { ...BASE_TPL };

      if (exp.param === "altitude_km") {
        varA.satellite_altitude_km = exp.a;
        varB.satellite_altitude_km = exp.b;
      } else if (exp.param === "weather") {
        varA.atmospheric_attenuation_db = 0.4;
        varA.rain_attenuation_db = 0.2;
        varB.atmospheric_attenuation_db = 2.5;
        varB.rain_attenuation_db = 6.0;
      } else {
        varA[exp.param] = exp.a;
        varB[exp.param] = exp.b;
      }

      const dlA = { ...varA, frequency_ghz: 1.545, tx_power_watts: 2.0, tx_antenna_gain_dbi: 14.0, rx_antenna_gain_dbi: 0.0, system_noise_temp_k: 320.0 };
      const dlB = { ...varB, frequency_ghz: 1.545, tx_power_watts: 2.0, tx_antenna_gain_dbi: 14.0, rx_antenna_gain_dbi: 0.0, system_noise_temp_k: 320.0 };

      const [resA, resB] = await Promise.all([
        api.calculateMultiHop({ uplink: varA, downlink: dlA, experiment_name: `${exp.id}-A`, save_record: false }),
        api.calculateMultiHop({ uplink: varB, downlink: dlB, experiment_name: `${exp.id}-B`, save_record: false }),
      ]);
      setComparison({ exp, resA, resB });
    } catch {
      // handled gracefully if calculation fails
    } finally {
      setLoading(false);
    }
  };

  const runNetworkExperiments = async () => {
    // Compare architectural operational rules (Congested vs Normal, Terrestrial Up vs Down, Single vs Multi Gateway)
    try {
      const [gws, dis] = await Promise.all([api.listGateways(), api.listDisasters()]);
      const opGws = gws.filter((g) => g.is_operational).length;
      const activeDis = dis.find((d) => d.is_active);
      setNetworkFindings([
        {
          experiment: "Normal vs Congested Emergency Network",
          caseA: `Normal (<=50% capacity): Immediate TDMA access`,
          caseB: `Congested (>135% capacity of ${activeDis?.satellite_channel_capacity || 25} channels): Burst contention + Store-and-Forward queuing`,
        },
        {
          experiment: "Terrestrial Available vs Unavailable",
          caseA: "Terrestrial Up (100%): Local cellular towers carry non-critical traffic",
          caseB: `Disaster Outage (${activeDis?.terrestrial_outage_pct ?? 85}%): Satellite phone becomes sole survival link`,
        },
        {
          experiment: "Single Gateway vs Multiple Gateways",
          caseA: "Single Gateway: Single-point failure if cyclone/backhaul disables gateway",
          caseB: `Multi-Gateway (${opGws}/${gws.length} operational): Seamless failover across Bengaluru, Hassan & Mangaluru`,
        },
      ]);
    } catch {
      // ignore
    }
  };

  const handleDelete = async (id) => {
    await api.deleteExperiment(id);
    await loadSaved();
  };

  const baseline = saved.find((s) => s.is_baseline) || saved[0];

  const chartData = comparison
    ? [
        {
          metric: "FSPL (dB)",
          VariantA: comparison.resA.uplink.fspl_db,
          VariantB: comparison.resB.uplink.fspl_db,
        },
        {
          metric: "Link Margin (dB)",
          VariantA: comparison.resA.uplink.link_margin_db,
          VariantB: comparison.resB.uplink.link_margin_db,
        },
        {
          metric: "Eb/N0 (dB)",
          VariantA: comparison.resA.uplink.eb_n0_db,
          VariantB: comparison.resB.uplink.eb_n0_db,
        },
        {
          metric: "Delay (ms)",
          VariantA: comparison.resA.uplink.propagation_delay_ms,
          VariantB: comparison.resB.uplink.propagation_delay_ms,
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold flex items-center gap-2">
          <FlaskConical className="w-5 h-5 text-cyan-400" /> Interactive What-If Experiment Comparison
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Compare baseline vs modified satellite, RF, environmental, and network capacity experiments side-by-side
        </p>
      </div>

      {/* Experiment Selector */}
      <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
        <div className="text-xs font-semibold text-slate-500 dark:text-slate-400">Select What-If RF Experiment</div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5">
          {EXPERIMENT_SCENARIOS.map((exp) => (
            <button
              key={exp.id}
              type="button"
              onClick={() => runComparison(exp)}
              className={`p-3 rounded-lg border text-left text-xs flex items-center justify-between gap-2 ${
                selectedExp.id === exp.id
                  ? "border-cyan-500 bg-cyan-500/15 text-cyan-300 font-semibold"
                  : "border-slate-200 dark:border-navy-700 hover:border-cyan-500/40"
              }`}
            >
              <span>{exp.label}</span>
              <Play className="w-3.5 h-3.5 shrink-0 text-cyan-400" />
            </button>
          ))}
        </div>
      </div>

      {/* Comparison Table & Chart */}
      {comparison && !loading && (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-4">
            <h2 className="text-sm font-semibold">{comparison.exp.label}</h2>
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-navy-800 text-slate-400">
                <tr>
                  <th className="py-2">Metric (Uplink)</th>
                  <th className="py-2">Variant A</th>
                  <th className="py-2">Variant B</th>
                  <th className="py-2">Delta (B − A)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-navy-800 font-mono">
                {[
                  ["Slant Range (km)", comparison.resA.uplink.slant_range_km, comparison.resB.uplink.slant_range_km],
                  ["FSPL (dB)", comparison.resA.uplink.fspl_db, comparison.resB.uplink.fspl_db],
                  ["Received Power (dBW)", comparison.resA.uplink.received_power_dbw, comparison.resB.uplink.received_power_dbw],
                  ["Available Eb/N0 (dB)", comparison.resA.uplink.eb_n0_db, comparison.resB.uplink.eb_n0_db],
                  ["Link Margin (dB)", comparison.resA.uplink.link_margin_db, comparison.resB.uplink.link_margin_db],
                  ["One-Way Delay (ms)", comparison.resA.uplink.propagation_delay_ms, comparison.resB.uplink.propagation_delay_ms],
                ].map(([label, a, b]) => {
                  const diff = b - a;
                  return (
                    <tr key={label}>
                      <td className="py-2 font-sans">{label}</td>
                      <td className="py-2">{a.toFixed(2)}</td>
                      <td className="py-2">{b.toFixed(2)}</td>
                      <td className={`py-2 font-semibold ${diff >= 0 ? "text-cyan-400" : "text-rose-400"}`}>
                        {diff >= 0 ? "+" : ""}
                        {diff.toFixed(2)}
                      </td>
                    </tr>
                  );
                })}
                <tr>
                  <td className="py-2 font-sans">Status</td>
                  <td className="py-2"><StatusBadge value={comparison.resA.uplink.status} /></td>
                  <td className="py-2"><StatusBadge value={comparison.resB.uplink.status} /></td>
                  <td className="py-2 text-slate-400 font-sans">
                    {comparison.resB.uplink.operational ? "Operational" : "Remediation Needed"}
                  </td>
                </tr>
              </tbody>
            </table>

            <div className="p-3 rounded-lg bg-slate-100 dark:bg-navy-950 text-xs space-y-1">
              <div className="font-semibold text-cyan-400">Engineering Interpretation & Mitigations</div>
              {comparison.resB.recommendations.map((r, i) => (
                <div key={i}>• {r}</div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
            <h2 className="text-sm font-semibold">Side-by-Side Metric Delta Visualization</h2>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                  <XAxis dataKey="metric" tick={{ fontSize: 11, fill: "#94a3b8" }} />
                  <YAxis tick={{ fontSize: 10, fill: "#94a3b8" }} />
                  <Tooltip contentStyle={{ backgroundColor: "#0b192c", borderColor: "#1b365a", fontSize: "12px" }} />
                  <Legend wrapperStyle={{ fontSize: "11px" }} />
                  <Bar dataKey="VariantA" name="Variant A" fill="#06b6d4" isAnimationActive={false} />
                  <Bar dataKey="VariantB" name="Variant B" fill="#f59e0b" isAnimationActive={false} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* System-Level Network What-If Scenarios */}
      <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
        <h2 className="text-sm font-semibold">Network & Infrastructure Resilience Comparisons</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          {networkFindings.map((nf) => (
            <div key={nf.experiment} className="p-3.5 rounded-lg border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-950 space-y-2">
              <div className="font-semibold text-cyan-400">{nf.experiment}</div>
              <div><strong className="text-emerald-400">Condition A:</strong> {nf.caseA}</div>
              <div><strong className="text-amber-400">Condition B:</strong> {nf.caseB}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Saved Baselines & Experiments from SQLite */}
      <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
        <h2 className="text-sm font-semibold">Saved Baselines & Experiment Runs ({saved.length})</h2>
        {saved.length === 0 ? (
          <p className="text-xs text-slate-400">Save experiments from the Link Budget Simulator to compare against baseline here.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-navy-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Experiment Name</th>
                  <th className="py-2 pr-3">Uplink Margin</th>
                  <th className="py-2 pr-3">Downlink Margin</th>
                  <th className="py-2 pr-3">Delta vs Baseline</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-navy-800">
                {saved.map((item) => {
                  const delta = baseline ? item.end_to_end_margin_db - baseline.end_to_end_margin_db : 0;
                  return (
                    <tr key={item.id}>
                      <td className="py-2.5 pr-3 font-medium">
                        {item.experiment_name}
                        {item.is_baseline && (
                          <span className="ml-2 text-[10px] px-1.5 py-0.5 rounded bg-cyan-500/20 text-cyan-400">
                            BASELINE
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 pr-3 font-mono">
                        {item.uplink_margin_db >= 0 ? "+" : ""}
                        {item.uplink_margin_db.toFixed(2)} dB
                      </td>
                      <td className="py-2.5 pr-3 font-mono">
                        {item.downlink_margin_db >= 0 ? "+" : ""}
                        {item.downlink_margin_db.toFixed(2)} dB
                      </td>
                      <td className="py-2.5 pr-3 font-mono">
                        {item.is_baseline ? "0.00 dB" : `${delta >= 0 ? "+" : ""}${delta.toFixed(2)} dB`}
                      </td>
                      <td className="py-2.5 pr-3"><StatusBadge value={item.overall_status} /></td>
                      <td className="py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => handleDelete(item.id)}
                          className="p-1 text-rose-400 hover:text-rose-300"
                          title="Delete experiment"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
