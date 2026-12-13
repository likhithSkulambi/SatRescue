import { useEffect, useState } from "react";
import { Calculator, CheckCircle2, Info, Save, Sliders, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { FormulaCard } from "../components/FormulaCard";
import { StatusBadge } from "../components/StatusBadge";
import { WaterfallChart } from "../components/WaterfallChart";

const DEFAULT_UPLINK = {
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

const DEFAULT_DOWNLINK = {
  frequency_ghz: 1.545,
  tx_power_watts: 2.0,
  tx_antenna_gain_dbi: 14.0,
  rx_antenna_gain_dbi: 0.0,
  satellite_altitude_km: 780.0,
  elevation_angle_deg: 30.0,
  min_elevation_angle_deg: 10.0,
  atmospheric_attenuation_db: 0.4,
  rain_attenuation_db: 0.2,
  polarization_loss_db: 0.5,
  tx_feeder_loss_db: 1.0,
  rx_feeder_loss_db: 0.5,
  obstruction_loss_db: 2.0,
  system_noise_temp_k: 320.0,
  bandwidth_hz: 25000.0,
  data_rate_bps: 9600.0,
  required_eb_n0_db: 6.5,
  receiver_sensitivity_dbw: -156.0,
  is_visible: true,
};

const DEFAULT_GATEWAY = {
  frequency_ghz: 5.15,
  tx_power_watts: 12.0,
  tx_antenna_gain_dbi: 22.0,
  rx_antenna_gain_dbi: 42.0,
  satellite_altitude_km: 780.0,
  elevation_angle_deg: 35.0,
  min_elevation_angle_deg: 5.0,
  atmospheric_attenuation_db: 0.5,
  rain_attenuation_db: 0.8,
  polarization_loss_db: 0.5,
  tx_feeder_loss_db: 1.0,
  rx_feeder_loss_db: 1.0,
  obstruction_loss_db: 0.2,
  system_noise_temp_k: 180.0,
  bandwidth_hz: 25000.0,
  data_rate_bps: 9600.0,
  required_eb_n0_db: 6.5,
  receiver_sensitivity_dbw: -148.0,
  is_visible: true,
};

const SWEEP_CONFIGS = {
  satellite_altitude_km: { label: "Satellite Altitude vs FSPL & Delay", start: 400, stop: 35786, steps: 18, yKey: "fspl_db", yLabel: "FSPL (dB)" },
  frequency_ghz: { label: "Frequency vs Free Space Path Loss", start: 0.4, stop: 20.0, steps: 18, yKey: "fspl_db", yLabel: "FSPL (dB)" },
  elevation_angle_deg: { label: "Elevation Angle vs Slant Range & Margin", start: 5, stop: 90, steps: 18, yKey: "link_margin_db", yLabel: "Link Margin (dB)" },
  tx_power_watts: { label: "Tx Power vs Received Signal Power", start: 0.25, stop: 15.0, steps: 16, yKey: "received_power_dbw", yLabel: "Pr (dBW)" },
  rain_attenuation_db: { label: "Rain Attenuation vs Link Margin", start: 0.1, stop: 18.0, steps: 18, yKey: "link_margin_db", yLabel: "Link Margin (dB)" },
  data_rate_bps: { label: "Data Rate vs Available Eb/N0", start: 1200, stop: 64000, steps: 16, yKey: "eb_n0_db", yLabel: "Eb/N0 (dB)" },
};

export function LinkBudgetSimulatorPage() {
  const [uplink, setUplink] = useState(DEFAULT_UPLINK);
  const [downlink, setDownlink] = useState(DEFAULT_DOWNLINK);
  const [gatewayLink, setGatewayLink] = useState(DEFAULT_GATEWAY);
  const [includeGateway, setIncludeGateway] = useState(true);
  const [regenerative, setRegenerative] = useState(true);
  const [activeTab, setActiveTab] = useState("uplink"); // uplink | downlink | gateway
  const [powerUnit, setPowerUnit] = useState("W"); // W | dBW

  const [result, setResult] = useState(null);
  const [sweepParam, setSweepParam] = useState("elevation_angle_deg");
  const [sweepPoints, setSweepPoints] = useState([]);
  const [orbitComparison, setOrbitComparison] = useState([]);
  const [expName, setExpName] = useState("Custom L-Band Disaster Link");
  const [saveBaseline, setSaveBaseline] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState(null);

  const buildPayload = (save = false) => ({
    uplink: normalizeNums(uplink),
    downlink: normalizeNums(downlink),
    gateway_feeder_downlink: includeGateway ? normalizeNums(gatewayLink) : null,
    regenerative_payload: regenerative,
    experiment_name: expName,
    save_record: save,
    is_baseline: saveBaseline,
  });

  function normalizeNums(obj) {
    const out = { ...obj };
    Object.keys(out).forEach((k) => {
      if (k !== "is_visible" && out[k] !== null && out[k] !== undefined) {
        out[k] = Number(out[k]);
      }
    });
    return out;
  }

  const runCalculation = async (save = false) => {
    setError(null);
    try {
      const payload = buildPayload(save);
      const cfg = SWEEP_CONFIGS[sweepParam];
      const activeParams =
        activeTab === "uplink" ? payload.uplink : activeTab === "downlink" ? payload.downlink : payload.gateway_feeder_downlink || payload.uplink;

      const [res, sweep, orb] = await Promise.all([
        api.calculateMultiHop(payload),
        api.sweepParameter({
          base_params: activeParams,
          parameter: sweepParam,
          start: cfg.start,
          stop: cfg.stop,
          steps: cfg.steps,
        }),
        api.compareOrbits({
          frequency_ghz: payload.uplink.frequency_ghz,
          elevation_angle_deg: payload.uplink.elevation_angle_deg,
          tx_power_watts: payload.uplink.tx_power_watts || 1.5,
          tx_antenna_gain_dbi: payload.uplink.tx_antenna_gain_dbi,
          rx_antenna_gain_dbi: payload.uplink.rx_antenna_gain_dbi,
          data_rate_bps: payload.uplink.data_rate_bps,
        }),
      ]);
      setResult(res);
      setSweepPoints(sweep.points);
      setOrbitComparison(orb.orbits);
      if (save) {
        setNotice(`Saved link budget snapshot '${expName}' (ID #${res.saved_record_id}).`);
      }
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    runCalculation(false);
  }, [sweepParam, activeTab, includeGateway, regenerative]);

  const currentParams = activeTab === "uplink" ? uplink : activeTab === "downlink" ? downlink : gatewayLink;
  const setCurrentParams = activeTab === "uplink" ? setUplink : activeTab === "downlink" ? setDownlink : setGatewayLink;
  const activeRes =
    activeTab === "uplink"
      ? result?.uplink
      : activeTab === "downlink"
      ? result?.downlink
      : result?.gateway_feeder_downlink;

  const updateField = (key, val) => {
    setCurrentParams((prev) => ({ ...prev, [key]: val }));
  };

  const handlePowerChange = (rawVal) => {
    const num = Number(rawVal);
    if (powerUnit === "W") {
      setCurrentParams((prev) => ({ ...prev, tx_power_watts: rawVal, tx_power_dbw: null }));
    } else {
      const watts = Number.isFinite(num) ? Math.pow(10, num / 10) : 1.0;
      setCurrentParams((prev) => ({ ...prev, tx_power_watts: Number(watts.toFixed(4)), tx_power_dbw: null }));
    }
  };

  const displayedPower =
    powerUnit === "W"
      ? currentParams.tx_power_watts
      : Number((10 * Math.log10(Math.max(1e-6, Number(currentParams.tx_power_watts || 1)))).toFixed(2));

  const sweepCfg = SWEEP_CONFIGS[sweepParam];

  const renderInput = (key, label, unit, min, max, step = "0.1") => (
    <div key={key} className="space-y-1">
      <div className="flex justify-between text-xs">
        <label className="text-slate-600 dark:text-slate-300 font-medium">{label}</label>
        <span className="text-slate-400 font-mono">{unit}</span>
      </div>
      <div className="flex items-center gap-2">
        <input
          type="range"
          min={min}
          max={max}
          step={step}
          value={currentParams[key]}
          onChange={(e) => updateField(key, e.target.value)}
          className="flex-1 accent-cyan-500"
        />
        <input
          type="number"
          step={step}
          value={currentParams[key]}
          onChange={(e) => updateField(key, e.target.value)}
          className="w-24 px-2 py-1 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono text-right"
        />
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <Calculator className="w-5 h-5 text-cyan-400" /> Engineering Link Budget Simulator
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Python-verified ITU-R P.525 RF link equations with independent Uplink, Downlink, Gateway hops & viva formula derivations
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            type="text"
            value={expName}
            onChange={(e) => setExpName(e.target.value)}
            placeholder="Experiment label"
            className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-900 text-xs"
          />
          <label className="inline-flex items-center gap-1.5 text-xs">
            <input
              type="checkbox"
              checked={saveBaseline}
              onChange={(e) => setSaveBaseline(e.target.checked)}
            />
            Set Baseline
          </label>
          <button
            type="button"
            onClick={() => runCalculation(false)}
            className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold"
          >
            Recalculate
          </button>
          <button
            type="button"
            onClick={() => runCalculation(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-cyan-500/40 text-cyan-500 dark:text-cyan-300 hover:bg-cyan-500/10 text-xs font-semibold"
          >
            <Save className="w-3.5 h-3.5" /> Save Experiment
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/40 text-rose-300 text-xs">{error}</div>
      )}
      {notice && (
        <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs flex justify-between">
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice("")} className="underline">Close</button>
        </div>
      )}

      {/* Overall Multi-hop Banner */}
      {result && (
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-3.5">
            <div className="text-[11px] text-slate-400">Overall End-to-End Status</div>
            <div className="mt-1 flex items-center gap-2">
              <StatusBadge value={result.overall_status} />
              <span className="font-mono text-sm font-bold">
                {result.end_to_end_margin_db >= 0 ? "+" : ""}
                {result.end_to_end_margin_db.toFixed(2)} dB
              </span>
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-3.5">
            <div className="text-[11px] text-slate-400">User Uplink Margin</div>
            <div className="mt-1 font-mono text-base font-bold">
              {result.uplink.link_margin_db >= 0 ? "+" : ""}
              {result.uplink.link_margin_db.toFixed(2)} dB
            </div>
            <div className="text-[11px] text-slate-400">{result.uplink.status}</div>
          </div>
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-3.5">
            <div className="text-[11px] text-slate-400">User Downlink Margin</div>
            <div className="mt-1 font-mono text-base font-bold">
              {result.downlink.link_margin_db >= 0 ? "+" : ""}
              {result.downlink.link_margin_db.toFixed(2)} dB
            </div>
            <div className="text-[11px] text-slate-400">{result.downlink.status}</div>
          </div>
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-3.5">
            <div className="text-[11px] text-slate-400">Gateway Feeder Margin</div>
            <div className="mt-1 font-mono text-base font-bold">
              {result.gateway_feeder_downlink
                ? `${result.gateway_feeder_downlink.link_margin_db >= 0 ? "+" : ""}${result.gateway_feeder_downlink.link_margin_db.toFixed(2)} dB`
                : "Disabled"}
            </div>
            <div className="text-[11px] text-slate-400">{result.gateway_feeder_downlink?.status || "Direct Hop"}</div>
          </div>
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-3.5">
            <div className="text-[11px] text-slate-400">End-to-End Prop Delay</div>
            <div className="mt-1 font-mono text-base font-bold">{result.end_to_end_delay_ms.toFixed(2)} ms</div>
            <div className="text-[11px] text-slate-400">{regenerative ? "Regenerative Satellite" : "Bent-Pipe Relay"}</div>
          </div>
        </div>
      )}

      {/* Main Split: Inputs & Live Computed Table */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left: Directional Input Controls */}
        <div className="xl:col-span-5 rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-navy-800 pb-3">
            <div className="flex gap-1.5">
              {[
                { id: "uplink", label: "Uplink (Phone→Sat)" },
                { id: "downlink", label: "Downlink (Sat→Phone)" },
                { id: "gateway", label: "Gateway Feeder" },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setActiveTab(t.id)}
                  className={`px-2.5 py-1.5 rounded-lg text-xs font-medium ${
                    activeTab === t.id
                      ? "bg-cyan-600 text-white"
                      : "bg-slate-100 dark:bg-navy-800 text-slate-600 dark:text-slate-300"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-3 text-xs">
              <label className="inline-flex items-center gap-1">
                <input type="checkbox" checked={includeGateway} onChange={(e) => setIncludeGateway(e.target.checked)} />
                Gateway
              </label>
              <label className="inline-flex items-center gap-1">
                <input type="checkbox" checked={regenerative} onChange={(e) => setRegenerative(e.target.checked)} />
                Regen
              </label>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            {renderInput("frequency_ghz", "Carrier Frequency", "GHz", 0.4, 30, "0.01")}
            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <label className="text-slate-600 dark:text-slate-300 font-medium">Tx Power</label>
                <div className="flex gap-1">
                  {["W", "dBW"].map((u) => (
                    <button
                      key={u}
                      type="button"
                      onClick={() => setPowerUnit(u)}
                      className={`px-1.5 rounded text-[10px] font-mono ${
                        powerUnit === u ? "bg-cyan-500 text-white" : "bg-slate-200 dark:bg-navy-800"
                      }`}
                    >
                      {u}
                    </button>
                  ))}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="range"
                  min={powerUnit === "W" ? 0.2 : -7}
                  max={powerUnit === "W" ? 50 : 17}
                  step="0.1"
                  value={displayedPower}
                  onChange={(e) => handlePowerChange(e.target.value)}
                  className="flex-1 accent-cyan-500"
                />
                <input
                  type="number"
                  step="0.1"
                  value={displayedPower}
                  onChange={(e) => handlePowerChange(e.target.value)}
                  className="w-24 px-2 py-1 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs font-mono text-right"
                />
              </div>
            </div>
            {renderInput("tx_antenna_gain_dbi", "Tx Antenna Gain", "dBi", -2, 50, "0.5")}
            {renderInput("rx_antenna_gain_dbi", "Rx Antenna Gain", "dBi", -2, 50, "0.5")}
            {renderInput("satellite_altitude_km", "Satellite Altitude", "km", 300, 36000, "10")}
            {renderInput("elevation_angle_deg", "Elevation Angle", "deg", 0, 90, "0.5")}
            {renderInput("min_elevation_angle_deg", "Min Elevation", "deg", 0, 45, "0.5")}
            {renderInput("atmospheric_attenuation_db", "Atmospheric Loss", "dB", 0, 10, "0.1")}
            {renderInput("rain_attenuation_db", "Rain Attenuation", "dB", 0, 25, "0.1")}
            {renderInput("polarization_loss_db", "Polarization Loss", "dB", 0, 6, "0.1")}
            {renderInput("tx_feeder_loss_db", "Tx Feeder Loss", "dB", 0, 6, "0.1")}
            {renderInput("rx_feeder_loss_db", "Rx Feeder Loss", "dB", 0, 6, "0.1")}
            {renderInput("obstruction_loss_db", "Obstruction / Shadow", "dB", 0, 25, "0.2")}
            {renderInput("system_noise_temp_k", "Noise Temp (T)", "K", 50, 2000, "10")}
            {renderInput("bandwidth_hz", "Bandwidth (B)", "Hz", 2400, 500000, "500")}
            {renderInput("data_rate_bps", "Data Rate (Rb)", "bps", 300, 128000, "300")}
            {renderInput("required_eb_n0_db", "Required Eb/N0", "dB", 0, 20, "0.1")}
            {renderInput("receiver_sensitivity_dbw", "Rx Sensitivity", "dBW", -180, -90, "0.5")}
          </div>

          <button
            type="button"
            onClick={() => runCalculation(false)}
            className="w-full py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-semibold"
          >
            Calculate Link Budget
          </button>
        </div>

        {/* Right: Results Metrics + Waterfall + Engineering Recommendations */}
        <div className="xl:col-span-7 space-y-6">
          {activeRes && (
            <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold">
                  Calculated Results ({activeTab.toUpperCase()} Hop)
                </h2>
                <StatusBadge value={activeRes.status} />
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                {[
                  ["Slant Range", `${activeRes.slant_range_km.toFixed(2)} km`],
                  ["EIRP", `${activeRes.eirp_dbw.toFixed(2)} dBW`],
                  ["FSPL", `${activeRes.fspl_db.toFixed(2)} dB`],
                  ["Total Prop Loss", `${activeRes.total_propagation_loss_db.toFixed(2)} dB`],
                  ["Received Power", `${activeRes.received_power_dbw.toFixed(2)} dBW (${activeRes.received_power_dbm.toFixed(1)} dBm)`],
                  ["Noise Power (N)", `${activeRes.noise_power_dbw.toFixed(2)} dBW`],
                  ["SNR", `${activeRes.snr_db.toFixed(2)} dB`],
                  ["C/N0", `${activeRes.cn0_db_hz.toFixed(2)} dB-Hz`],
                  ["Available Eb/N0", `${activeRes.eb_n0_db.toFixed(2)} dB`],
                  ["Receiver G/T", `${activeRes.g_over_t_db_k.toFixed(2)} dB/K`],
                  ["Link Margin", `${activeRes.link_margin_db >= 0 ? "+" : ""}${activeRes.link_margin_db.toFixed(2)} dB`],
                  ["Prop. Delay", `${activeRes.propagation_delay_ms.toFixed(3)} ms`],
                  ["Sensitivity Margin", `${activeRes.sensitivity_margin_db >= 0 ? "+" : ""}${activeRes.sensitivity_margin_db.toFixed(2)} dB`],
                  ["Operational", activeRes.operational ? "YES (Ready)" : "NO (Blocked)"],
                ].map(([label, val]) => (
                  <div key={label} className="p-2.5 rounded-lg bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-navy-800">
                    <div className="text-[11px] text-slate-400">{label}</div>
                    <div className="font-mono font-semibold text-slate-900 dark:text-slate-100 mt-0.5">{val}</div>
                  </div>
                ))}
              </div>

              {activeRes.failure_reasons.length > 0 && (
                <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/30 text-xs text-rose-300 space-y-1">
                  <div className="font-semibold">Operational Threshold Failure Reasons:</div>
                  {activeRes.failure_reasons.map((r, i) => (
                    <div key={i}>• {r}</div>
                  ))}
                </div>
              )}

              {/* Engineering Recommendations */}
              <div className="p-3 rounded-lg bg-cyan-500/10 border border-cyan-500/25 text-xs space-y-1">
                <div className="font-semibold text-cyan-400 flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Physics-Derived Engineering Recommendations
                </div>
                {result.recommendations.map((rec, i) => (
                  <div key={i} className="text-slate-700 dark:text-slate-200">• {rec}</div>
                ))}
              </div>
            </div>
          )}

          {/* Waterfall Chart */}
          {activeRes && (
            <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
              <h2 className="text-sm font-semibold mb-2">Link Power Budget Waterfall (dBW)</h2>
              <WaterfallChart waterfall={activeRes.waterfall} />
            </div>
          )}
        </div>
      </div>

      {/* Engineering Graphs: Parametric Sweep + Uplink/Downlink + LEO/MEO/GEO */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-cyan-400" /> {sweepCfg.label}
            </h2>
            <select
              value={sweepParam}
              onChange={(e) => setSweepParam(e.target.value)}
              className="px-2.5 py-1 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
            >
              <option value="elevation_angle_deg">Elevation Angle vs Link Margin</option>
              <option value="satellite_altitude_km">Altitude vs Free Space Path Loss</option>
              <option value="frequency_ghz">Frequency vs Path Loss</option>
              <option value="tx_power_watts">Tx Power vs Received Power</option>
              <option value="rain_attenuation_db">Rain Attenuation vs Link Margin</option>
              <option value="data_rate_bps">Data Rate vs Eb/N0</option>
            </select>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={sweepPoints}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="x" tick={{ fontSize: 10, fill: "#94a3b8" }} />
                <YAxis tick={{ fontSize: 10, fill: "#94a3b8" }} />
                <Tooltip contentStyle={{ backgroundColor: "#0b192c", borderColor: "#1b365a", fontSize: "12px" }} />
                <Legend wrapperStyle={{ fontSize: "11px" }} />
                <ReferenceLine y={0} stroke="#ef4444" strokeDasharray="3 3" />
                <Line
                  type="monotone"
                  dataKey={sweepCfg.yKey}
                  name={sweepCfg.yLabel}
                  stroke="#06b6d4"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
                {sweepParam === "elevation_angle_deg" && (
                  <Line
                    type="monotone"
                    dataKey="slant_range_km"
                    name="Slant Range (km)"
                    stroke="#f59e0b"
                    strokeWidth={1.5}
                    dot={false}
                    isAnimationActive={false}
                  />
                )}
                {sweepParam === "satellite_altitude_km" && (
                  <Line
                    type="monotone"
                    dataKey="propagation_delay_ms"
                    name="Prop Delay (ms)"
                    stroke="#10b981"
                    strokeWidth={1.5}
                    dot={false}
                    isAnimationActive={false}
                  />
                )}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Sliders className="w-4 h-4 text-cyan-400" /> Uplink vs Downlink & LEO vs MEO vs GEO Comparison
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={orbitComparison}>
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
          {result && (
            <div className="grid grid-cols-2 gap-3 text-xs pt-1">
              <div className="p-2 rounded bg-slate-50 dark:bg-navy-950">
                Uplink Eb/N0: <strong>{result.uplink.eb_n0_db.toFixed(2)} dB</strong> | FSPL: <strong>{result.uplink.fspl_db.toFixed(2)} dB</strong>
              </div>
              <div className="p-2 rounded bg-slate-50 dark:bg-navy-950">
                Downlink Eb/N0: <strong>{result.downlink.eb_n0_db.toFixed(2)} dB</strong> | FSPL: <strong>{result.downlink.fspl_db.toFixed(2)} dB</strong>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Formula Explanations for Viva & Academic Demonstration */}
      {activeRes && (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <Info className="w-4 h-4 text-cyan-400" />
            <h2 className="text-base font-bold">
              Step-by-Step Mathematical Formula Explanations ({activeTab.toUpperCase()})
            </h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {activeRes.formula_steps.map((step) => (
              <FormulaCard key={step.name} step={step} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
