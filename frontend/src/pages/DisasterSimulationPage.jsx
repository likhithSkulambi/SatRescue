import { useEffect, useState } from "react";
import { CloudLightning, Info, Pause, Play, Plus, RotateCcw, StepForward } from "lucide-react";
import { api } from "../api/client";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { useSimulation } from "../context/SimulationContext";

const DISASTER_TYPES = [
  "Flood",
  "Earthquake",
  "Cyclone",
  "Landslide",
  "Forest fire",
  "Complete terrestrial network blackout",
  "Custom disaster scenario",
];

export function DisasterSimulationPage() {
  const { simRun, startSim, pauseSim, stepSim, resetSim, refreshAll, refreshTick, setApiError } = useSimulation();
  const [scenarios, setScenarios] = useState([]);
  const [presets, setPresets] = useState({});
  const [selected, setSelected] = useState(null);
  const [speed, setSpeed] = useState(1.0);
  const [seed, setSeed] = useState(42);
  const [showCreate, setShowCreate] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);
  const [notice, setNotice] = useState("");

  const [newScenario, setNewScenario] = useState({
    name: "Custom Western Ghats Scenario",
    disaster_type: "Custom disaster scenario",
    severity: "Severe",
    center_latitude: 13.1,
    center_longitude: 75.6,
    affected_radius_km: 110,
    affected_subscribers_target: 6,
    terrestrial_outage_pct: 85,
    atmospheric_attenuation_db: 0.7,
    rain_attenuation_db: 2.0,
    obstruction_loss_db: 3.5,
    sos_generation_rate_per_min: 1.5,
    satellite_channel_capacity: 20,
    gateway_availability_pct: 75,
    rescue_team_availability_pct: 75,
    description: "Custom user-defined disaster simulation assumptions.",
  });

  const load = async () => {
    try {
      const [list, p] = await Promise.all([api.listDisasters(), api.getSeverityPresets()]);
      setScenarios(list);
      setPresets(p);
      const active = list.find((d) => d.is_active) || list[0];
      if (active) setSelected({ ...active });
    } catch (err) {
      setApiError(err.message);
    }
  };

  useEffect(() => {
    load();
  }, [refreshTick]);

  useEffect(() => {
    if (simRun) {
      setSpeed(simRun.speed_multiplier);
      setSeed(simRun.random_seed);
    }
  }, [simRun?.speed_multiplier, simRun?.random_seed]);

  const applySeverityPreset = (sev) => {
    const p = presets[sev];
    if (!p || !selected) return;
    setSelected({ ...selected, severity: sev, ...p });
  };

  const handleSaveAndActivate = async (e) => {
    e.preventDefault();
    if (!selected) return;
    try {
      await api.updateDisaster(selected.id, {
        severity: selected.severity,
        center_latitude: Number(selected.center_latitude),
        center_longitude: Number(selected.center_longitude),
        affected_radius_km: Number(selected.affected_radius_km),
        affected_subscribers_target: Number(selected.affected_subscribers_target),
        terrestrial_outage_pct: Number(selected.terrestrial_outage_pct),
        atmospheric_attenuation_db: Number(selected.atmospheric_attenuation_db),
        rain_attenuation_db: Number(selected.rain_attenuation_db),
        obstruction_loss_db: Number(selected.obstruction_loss_db),
        sos_generation_rate_per_min: Number(selected.sos_generation_rate_per_min),
        satellite_channel_capacity: Number(selected.satellite_channel_capacity),
        gateway_availability_pct: Number(selected.gateway_availability_pct),
        rescue_team_availability_pct: Number(selected.rescue_team_availability_pct),
      });
      await api.activateDisaster(selected.id);
      setNotice(`Activated disaster scenario '${selected.name}' and recomputed network outages & RF links.`);
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleCreateCustom = async (e) => {
    e.preventDefault();
    try {
      const created = await api.createDisaster({
        ...newScenario,
        center_latitude: Number(newScenario.center_latitude),
        center_longitude: Number(newScenario.center_longitude),
        affected_radius_km: Number(newScenario.affected_radius_km),
        affected_subscribers_target: Number(newScenario.affected_subscribers_target),
        terrestrial_outage_pct: Number(newScenario.terrestrial_outage_pct),
        atmospheric_attenuation_db: Number(newScenario.atmospheric_attenuation_db),
        rain_attenuation_db: Number(newScenario.rain_attenuation_db),
        obstruction_loss_db: Number(newScenario.obstruction_loss_db),
        sos_generation_rate_per_min: Number(newScenario.sos_generation_rate_per_min),
        satellite_channel_capacity: Number(newScenario.satellite_channel_capacity),
        gateway_availability_pct: Number(newScenario.gateway_availability_pct),
        rescue_team_availability_pct: Number(newScenario.rescue_team_availability_pct),
      });
      await api.activateDisaster(created.id);
      setShowCreate(false);
      setNotice(`Created and activated '${created.name}'.`);
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleSimConfig = async () => {
    await api.updateSimulationConfig({ speed_multiplier: Number(speed), random_seed: Number(seed) });
    await refreshAll();
    setNotice(`Updated simulation speed (${speed}x) and random seed (${seed}).`);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <CloudLightning className="w-5 h-5 text-amber-400" /> Disaster Simulation Engine
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Configure disaster physics, terrestrial outages, gateway resilience, and simulation playback
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setShowCreate((s) => !s)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-cyan-500/40 text-cyan-400 text-xs font-semibold"
          >
            <Plus className="w-3.5 h-3.5" /> New Custom Scenario
          </button>
          <button
            type="button"
            onClick={() => setConfirmClear(true)}
            className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 text-xs"
          >
            Restore Clear Sky
          </button>
        </div>
      </div>

      {notice && (
        <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs flex justify-between">
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice("")} className="underline">Close</button>
        </div>
      )}

      {/* Playback & Reproducibility Bar */}
      <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          {simRun?.status === "Running" ? (
            <button
              type="button"
              onClick={pauseSim}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-amber-600 text-white text-xs font-semibold"
            >
              <Pause className="w-3.5 h-3.5" /> Pause
            </button>
          ) : (
            <button
              type="button"
              onClick={startSim}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-600 text-white text-xs font-semibold"
            >
              <Play className="w-3.5 h-3.5" /> {simRun?.tick_count > 0 ? "Resume" : "Start"}
            </button>
          )}
          <button
            type="button"
            onClick={() => stepSim(20)}
            className="inline-flex items-center gap-1 px-3 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs"
          >
            <StepForward className="w-3.5 h-3.5" /> Step +20s
          </button>
          <button
            type="button"
            onClick={resetSim}
            className="inline-flex items-center gap-1 px-3 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs"
          >
            <RotateCcw className="w-3.5 h-3.5" /> Reset
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs">
          <div className="font-mono text-cyan-400">
            Elapsed: {Math.round(simRun?.elapsed_sim_seconds || 0)} s | Ticks: {simRun?.tick_count || 0}
          </div>
          <label className="flex items-center gap-1.5">
            Speed:
            <select
              value={speed}
              onChange={(e) => setSpeed(e.target.value)}
              className="px-2 py-1 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 font-mono"
            >
              <option value={0.5}>0.5x</option>
              <option value={1}>1x</option>
              <option value={2}>2x</option>
              <option value={5}>5x</option>
              <option value={10}>10x</option>
            </select>
          </label>
          <label className="flex items-center gap-1.5">
            Seed:
            <input
              type="number"
              value={seed}
              onChange={(e) => setSeed(e.target.value)}
              className="w-20 px-2 py-1 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 font-mono"
            />
          </label>
          <button
            type="button"
            onClick={handleSimConfig}
            className="px-3 py-1.5 rounded-lg bg-navy-800 text-cyan-300 border border-cyan-500/30 font-medium"
          >
            Apply Engine Config
          </button>
        </div>
      </div>

      {/* Create Custom Scenario Form */}
      {showCreate && (
        <form
          onSubmit={handleCreateCustom}
          className="rounded-xl border border-cyan-500/40 bg-white dark:bg-navy-900 p-4 space-y-3"
        >
          <h2 className="text-sm font-semibold">Create Custom Disaster Scenario</h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <input
              type="text"
              required
              value={newScenario.name}
              onChange={(e) => setNewScenario({ ...newScenario, name: e.target.value })}
              placeholder="Scenario name"
              className="px-3 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950"
            />
            <select
              value={newScenario.disaster_type}
              onChange={(e) => setNewScenario({ ...newScenario, disaster_type: e.target.value })}
              className="px-3 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950"
            >
              {DISASTER_TYPES.map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
            <select
              value={newScenario.severity}
              onChange={(e) => setNewScenario({ ...newScenario, severity: e.target.value })}
              className="px-3 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950"
            >
              {["Low", "Moderate", "Severe", "Critical"].map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <button type="submit" className="px-4 py-1.5 rounded-lg bg-cyan-600 text-white text-xs font-semibold">
            Create & Activate
          </button>
        </form>
      )}

      {/* Scenario Cards + Editor */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-5 space-y-3">
          {scenarios.map((sc) => (
            <button
              key={sc.id}
              type="button"
              onClick={() => setSelected({ ...sc })}
              className={`w-full text-left p-4 rounded-xl border transition ${
                sc.is_active
                  ? "border-rose-500 bg-rose-500/10"
                  : selected?.id === sc.id
                  ? "border-cyan-500 bg-cyan-500/10"
                  : "border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="font-semibold text-sm">{sc.name}</div>
                {sc.is_active && (
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-rose-600 text-white font-semibold">
                    ACTIVE
                  </span>
                )}
              </div>
              <div className="text-xs text-slate-400 mt-1">
                {sc.disaster_type} • Severity: {sc.severity} • Outage: {sc.terrestrial_outage_pct}%
              </div>
              {sc.description && <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-1.5">{sc.description}</p>}
            </button>
          ))}
        </div>

        {selected && (
          <form
            onSubmit={handleSaveAndActivate}
            className="xl:col-span-7 rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-5 space-y-4"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold">Configure Scenario: {selected.name}</h2>
              <div className="flex gap-1.5">
                {["Low", "Moderate", "Severe", "Critical"].map((sev) => (
                  <button
                    key={sev}
                    type="button"
                    onClick={() => applySeverityPreset(sev)}
                    className={`px-2.5 py-1 rounded text-xs font-medium border ${
                      selected.severity === sev
                        ? "bg-amber-500 text-navy-950 border-amber-400 font-semibold"
                        : "border-slate-300 dark:border-navy-700"
                    }`}
                  >
                    {sev}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              {[
                ["center_latitude", "Epicenter Latitude (°N)", "0.01"],
                ["center_longitude", "Epicenter Longitude (°E)", "0.01"],
                ["affected_radius_km", "Affected Radius (km)", "5"],
                ["affected_subscribers_target", "Affected Subscribers Target", "1"],
                ["terrestrial_outage_pct", "Terrestrial Outage (%)", "1"],
                ["atmospheric_attenuation_db", "Atmospheric Loss Assumption (dB)", "0.1"],
                ["rain_attenuation_db", "Base Rain Fade @ L-Band (dB)", "0.1"],
                ["obstruction_loss_db", "Terrain/Canopy Obstruction (dB)", "0.2"],
                ["sos_generation_rate_per_min", "SOS Rate (msgs/min)", "0.1"],
                ["satellite_channel_capacity", "Satellite Channel Capacity", "1"],
                ["gateway_availability_pct", "Ground Gateway Availability (%)", "1"],
                ["rescue_team_availability_pct", "Rescue Team Availability (%)", "1"],
              ].map(([key, label, step]) => (
                <div key={key}>
                  <label className="block text-slate-500 dark:text-slate-300 mb-1">{label}</label>
                  <input
                    type="number"
                    step={step}
                    value={selected[key]}
                    onChange={(e) => setSelected({ ...selected, [key]: e.target.value })}
                    className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 font-mono"
                  />
                </div>
              ))}
            </div>

            <div className="p-3 rounded-lg bg-cyan-500/10 border border-cyan-500/25 text-[11px] text-slate-300 flex items-start gap-2">
              <Info className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
              <span>
                Weather/rain losses are frequency-scaled from the user-defined scenario assumption (educational model: L-band 1.6 GHz experiences modest rain fade compared to 5–14 GHz feeder links).
              </span>
            </div>

            <button
              type="submit"
              className="w-full py-2.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-sm font-semibold"
            >
              Save & Activate Disaster Scenario
            </button>
          </form>
        )}
      </div>

      <ConfirmDialog
        open={confirmClear}
        title="Restore Clear-Sky Baseline?"
        message="This deactivates the current disaster scenario and restores terrestrial signals, ground gateways, and clear-sky propagation assumptions."
        confirmLabel="Restore Clear Sky"
        onConfirm={async () => {
          await api.clearDisaster();
          setConfirmClear(false);
          await refreshAll();
          await load();
        }}
        onCancel={() => setConfirmClear(false)}
      />
    </div>
  );
}
