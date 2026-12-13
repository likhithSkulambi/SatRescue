import { useEffect, useState } from "react";
import { Check, Info, Pause, Play, RotateCcw, Satellite as SatelliteIcon, Save } from "lucide-react";
import { api } from "../api/client";
import { CoverageMapView } from "../components/CoverageMapView";
import { SatelliteOrbit3D } from "../components/SatelliteOrbit3D";
import { useSimulation } from "../context/SimulationContext";

export function SatelliteConfigPage() {
  const { simRun, startSim, pauseSim, resetSim, refreshAll, refreshTick, setApiError } = useSimulation();
  const [satellites, setSatellites] = useState([]);
  const [form, setForm] = useState(null);
  const [orbitalInfo, setOrbitalInfo] = useState(null);
  const [snapshot, setSnapshot] = useState(null);
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState("");

  const loadData = async () => {
    try {
      const [sats, snap] = await Promise.all([api.listSatellites(), api.getCoverageSnapshot()]);
      setSatellites(sats);
      setSnapshot(snap);
      const active = sats.find((s) => s.is_active) || sats[0];
      if (active) {
        setForm({ ...active });
        const info = await api.getOrbitalInfo(active.id);
        setOrbitalInfo(info);
      }
    } catch (err) {
      setApiError(err.message);
    }
  };

  useEffect(() => {
    loadData();
  }, [refreshTick]);

  const handleSelectPreset = async (sat) => {
    try {
      await api.activateSatellite(sat.id);
      setSavedNotice(`Activated ${sat.name} (${sat.orbit_type}). Network links recomputed.`);
      await refreshAll();
      await loadData();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!form) return;
    setSaving(true);
    try {
      const payload = {
        name: form.name,
        orbit_type: form.orbit_type,
        altitude_km: Number(form.altitude_km),
        latitude_deg: Number(form.latitude_deg),
        longitude_deg: Number(form.longitude_deg),
        inclination_deg: Number(form.inclination_deg),
        uplink_freq_ghz: Number(form.uplink_freq_ghz),
        downlink_freq_ghz: Number(form.downlink_freq_ghz),
        tx_power_watts: Number(form.tx_power_watts),
        tx_antenna_gain_dbi: Number(form.tx_antenna_gain_dbi),
        rx_antenna_gain_dbi: Number(form.rx_antenna_gain_dbi),
        system_noise_temp_k: Number(form.system_noise_temp_k),
        bandwidth_hz: Number(form.bandwidth_hz),
        data_rate_bps: Number(form.data_rate_bps),
        min_elevation_deg: Number(form.min_elevation_deg),
        receiver_sensitivity_dbw: Number(form.receiver_sensitivity_dbw),
        required_eb_n0_db: Number(form.required_eb_n0_db),
        max_subscribers: Number(form.max_subscribers),
      };
      await api.updateSatellite(form.id, payload);
      setSavedNotice("Satellite parameters saved and subscriber link margins updated.");
      await refreshAll();
    } catch (err) {
      setApiError(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (!form) return <div className="p-6 text-sm text-slate-400">Loading satellite configuration...</div>;

  const numField = (key, label, unit, step = "any") => (
    <div>
      <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
        {label} <span className="text-slate-400">({unit})</span>
      </label>
      <input
        type="number"
        step={step}
        value={form[key]}
        onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-sm font-mono"
      />
    </div>
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Satellite Configuration & Orbital Visualization</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Configure LEO / MEO / GEO payload parameters; default illustrative L-band satellite-phone profile
          </p>
        </div>
        <div className="flex items-center gap-2">
          {simRun?.status === "Running" ? (
            <button
              type="button"
              onClick={pauseSim}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-amber-500/15 text-amber-400 border border-amber-500/30 text-xs font-semibold"
            >
              <Pause className="w-3.5 h-3.5" /> Pause Motion
            </button>
          ) : (
            <button
              type="button"
              onClick={startSim}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 text-xs font-semibold"
            >
              <Play className="w-3.5 h-3.5" /> Start Orbit Motion
            </button>
          )}
          <button
            type="button"
            onClick={resetSim}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs"
          >
            <RotateCcw className="w-3.5 h-3.5" /> Reset Orbit
          </button>
        </div>
      </div>

      {/* Orbit Presets */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {satellites.map((sat) => (
          <button
            key={sat.id}
            type="button"
            onClick={() => handleSelectPreset(sat)}
            className={`text-left p-4 rounded-xl border transition ${
              sat.is_active
                ? "border-cyan-500 bg-cyan-500/10"
                : "border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 hover:border-cyan-500/40"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-semibold text-sm flex items-center gap-1.5">
                <SatelliteIcon className="w-4 h-4 text-cyan-400" /> {sat.name}
              </span>
              {sat.is_active && (
                <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full bg-cyan-500 text-white font-semibold">
                  <Check className="w-3 h-3" /> Active
                </span>
              )}
            </div>
            <div className="mt-2 grid grid-cols-3 gap-2 text-xs text-slate-500 dark:text-slate-400">
              <div>Orbit: <strong className="text-slate-800 dark:text-slate-200">{sat.orbit_type}</strong></div>
              <div>Alt: <strong className="text-slate-800 dark:text-slate-200">{sat.altitude_km} km</strong></div>
              <div>Rate: <strong className="text-slate-800 dark:text-slate-200">{sat.data_rate_bps} bps</strong></div>
            </div>
          </button>
        ))}
      </div>

      {savedNotice && (
        <div className="px-4 py-2.5 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs flex justify-between">
          <span>{savedNotice}</span>
          <button type="button" onClick={() => setSavedNotice("")} className="underline">Dismiss</button>
        </div>
      )}

      {/* Form + 3D/2D Visualizers */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <form
          onSubmit={handleSave}
          className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-5 space-y-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Editable Satellite Payload & Orbital Parameters</h2>
            {orbitalInfo && (
              <span className="text-xs font-mono text-cyan-400">
                Period: {orbitalInfo.orbital_period_minutes} min
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Satellite Name</label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Orbit Type</label>
              <select
                value={form.orbit_type}
                onChange={(e) => setForm({ ...form, orbit_type: e.target.value })}
                className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-sm"
              >
                <option value="LEO">LEO (Low Earth Orbit)</option>
                <option value="MEO">MEO (Medium Earth Orbit)</option>
                <option value="GEO">GEO (Geostationary Orbit)</option>
              </select>
            </div>
            {numField("altitude_km", "Orbital Altitude", "km", "10")}
            {numField("inclination_deg", "Orbital Inclination", "deg", "0.1")}
            {numField("latitude_deg", "Sub-Satellite Latitude", "deg", "0.01")}
            {numField("longitude_deg", "Sub-Satellite Longitude", "deg", "0.01")}
            {numField("uplink_freq_ghz", "Uplink Frequency", "GHz", "0.001")}
            {numField("downlink_freq_ghz", "Downlink Frequency", "GHz", "0.001")}
            {numField("tx_power_watts", "Satellite Tx Power", "W", "0.1")}
            {numField("tx_antenna_gain_dbi", "Tx Antenna Gain", "dBi", "0.1")}
            {numField("rx_antenna_gain_dbi", "Rx Antenna Gain", "dBi", "0.1")}
            {numField("system_noise_temp_k", "System Noise Temp", "K", "10")}
            {numField("bandwidth_hz", "Channel Bandwidth", "Hz", "100")}
            {numField("data_rate_bps", "Data Transmission Rate", "bps", "100")}
            {numField("min_elevation_deg", "Min Elevation Angle", "deg", "0.5")}
            {numField("receiver_sensitivity_dbw", "Receiver Sensitivity", "dBW", "0.5")}
            {numField("required_eb_n0_db", "Required Eb/N0", "dB", "0.1")}
            {numField("max_subscribers", "Max Supported Subscribers", "nodes", "1")}
          </div>

          <div className="pt-2 flex items-center justify-between gap-3">
            <span className="text-[11px] text-slate-400 inline-flex items-center gap-1">
              <Info className="w-3.5 h-3.5 text-cyan-400" /> Simplified Circular Keplerian Motion (not SGP4/SDP4)
            </span>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-medium"
            >
              <Save className="w-4 h-4" /> {saving ? "Saving..." : "Apply & Recalculate Network"}
            </button>
          </div>
        </form>

        <div className="space-y-6">
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
            <h2 className="text-sm font-semibold mb-3">3D Orbit, Sub-Satellite Path & Links (Three.js)</h2>
            <SatelliteOrbit3D satellite={snapshot?.satellite} subscribers={snapshot?.subscribers || []} />
          </div>

          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
            <h2 className="text-sm font-semibold mb-3">2D Footprint & Ground Coverage Preview</h2>
            <CoverageMapView snapshot={snapshot} heightClass="h-[260px]" />
          </div>
        </div>
      </div>
    </div>
  );
}
