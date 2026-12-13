import { useEffect, useState } from "react";
import { Database, Download, History, MapPin, Plus, Search, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { StatusBadge } from "../components/StatusBadge";
import { useSimulation } from "../context/SimulationContext";

export function SubscriberDatabasePage() {
  const { refreshAll, refreshTick, setApiError } = useSimulation();
  const [subscribers, setSubscribers] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");

  const [selectedSub, setSelectedSub] = useState(null);
  const [locHistory, setLocHistory] = useState([]);
  const [commHistory, setCommHistory] = useState([]);

  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    name: "",
    phone_identifier: "",
    region_name: "Bengaluru",
    latitude: 12.9716,
    longitude: 77.5946,
    location_status: "current_reported",
    battery_percent: 88,
  });

  const [locForm, setLocForm] = useState({
    latitude: "",
    longitude: "",
    accuracy_m: 10,
    location_status: "current_reported",
  });

  const [deleteTarget, setDeleteTarget] = useState(null);

  const loadSubscribers = async () => {
    try {
      const list = await api.listSubscribers({
        search,
        comm_status: statusFilter,
        emergency_priority: priorityFilter,
      });
      setSubscribers(list);
    } catch (err) {
      setApiError(err.message);
    }
  };

  useEffect(() => {
    loadSubscribers();
  }, [search, statusFilter, priorityFilter, refreshTick]);

  const inspectSubscriber = async (sub) => {
    setSelectedSub(sub);
    setLocForm({
      latitude: sub.latitude,
      longitude: sub.longitude,
      accuracy_m: sub.location_accuracy_m,
      location_status: sub.location_status,
    });
    try {
      const [lh, ch] = await Promise.all([
        api.getLocationHistory(sub.id),
        api.getCommunicationHistory(sub.id),
      ]);
      setLocHistory(lh);
      setCommHistory(ch);
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleAdd = async (e) => {
    e.preventDefault();
    try {
      await api.createSubscriber({
        ...form,
        phone_identifier: form.phone_identifier || `SATSIM-8816-${Math.floor(1000 + Math.random() * 9000)}`,
        latitude: Number(form.latitude),
        longitude: Number(form.longitude),
        battery_percent: Number(form.battery_percent),
      });
      setShowAdd(false);
      setForm({ ...form, name: "", phone_identifier: "" });
      await refreshAll();
      await loadSubscribers();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleUpdateLocation = async (e) => {
    e.preventDefault();
    if (!selectedSub) return;
    try {
      const updated = await api.updateSubscriberLocation(selectedSub.id, {
        latitude: Number(locForm.latitude),
        longitude: Number(locForm.longitude),
        accuracy_m: Number(locForm.accuracy_m),
        location_status: locForm.location_status,
        source: "manual_gps_sim",
      });
      await refreshAll();
      await inspectSubscriber(updated);
      await loadSubscribers();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleSimulateDrift = async (sub) => {
    const newLat = Number((sub.latitude + (Math.random() - 0.5) * 0.08).toFixed(5));
    const newLon = Number((sub.longitude + (Math.random() - 0.5) * 0.08).toFixed(5));
    try {
      const updated = await api.updateSubscriberLocation(sub.id, {
        latitude: newLat,
        longitude: newLon,
        accuracy_m: 8.5,
        location_status: "current_reported",
        source: "simulated_gps_ping",
      });
      await refreshAll();
      if (selectedSub?.id === sub.id) await inspectSubscriber(updated);
      await loadSubscribers();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.deleteSubscriber(deleteTarget.id);
      if (selectedSub?.id === deleteTarget.id) setSelectedSub(null);
      setDeleteTarget(null);
      await refreshAll();
      await loadSubscribers();
    } catch (err) {
      setApiError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <Database className="w-5 h-5 text-cyan-400" /> Subscriber Location Database
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Fictional demonstration profiles & simulated satellite GPS tracking (no real phone numbers or live user tracking)
          </p>
        </div>
        <div className="flex items-center gap-2">
          <a
            href="/api/reports/subscribers.csv?mask_identifiers=true"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 text-xs hover:bg-slate-100 dark:hover:bg-navy-800"
          >
            <Download className="w-3.5 h-3.5" /> Export CSV (Masked)
          </a>
          <button
            type="button"
            onClick={() => setShowAdd((s) => !s)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold"
          >
            <Plus className="w-3.5 h-3.5" /> Add Subscriber
          </button>
        </div>
      </div>

      {/* Add Subscriber Panel */}
      {showAdd && (
        <form
          onSubmit={handleAdd}
          className="rounded-xl border border-cyan-500/40 bg-white dark:bg-navy-900 p-4 grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-6 gap-3"
        >
          <input
            type="text"
            required
            placeholder="Fictional Name"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
          />
          <input
            type="text"
            placeholder="SATSIM ID (auto)"
            value={form.phone_identifier}
            onChange={(e) => setForm({ ...form, phone_identifier: e.target.value })}
            className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono"
          />
          <input
            type="text"
            placeholder="Region (e.g. Kodagu)"
            value={form.region_name}
            onChange={(e) => setForm({ ...form, region_name: e.target.value })}
            className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
          />
          <input
            type="number"
            step="0.0001"
            value={form.latitude}
            onChange={(e) => setForm({ ...form, latitude: e.target.value })}
            className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono"
          />
          <input
            type="number"
            step="0.0001"
            value={form.longitude}
            onChange={(e) => setForm({ ...form, longitude: e.target.value })}
            className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono"
          />
          <button
            type="submit"
            className="px-4 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
          >
            Save Record
          </button>
        </form>
      )}

      {/* Search & Filters */}
      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2" />
          <input
            type="text"
            placeholder="Search by code, name, simulated ID, or region..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-900 text-xs"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-900 text-xs"
        >
          <option value="">All Link Statuses</option>
          <option value="Reliable">Reliable</option>
          <option value="Marginal">Marginal</option>
          <option value="Failed">Failed</option>
          <option value="Out of Coverage">Out of Coverage</option>
          <option value="No Gateway">No Gateway</option>
        </select>
        <select
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-900 text-xs"
        >
          <option value="">All Priorities</option>
          <option value="P1">P1 Critical</option>
          <option value="P2">P2 High</option>
          <option value="P3">P3 Moderate</option>
          <option value="P4">P4 Low</option>
          <option value="None">No Active SOS</option>
        </select>
      </div>

      {/* Subscribers Table */}
      <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 overflow-x-auto">
        {subscribers.length === 0 ? (
          <p className="text-xs text-slate-400 py-6 text-center">No matching subscribers found.</p>
        ) : (
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-navy-800 text-slate-400">
              <tr>
                <th className="py-2 pr-3">Code</th>
                <th className="py-2 pr-3">Name (Demo)</th>
                <th className="py-2 pr-3">Sim Phone ID</th>
                <th className="py-2 pr-3">Region</th>
                <th className="py-2 pr-3">Coordinates</th>
                <th className="py-2 pr-3">Loc State</th>
                <th className="py-2 pr-3">Battery</th>
                <th className="py-2 pr-3">Margin</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Priority</th>
                <th className="py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-navy-800">
              {subscribers.map((s) => (
                <tr key={s.id} className={selectedSub?.id === s.id ? "bg-cyan-500/10" : ""}>
                  <td className="py-2.5 pr-3 font-mono text-cyan-500 font-semibold">{s.subscriber_code}</td>
                  <td className="py-2.5 pr-3 font-medium">{s.name}</td>
                  <td className="py-2.5 pr-3 font-mono text-slate-400">{s.phone_identifier}</td>
                  <td className="py-2.5 pr-3">{s.region_name}</td>
                  <td className="py-2.5 pr-3 font-mono">
                    {s.latitude.toFixed(4)}, {s.longitude.toFixed(4)}
                  </td>
                  <td className="py-2.5 pr-3 capitalize">{s.location_status.replace("_", " ")}</td>
                  <td className="py-2.5 pr-3 font-mono">{s.battery_percent.toFixed(0)}%</td>
                  <td className="py-2.5 pr-3 font-mono">{s.link_margin_db?.toFixed(2) ?? "—"} dB</td>
                  <td className="py-2.5 pr-3"><StatusBadge value={s.communication_status} /></td>
                  <td className="py-2.5 pr-3">
                    {s.emergency_priority !== "None" ? <StatusBadge value={s.emergency_priority} /> : "—"}
                  </td>
                  <td className="py-2.5 text-right whitespace-nowrap space-x-1.5">
                    <button
                      type="button"
                      onClick={() => inspectSubscriber(s)}
                      className="px-2 py-1 rounded bg-slate-100 dark:bg-navy-800 hover:bg-cyan-500/20 text-[11px]"
                    >
                      Inspect
                    </button>
                    <button
                      type="button"
                      onClick={() => handleSimulateDrift(s)}
                      title="Simulate GPS ping"
                      className="p-1 text-cyan-400 hover:text-cyan-300"
                    >
                      <MapPin className="w-3.5 h-3.5 inline" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(s)}
                      title="Delete subscriber"
                      className="p-1 text-rose-400 hover:text-rose-300"
                    >
                      <Trash2 className="w-3.5 h-3.5 inline" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Selected Subscriber Details: Manual Location Update + Location History + Comms History */}
      {selectedSub && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <form
            onSubmit={handleUpdateLocation}
            className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3"
          >
            <h3 className="text-sm font-semibold">Update Location: {selectedSub.subscriber_code}</h3>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-[11px] text-slate-400">Latitude</label>
                <input
                  type="number"
                  step="0.0001"
                  value={locForm.latitude}
                  onChange={(e) => setLocForm({ ...locForm, latitude: e.target.value })}
                  className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono"
                />
              </div>
              <div>
                <label className="text-[11px] text-slate-400">Longitude</label>
                <input
                  type="number"
                  step="0.0001"
                  value={locForm.longitude}
                  onChange={(e) => setLocForm({ ...locForm, longitude: e.target.value })}
                  className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono"
                />
              </div>
            </div>
            <div>
              <label className="text-[11px] text-slate-400">Location State Classification</label>
              <select
                value={locForm.location_status}
                onChange={(e) => setLocForm({ ...locForm, location_status: e.target.value })}
                className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
              >
                <option value="current_reported">Current Reported Location</option>
                <option value="last_known">Last Known Location</option>
                <option value="stale">Stale Location</option>
                <option value="unknown">Unknown Location</option>
              </select>
            </div>
            <button
              type="submit"
              className="w-full py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold"
            >
              Commit GPS Fix & Recompute Link
            </button>
          </form>

          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-2">
            <h3 className="text-sm font-semibold flex items-center gap-1.5">
              <History className="w-4 h-4 text-cyan-400" /> Location History ({locHistory.length})
            </h3>
            <div className="max-h-56 overflow-y-auto space-y-2 text-xs">
              {locHistory.map((h) => (
                <div key={h.id} className="p-2 rounded bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-navy-800">
                  <div className="font-mono font-semibold">
                    {h.latitude.toFixed(4)}°N, {h.longitude.toFixed(4)}°E
                  </div>
                  <div className="text-[11px] text-slate-400">
                    {h.location_status} • {h.source} • {new Date(h.recorded_at).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-2">
            <h3 className="text-sm font-semibold">Communication History ({commHistory.length})</h3>
            <div className="max-h-56 overflow-y-auto space-y-2 text-xs">
              {commHistory.length === 0 ? (
                <p className="text-slate-400">No transmissions logged for this terminal.</p>
              ) : (
                commHistory.map((c) => (
                  <div key={c.id} className="p-2 rounded bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-navy-800 space-y-1">
                    <div className="flex justify-between">
                      <span className="font-semibold">{c.message_type}</span>
                      <StatusBadge value={c.status} />
                    </div>
                    <div className="text-[11px] text-slate-400 truncate">{c.payload_preview}</div>
                    <div className="text-[10px] font-mono text-slate-500">
                      Up: {c.uplink_margin_db?.toFixed(2)} dB | Delay: {c.propagation_delay_ms?.toFixed(1)} ms
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Subscriber Record?"
        message={`This permanently removes ${deleteTarget?.name} (${deleteTarget?.subscriber_code}) along with its location and communication logs.`}
        confirmLabel="Delete Subscriber"
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
