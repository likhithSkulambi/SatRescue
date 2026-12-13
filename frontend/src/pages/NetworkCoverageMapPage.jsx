import { useEffect, useState } from "react";
import { MapPin, PlusCircle, RadioTower } from "lucide-react";
import { api } from "../api/client";
import { CoverageMapView } from "../components/CoverageMapView";
import { StatusBadge } from "../components/StatusBadge";
import { useSimulation } from "../context/SimulationContext";

const KA_PRESETS = [
  { name: "Bengaluru", lat: 12.9716, lon: 77.5946 },
  { name: "Tumakuru", lat: 13.3379, lon: 77.1173 },
  { name: "Chikkaballapur", lat: 13.4355, lon: 77.7315 },
  { name: "Kodagu (Madikeri)", lat: 12.4244, lon: 75.7382 },
  { name: "Udupi", lat: 13.3409, lon: 74.7421 },
  { name: "Uttara Kannada (Karwar)", lat: 14.8136, lon: 74.1297 },
];

export function NetworkCoverageMapPage() {
  const { refreshAll, refreshTick, setApiError } = useSimulation();
  const [snapshot, setSnapshot] = useState(null);
  const [newSub, setNewSub] = useState({
    name: "",
    phone_identifier: "",
    region_name: "Bengaluru",
    latitude: 12.9716,
    longitude: 77.5946,
    battery_percent: 90,
  });
  const [notice, setNotice] = useState("");

  const load = async () => {
    try {
      const snap = await api.getCoverageSnapshot();
      setSnapshot(snap);
    } catch (err) {
      setApiError(err.message);
    }
  };

  useEffect(() => {
    load();
  }, [refreshTick]);

  const handleToggleGateway = async (gw) => {
    try {
      await api.updateGateway(gw.id, {
        is_operational: !gw.is_operational,
        backhaul_available: !gw.is_operational,
      });
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    try {
      const pid = newSub.phone_identifier || `SATSIM-${Math.floor(1000 + Math.random() * 9000)}-${Math.floor(1000 + Math.random() * 9000)}`;
      const created = await api.createSubscriber({
        ...newSub,
        phone_identifier: pid,
        latitude: Number(newSub.latitude),
        longitude: Number(newSub.longitude),
        battery_percent: Number(newSub.battery_percent),
      });
      setNotice(`Registered ${created.subscriber_code} (${created.name}) -> Status: ${created.communication_status}`);
      setNewSub({ ...newSub, name: "", phone_identifier: "" });
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold">Satellite Coverage & Network Map</h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          {snapshot?.visibility_note || "Computing spherical Earth visibility and elevation angles..."}
        </p>
      </div>

      {notice && (
        <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs flex justify-between">
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice("")} className="underline">Dismiss</button>
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-8 rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
          <CoverageMapView
            snapshot={snapshot}
            heightClass="h-[500px]"
            allowMapClickRegister
            onMapPickLocation={({ latitude, longitude }) => {
              setNewSub((prev) => ({ ...prev, latitude, longitude, region_name: "Map Selection (Karnataka)" }));
              setNotice(`Picked coordinates (${latitude}, ${longitude}) from map. Fill name and click Register.`);
            }}
          />
        </div>

        <div className="xl:col-span-4 space-y-6">
          {/* Quick Register Subscriber (supports Map Click & Karnataka Presets) */}
          <form
            onSubmit={handleRegister}
            className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3"
          >
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <PlusCircle className="w-4 h-4 text-cyan-400" /> Register Subscriber on Map
            </h2>
            <div className="flex flex-wrap gap-1.5">
              {KA_PRESETS.map((p) => (
                <button
                  key={p.name}
                  type="button"
                  onClick={() =>
                    setNewSub((prev) => ({ ...prev, region_name: p.name, latitude: p.lat, longitude: p.lon }))
                  }
                  className="px-2 py-1 rounded text-[11px] bg-slate-100 dark:bg-navy-800 hover:bg-cyan-500/20"
                >
                  {p.name}
                </button>
              ))}
            </div>
            <input
              type="text"
              required
              placeholder="Fictional Subscriber Name"
              value={newSub.name}
              onChange={(e) => setNewSub({ ...newSub, name: e.target.value })}
              className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
            />
            <input
              type="text"
              placeholder="Sim Phone ID (auto if blank)"
              value={newSub.phone_identifier}
              onChange={(e) => setNewSub({ ...newSub, phone_identifier: e.target.value })}
              className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono"
            />
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-[11px] text-slate-400">Latitude (°N)</label>
                <input
                  type="number"
                  step="0.0001"
                  value={newSub.latitude}
                  onChange={(e) => setNewSub({ ...newSub, latitude: e.target.value })}
                  className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono"
                />
              </div>
              <div>
                <label className="text-[11px] text-slate-400">Longitude (°E)</label>
                <input
                  type="number"
                  step="0.0001"
                  value={newSub.longitude}
                  onChange={(e) => setNewSub({ ...newSub, longitude: e.target.value })}
                  className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono"
                />
              </div>
            </div>
            <button
              type="submit"
              className="w-full py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold flex items-center justify-center gap-1.5"
            >
              <MapPin className="w-3.5 h-3.5" /> Add Fictional Subscriber
            </button>
          </form>

          {/* Ground Gateways Operational Controls */}
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <RadioTower className="w-4 h-4 text-sky-400" /> Ground Gateways (Failover Control)
            </h2>
            <div className="space-y-2">
              {(snapshot?.gateways || []).map((gw) => (
                <div
                  key={gw.id}
                  className="p-2.5 rounded-lg border border-slate-200 dark:border-navy-800 flex items-center justify-between text-xs"
                >
                  <div>
                    <div className="font-semibold">{gw.name}</div>
                    <div className="text-[11px] text-slate-400 font-mono">
                      {gw.gateway_code} • {gw.latitude.toFixed(2)}°N, {gw.longitude.toFixed(2)}°E
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleToggleGateway(gw)}
                    className={`px-2.5 py-1 rounded text-[11px] font-semibold ${
                      gw.is_operational
                        ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                        : "bg-rose-500/15 text-rose-400 border border-rose-500/30"
                    }`}
                  >
                    {gw.is_operational ? "Operational" : "Offline"}
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Live Subscriber Visibility & Link Margin Table */}
      <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
        <h2 className="text-sm font-semibold mb-3">Computed Visibility & Link Margins Across All Terminals</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-navy-800 text-slate-400">
              <tr>
                <th className="py-2 pr-3">ID</th>
                <th className="py-2 pr-3">Name</th>
                <th className="py-2 pr-3">Region</th>
                <th className="py-2 pr-3">Elevation</th>
                <th className="py-2 pr-3">Pr (dBW)</th>
                <th className="py-2 pr-3">Margin</th>
                <th className="py-2 pr-3">Terrestrial</th>
                <th className="py-2">Satellite Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-navy-800">
              {(snapshot?.subscribers || []).map((s) => (
                <tr key={s.id}>
                  <td className="py-2 pr-3 font-mono text-cyan-500">{s.subscriber_code}</td>
                  <td className="py-2 pr-3 font-medium">{s.name}</td>
                  <td className="py-2 pr-3">{s.region_name}</td>
                  <td className="py-2 pr-3 font-mono">{s.elevation_angle_deg?.toFixed(1) ?? "—"}°</td>
                  <td className="py-2 pr-3 font-mono">{s.received_power_dbw?.toFixed(2) ?? "—"}</td>
                  <td className="py-2 pr-3 font-mono">{s.link_margin_db?.toFixed(2) ?? "—"} dB</td>
                  <td className="py-2 pr-3">{s.terrestrial_signal_available ? "Online" : "Outage"}</td>
                  <td className="py-2"><StatusBadge value={s.communication_status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
