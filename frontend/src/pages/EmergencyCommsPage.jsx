import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, MapPin, Radio, RefreshCw, Send, Smartphone } from "lucide-react";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useSimulation } from "../context/SimulationContext";

const EMERGENCY_TYPES = [
  "Medical emergency",
  "Trapped person",
  "Food and water shortage",
  "Evacuation request",
  "Missing person",
  "Infrastructure damage",
  "General assistance",
];

export function EmergencyCommsPage() {
  const { refreshAll, refreshTick, setApiError } = useSimulation();
  const [subscribers, setSubscribers] = useState([]);
  const [requests, setRequests] = useState([]);
  const [logs, setLogs] = useState([]);
  const [selectedHopTrace, setSelectedHopTrace] = useState(null);
  const [animStep, setAnimStep] = useState(-1);

  const [form, setForm] = useState({
    subscriber_id: "",
    emergency_type: "Medical emergency",
    message_type: "SOS",
    reported_severity: "Critical",
    message_text: "Landslide blocked road access; requesting urgent medical evacuation.",
    share_gps: true,
    message_size_bytes: 256,
    max_retries: 3,
    manual_priority: "",
  });

  const load = async () => {
    try {
      const [subs, reqs, lg] = await Promise.all([
        api.listSubscribers(),
        api.listEmergencyRequests(),
        api.listCommLogs(50),
      ]);
      setSubscribers(subs);
      setRequests(reqs);
      setLogs(lg);
      if (!form.subscriber_id && subs.length > 0) {
        setForm((f) => ({ ...f, subscriber_id: String(subs[0].id) }));
      }
      if (!selectedHopTrace && lg.length > 0 && lg[0].hop_trace_json) {
        setSelectedHopTrace(lg[0]);
      }
    } catch (err) {
      setApiError(err.message);
    }
  };

  useEffect(() => {
    load();
  }, [refreshTick]);

  const animateSequence = (log) => {
    setSelectedHopTrace(log);
    setAnimStep(0);
    [1, 2, 3, 4].forEach((stepIdx) => {
      setTimeout(() => setAnimStep(stepIdx), stepIdx * 350);
    });
  };

  const handleSend = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...form,
        subscriber_id: Number(form.subscriber_id),
        message_size_bytes: Number(form.message_size_bytes),
        max_retries: Number(form.max_retries),
        manual_priority: form.manual_priority || null,
      };
      const res = await api.sendEmergencyMessage(payload);
      animateSequence(res.transmission_log);
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleRetry = async (reqId) => {
    try {
      const res = await api.retryEmergencyRequest(reqId);
      animateSequence(res.transmission_log);
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleAck = async (reqId) => {
    await api.acknowledgeEmergencyRequest(reqId);
    await refreshAll();
    await load();
  };

  const selectedSub = subscribers.find((s) => String(s.id) === String(form.subscriber_id));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <Radio className="w-5 h-5 text-rose-400" /> Emergency SOS Satellite-Phone Interface
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Virtual handset transmission engine with physical link checks, store-and-forward queuing & educational AWGN PEP model
          </p>
        </div>
        <span className="text-[11px] px-3 py-1 rounded-full bg-rose-500/10 border border-rose-500/30 text-rose-400">
          Simulation Only — No real emergency services are contacted
        </span>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Virtual Satellite Phone Handset */}
        <form
          onSubmit={handleSend}
          className="xl:col-span-5 rounded-2xl border-2 border-navy-700 bg-white dark:bg-navy-900 p-5 space-y-4 shadow-xl"
        >
          <div className="flex items-center justify-between border-b border-slate-200 dark:border-navy-800 pb-3">
            <div className="flex items-center gap-2 font-semibold text-sm">
              <Smartphone className="w-4 h-4 text-cyan-400" /> Virtual SatPhone Terminal
            </div>
            {selectedSub && <StatusBadge value={selectedSub.communication_status} />}
          </div>

          {selectedSub && (
            <div className="p-3 rounded-lg bg-slate-100 dark:bg-navy-950 text-xs grid grid-cols-2 gap-2 font-mono">
              <div>Margin: <strong>{selectedSub.link_margin_db?.toFixed(2) ?? "—"} dB</strong></div>
              <div>Elev: <strong>{selectedSub.elevation_angle_deg?.toFixed(1) ?? "—"}°</strong></div>
              <div>Batt: <strong>{selectedSub.battery_percent.toFixed(0)}%</strong></div>
              <div>Terr: <strong>{selectedSub.terrestrial_signal_available ? "Up" : "Outage"}</strong></div>
            </div>
          )}

          <div>
            <label className="block text-xs font-medium mb-1">Select Subscriber Terminal</label>
            <select
              value={form.subscriber_id}
              onChange={(e) => setForm({ ...form, subscriber_id: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
            >
              {subscribers.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.subscriber_code} — {s.name} ({s.region_name}) [{s.communication_status}]
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Transmission Mode</label>
              <select
                value={form.message_type}
                onChange={(e) => setForm({ ...form, message_type: e.target.value })}
                className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
              >
                <option value="SOS">SOS Distress</option>
                <option value="TEXT">Text Message</option>
                <option value="GPS_PING">GPS Coordinate Beacon</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Emergency Type</label>
              <select
                value={form.emergency_type}
                onChange={(e) => setForm({ ...form, emergency_type: e.target.value })}
                className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
              >
                {EMERGENCY_TYPES.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Reported Severity</label>
              <select
                value={form.reported_severity}
                onChange={(e) => setForm({ ...form, reported_severity: e.target.value })}
                className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
              >
                <option value="Critical">Critical</option>
                <option value="High">High</option>
                <option value="Moderate">Moderate</option>
                <option value="Low">Low</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Priority Override</label>
              <select
                value={form.manual_priority}
                onChange={(e) => setForm({ ...form, manual_priority: e.target.value })}
                className="w-full px-3 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
              >
                <option value="">Auto Rule-Based</option>
                <option value="P1">P1: Critical</option>
                <option value="P2">P2: High</option>
                <option value="P3">P3: Moderate</option>
                <option value="P4">P4: Low</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Emergency Message Payload</label>
            <textarea
              rows={3}
              required
              value={form.message_text}
              onChange={(e) => setForm({ ...form, message_text: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 text-xs"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <label className="inline-flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={form.share_gps}
                onChange={(e) => setForm({ ...form, share_gps: e.target.checked })}
              />
              <MapPin className="w-3.5 h-3.5 text-cyan-400" /> Attach Simulated GPS
            </label>
            <div className="flex items-center gap-2">
              <span className="text-slate-400">Size (bytes):</span>
              <input
                type="number"
                min={32}
                max={4096}
                value={form.message_size_bytes}
                onChange={(e) => setForm({ ...form, message_size_bytes: e.target.value })}
                className="w-20 px-2 py-1 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 font-mono"
              />
            </div>
          </div>

          <button
            type="submit"
            className="w-full py-2.5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-semibold text-sm flex items-center justify-center gap-2"
          >
            <Send className="w-4 h-4" /> Transmit via Satellite Link
          </button>
        </form>

        {/* End-to-End Hop Sequence & Live Transmission Queue */}
        <div className="xl:col-span-7 space-y-6">
          {/* Animated Sequence Visualizer */}
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">End-to-End Emergency Message Path Visualization</h2>
              {selectedHopTrace && <StatusBadge value={selectedHopTrace.status} />}
            </div>

            {selectedHopTrace?.hop_trace_json?.sequence ? (
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  {selectedHopTrace.hop_trace_json.sequence.map((hop, idx) => {
                    const active = animStep === -1 || idx <= animStep;
                    const blocked = hop.status === "Blocked" || hop.status === "Buffered";
                    return (
                      <div key={hop.node} className="flex items-center gap-2">
                        <div
                          className={`p-3 rounded-xl border text-xs min-w-[125px] transition-all duration-300 ${
                            !active
                              ? "opacity-35 border-navy-800"
                              : blocked
                              ? "border-amber-500/60 bg-amber-500/10"
                              : "border-cyan-500/50 bg-cyan-500/10"
                          }`}
                        >
                          <div className="font-semibold text-cyan-400">{hop.node}</div>
                          <div className="text-[11px] truncate max-w-[140px]">{hop.label}</div>
                          <div className="mt-1 text-[10px] font-mono text-slate-400">
                            {hop.status} {hop.delay_ms ? `(${hop.delay_ms} ms)` : ""}
                          </div>
                        </div>
                        {idx < 4 && <ArrowRight className="w-4 h-4 text-slate-500 shrink-0" />}
                      </div>
                    );
                  })}
                </div>
                {selectedHopTrace.failure_reason && (
                  <div className="p-2.5 rounded-lg bg-amber-500/15 border border-amber-500/30 text-xs text-amber-300">
                    Store-and-Forward / Failure Detail: {selectedHopTrace.failure_reason}
                  </div>
                )}
                <div className="text-[11px] text-slate-400 font-mono">
                  Educational AWGN PEP: {selectedHopTrace.packet_error_prob} | Uplink Margin:{" "}
                  {selectedHopTrace.uplink_margin_db?.toFixed(2)} dB | Total Prop Delay:{" "}
                  {selectedHopTrace.propagation_delay_ms?.toFixed(2)} ms
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-400">Send a message to trace every hop.</p>
            )}
          </div>

          {/* Emergency Request Queue & Store-and-Forward Retry */}
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
            <h2 className="text-sm font-semibold">Emergency Requests & Store-and-Forward Queue ({requests.length})</h2>
            <div className="max-h-72 overflow-y-auto overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 dark:border-navy-800 text-slate-400">
                  <tr>
                    <th className="py-2 pr-2">Code</th>
                    <th className="py-2 pr-2">Type</th>
                    <th className="py-2 pr-2">Priority</th>
                    <th className="py-2 pr-2">Tx Status</th>
                    <th className="py-2 pr-2">Retries</th>
                    <th className="py-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-navy-800">
                  {requests.map((r) => (
                    <tr key={r.id}>
                      <td className="py-2 pr-2 font-mono text-cyan-400">{r.request_code}</td>
                      <td className="py-2 pr-2">{r.emergency_type}</td>
                      <td className="py-2 pr-2"><StatusBadge value={r.priority_code} /></td>
                      <td className="py-2 pr-2"><StatusBadge value={r.transmission_status} /></td>
                      <td className="py-2 pr-2 font-mono">{r.retry_count}/{r.max_retries}</td>
                      <td className="py-2 text-right space-x-1.5 whitespace-nowrap">
                        {["Queued", "Retrying", "Failed"].includes(r.transmission_status) && (
                          <button
                            type="button"
                            onClick={() => handleRetry(r.id)}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded bg-amber-500/20 text-amber-300 text-[11px]"
                          >
                            <RefreshCw className="w-3 h-3" /> Retry
                          </button>
                        )}
                        {r.transmission_status === "Delivered" && (
                          <button
                            type="button"
                            onClick={() => handleAck(r.id)}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded bg-emerald-500/20 text-emerald-300 text-[11px]"
                          >
                            <CheckCircle2 className="w-3 h-3" /> Ack
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Raw Communication Logs */}
          <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-2">
            <h2 className="text-sm font-semibold">Recent Transmission Logs (Click row to animate hop trace)</h2>
            <div className="max-h-56 overflow-y-auto space-y-1.5 text-xs">
              {logs.map((l) => (
                <button
                  key={l.id}
                  type="button"
                  onClick={() => animateSequence(l)}
                  className="w-full text-left p-2.5 rounded-lg bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-navy-800 hover:border-cyan-500/40 flex items-center justify-between gap-2"
                >
                  <div className="truncate">
                    <span className="font-mono text-cyan-400 mr-2">#{l.id} ({l.message_type})</span>
                    <span>{l.payload_preview}</span>
                  </div>
                  <StatusBadge value={l.status} />
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
