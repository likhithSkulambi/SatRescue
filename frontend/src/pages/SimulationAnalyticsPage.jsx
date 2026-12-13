import { useEffect, useState } from "react";
import { BarChart3, Info } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { useSimulation } from "../context/SimulationContext";

export function SimulationAnalyticsPage() {
  const { refreshTick, setApiError } = useSimulation();
  const [data, setData] = useState(null);

  useEffect(() => {
    api
      .getDetailedAnalytics()
      .then(setData)
      .catch((err) => setApiError(err.message));
  }, [refreshTick]);

  if (!data) return <div className="p-6 text-sm text-slate-400">Loading simulation analytics...</div>;

  const m = data.metrics;
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-cyan-400" /> Simulation Analytics & Performance Metrics
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Metrics aggregated dynamically from persisted SQLite simulation records
          </p>
        </div>
        <span className="text-[11px] px-3 py-1 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 inline-flex items-center gap-1.5">
          <Info className="w-3.5 h-3.5" /> {data.disclaimer}
        </span>
      </div>

      {/* Analytics Metric Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4 text-xs">
        {[
          ["Total SOS Messages", m.total_sos_messages],
          ["Successful Transmissions", m.successful_transmissions],
          ["Failed Transmissions", m.failed_transmissions],
          ["Message Delivery Rate", `${m.message_delivery_rate_pct}%`],
          ["Avg End-to-End Delay", `${m.avg_end_to_end_delay_ms} ms`],
          ["Satellite Coverage %", `${m.satellite_coverage_pct}%`],
          ["Subscribers w/o Comms", m.subscribers_without_comm],
          ["Network Congestion", `${m.network_congestion_pct}%`],
          ["Rescue Completion %", `${m.rescue_completion_pct}%`],
          ["Avg Response Time", m.avg_simulated_response_time_s ? `${m.avg_simulated_response_time_s} s` : "Pending Resolve"],
        ].map(([label, val]) => (
          <div key={label} className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
            <div className="text-slate-400 text-[11px]">{label}</div>
            <div className="mt-1 text-lg font-bold font-mono">{val}</div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
          <h2 className="text-sm font-semibold mb-3">Link Margin Distribution Across Subscribers</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.link_margin_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="bucket" tick={{ fontSize: 10, fill: "#94a3b8" }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 10, fill: "#94a3b8" }} />
                <Tooltip contentStyle={{ backgroundColor: "#0b192c", borderColor: "#1b365a", fontSize: "12px" }} />
                <Bar dataKey="count" name="Subscribers" fill="#06b6d4" radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
          <h2 className="text-sm font-semibold mb-3">LEO vs MEO vs GEO Performance Comparison</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.orbit_performance_comparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="orbit_type" tick={{ fontSize: 11, fill: "#94a3b8" }} />
                <YAxis tick={{ fontSize: 10, fill: "#94a3b8" }} />
                <Tooltip contentStyle={{ backgroundColor: "#0b192c", borderColor: "#1b365a", fontSize: "12px" }} />
                <Legend wrapperStyle={{ fontSize: "11px" }} />
                <Bar dataKey="fspl_db" name="FSPL (dB)" fill="#0284c7" isAnimationActive={false} />
                <Bar dataKey="one_way_delay_ms" name="One-Way Delay (ms)" fill="#f59e0b" isAnimationActive={false} />
                <Bar dataKey="typical_payload_margin_db" name="Typical Margin (dB)" fill="#10b981" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Orbit Comparison Numerical Table */}
      <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 overflow-x-auto">
        <h2 className="text-sm font-semibold mb-3">Orbit Architecture Trade-Off Matrix (Simulated)</h2>
        <table className="w-full text-xs text-left">
          <thead className="border-b border-slate-200 dark:border-navy-800 text-slate-400">
            <tr>
              <th className="py-2 pr-3">Orbit</th>
              <th className="py-2 pr-3">Altitude</th>
              <th className="py-2 pr-3">Slant Range (25° E)</th>
              <th className="py-2 pr-3">FSPL</th>
              <th className="py-2 pr-3">One-Way Delay</th>
              <th className="py-2 pr-3">User-Sat-GW Delay</th>
              <th className="py-2 pr-3">Matched Antenna Margin</th>
              <th className="py-2">Compensated Payload Margin</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-navy-800 font-mono">
            {data.orbit_performance_comparison.map((row) => (
              <tr key={row.orbit_type}>
                <td className="py-2 pr-3 font-sans font-semibold text-cyan-400">{row.orbit_type}</td>
                <td className="py-2 pr-3">{row.altitude_km} km</td>
                <td className="py-2 pr-3">{row.slant_range_km.toFixed(1)} km</td>
                <td className="py-2 pr-3">{row.fspl_db.toFixed(2)} dB</td>
                <td className="py-2 pr-3">{row.one_way_delay_ms.toFixed(2)} ms</td>
                <td className="py-2 pr-3">{row.round_trip_user_gw_ms.toFixed(2)} ms</td>
                <td className="py-2 pr-3">
                  {row.matched_antenna_margin_db >= 0 ? "+" : ""}
                  {row.matched_antenna_margin_db.toFixed(2)} dB
                </td>
                <td className="py-2">
                  {row.typical_payload_margin_db >= 0 ? "+" : ""}
                  {row.typical_payload_margin_db.toFixed(2)} dB ({row.typical_status})
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
