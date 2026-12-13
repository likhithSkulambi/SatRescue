import { useEffect, useState } from "react";
import {
  Activity,
  AlertOctagon,
  CheckCircle2,
  Clock,
  Radio,
  Satellite,
  Shield,
  Signal,
  Users,
  WifiOff,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { CoverageMapView } from "../components/CoverageMapView";
import { StatusBadge } from "../components/StatusBadge";
import { useSimulation } from "../context/SimulationContext";

function KpiCard({ title, value, subtext, icon: Icon, tone = "cyan" }) {
  const tones = {
    cyan: "text-cyan-400 bg-cyan-500/10 border-cyan-500/25",
    emerald: "text-emerald-400 bg-emerald-500/10 border-emerald-500/25",
    amber: "text-amber-400 bg-amber-500/10 border-amber-500/25",
    rose: "text-rose-400 bg-rose-500/10 border-rose-500/25",
    slate: "text-slate-400 bg-slate-500/10 border-slate-500/25",
  };
  return (
    <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 flex items-start justify-between gap-3">
      <div>
        <div className="text-xs font-medium text-slate-500 dark:text-slate-400">{title}</div>
        <div className="mt-1 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">{value}</div>
        {subtext && <div className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">{subtext}</div>}
      </div>
      <div className={`p-2.5 rounded-lg border ${tones[tone] || tones.cyan}`}>
        <Icon className="w-4 h-4" />
      </div>
    </div>
  );
}

export function OverviewDashboard() {
  const { overview, loading, refreshTick } = useSimulation();
  const [snapshot, setSnapshot] = useState(null);

  useEffect(() => {
    api.getCoverageSnapshot().then(setSnapshot).catch(() => {});
  }, [refreshTick]);

  if (loading || !overview) {
    return <div className="p-8 text-sm text-slate-400">Loading emergency network telemetry...</div>;
  }

  const k = overview.kpis;
  const statusColors = {
    Reliable: "#10b981",
    Marginal: "#f59e0b",
    Failed: "#ef4444",
    "Out of Coverage": "#64748b",
    "No Gateway": "#a855f7",
  };
  const priorityColors = { P1: "#ef4444", P2: "#f97316", P3: "#f59e0b", P4: "#64748b" };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">
            Emergency Network Overview Dashboard
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Live SQLite-backed disaster telemetry, satellite link status, and emergency SOS coordination
          </p>
        </div>
        <div className="text-xs px-3 py-1.5 rounded-lg bg-slate-200/70 dark:bg-navy-800 text-slate-700 dark:text-slate-300">
          {overview.simulation_disclaimer}
        </div>
      </div>

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          title="Total Registered Subscribers"
          value={k.total_subscribers}
          subtext={`${k.active_satellite_connections} active satellite links`}
          icon={Users}
          tone="cyan"
        />
        <KpiCard
          title="Active Satellite Connections"
          value={k.active_satellite_connections}
          subtext={`${k.subscribers_outside_coverage} outside footprint`}
          icon={Satellite}
          tone="emerald"
        />
        <KpiCard
          title="Active SOS Requests"
          value={k.active_sos_requests}
          subtext={`${k.critical_emergency_requests} Critical (P1) active`}
          icon={AlertOctagon}
          tone="rose"
        />
        <KpiCard
          title="Successful Comms Rate"
          value={`${k.successful_communication_pct}%`}
          subtext={`${k.delivered_messages}/${k.total_messages_logged} messages delivered`}
          icon={CheckCircle2}
          tone="emerald"
        />
        <KpiCard
          title="Average Link Margin"
          value={`${k.avg_link_margin_db} dB`}
          subtext={`Avg Pr: ${k.avg_signal_strength_dbw} dBW`}
          icon={Signal}
          tone={k.avg_link_margin_db >= 3 ? "cyan" : "amber"}
        />
        <KpiCard
          title="Average Comms Delay"
          value={`${k.avg_communication_delay_ms} ms`}
          subtext="One-way user + feeder path"
          icon={Clock}
          tone="cyan"
        />
        <KpiCard
          title="Available Rescue Teams"
          value={`${k.available_rescue_teams} / ${k.total_rescue_teams}`}
          subtext={`Gateways up: ${k.operational_gateways}/${k.total_gateways}`}
          icon={Shield}
          tone="amber"
        />
        <KpiCard
          title="Terrestrial Network Availability"
          value={`${k.terrestrial_network_availability_pct}%`}
          subtext={`Scenario: ${overview.current_disaster?.disaster_type || "Clear Sky"}`}
          icon={WifiOff}
          tone={k.terrestrial_network_availability_pct < 50 ? "rose" : "slate"}
        />
      </div>

      {/* Interactive Network Map + Status Distributions */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <Radio className="w-4 h-4 text-cyan-400" /> Live Satellite Footprint & Disaster Map (Karnataka)
            </h2>
            {overview.active_satellite && (
              <span className="text-xs font-mono text-cyan-400">
                Sub-Point: {overview.active_satellite.latitude_deg.toFixed(2)}°N,{" "}
                {overview.active_satellite.longitude_deg.toFixed(2)}°E ({overview.active_satellite.altitude_km} km)
              </span>
            )}
          </div>
          <CoverageMapView snapshot={snapshot} heightClass="h-[360px]" />
        </div>

        <div className="space-y-6">
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
            <h2 className="text-sm font-semibold mb-3">Subscriber Communication Status</h2>
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={overview.comm_status_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                  <XAxis dataKey="status" tick={{ fontSize: 10, fill: "#94a3b8" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 10, fill: "#94a3b8" }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0b192c", borderColor: "#1b365a", fontSize: "12px" }}
                  />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]} isAnimationActive={false}>
                    {overview.comm_status_distribution.map((entry) => (
                      <Cell key={entry.status} fill={statusColors[entry.status] || "#38bdf8"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
            <h2 className="text-sm font-semibold mb-3">Emergency Priority Distribution</h2>
            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={overview.priority_distribution}
                    dataKey="count"
                    nameKey="priority"
                    cx="50%"
                    cy="50%"
                    outerRadius={62}
                    label={({ priority, count }) => `${priority}: ${count}`}
                    isAnimationActive={false}
                  >
                    {overview.priority_distribution.map((entry) => (
                      <Cell key={entry.priority} fill={priorityColors[entry.priority] || "#64748b"} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0b192c", borderColor: "#1b365a", fontSize: "12px" }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>

      {/* Recent Emergency Activities */}
      <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
        <h2 className="text-sm font-semibold mb-3 flex items-center gap-2">
          <Activity className="w-4 h-4 text-rose-400" /> Recent Emergency Alerts & SOS Activities
        </h2>
        {overview.recent_activities.length === 0 ? (
          <p className="text-xs text-slate-400 py-4">No emergency requests recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-navy-800">
                <tr>
                  <th className="py-2 pr-3">Code</th>
                  <th className="py-2 pr-3">Type</th>
                  <th className="py-2 pr-3">Priority</th>
                  <th className="py-2 pr-3">Tx Status</th>
                  <th className="py-2 pr-3">Rescue Stage</th>
                  <th className="py-2">Message</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-navy-800">
                {overview.recent_activities.map((a) => (
                  <tr key={a.id}>
                    <td className="py-2.5 pr-3 font-mono font-semibold text-cyan-500">{a.request_code}</td>
                    <td className="py-2.5 pr-3">{a.emergency_type}</td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={a.priority_code} />
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={a.transmission_status} />
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={a.rescue_workflow_status} />
                    </td>
                    <td className="py-2.5 text-slate-600 dark:text-slate-300 max-w-md truncate">{a.message_text}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
