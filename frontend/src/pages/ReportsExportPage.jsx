import { useState } from "react";
import { Download, FileSpreadsheet, FileText, Lock, ShieldCheck } from "lucide-react";
import { api } from "../api/client";

export function ReportsExportPage() {
  const [maskIds, setMaskIds] = useState(true);
  const [previewJson, setPreviewJson] = useState(null);
  const [loadingJson, setLoadingJson] = useState(false);

  const handleLoadJson = async () => {
    setLoadingJson(true);
    try {
      const data = await api.getSummaryJson();
      setPreviewJson(data);
    } finally {
      setLoadingJson(false);
    }
  };

  const downloadJson = async () => {
    const data = previewJson || (await api.getSummaryJson());
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "SatRescue_Simulation_Report.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold flex items-center gap-2">
          <FileText className="w-5 h-5 text-cyan-400" /> Reports & Data Export Center
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Generate academic PDF reports, link budget experiments, communication logs, and privacy-aware subscriber CSV exports
        </p>
      </div>

      {/* Privacy Control */}
      <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-2">
          <Lock className="w-4 h-4 text-cyan-400" />
          <span>
            <strong>Privacy Guard:</strong> Mask simulated subscriber phone identifier suffixes in CSV exports (academic prototype compliance).
          </span>
        </div>
        <label className="inline-flex items-center gap-2 font-semibold cursor-pointer">
          <input type="checkbox" checked={maskIds} onChange={(e) => setMaskIds(e.target.checked)} />
          Mask Identifiers ({maskIds ? "Enabled" : "Disabled"})
        </label>
      </div>

      {/* Export Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-5 space-y-3">
          <div className="flex items-center gap-2 font-semibold text-sm text-rose-400">
            <FileText className="w-4 h-4" /> Complete Academic PDF Summary
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Includes project title, active satellite/disaster config, ITU-R P.525 equations, calculated results, embedded LEO/MEO/GEO chart, network stats, findings, conclusion, and limitations.
          </p>
          <a
            href="/api/reports/simulation-summary.pdf"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold"
          >
            <Download className="w-3.5 h-3.5" /> Download PDF Report
          </a>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-5 space-y-3">
          <div className="flex items-center gap-2 font-semibold text-sm text-emerald-400">
            <FileSpreadsheet className="w-4 h-4" /> Subscriber Location Records (CSV)
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Exports subscriber coordinates, location states, battery, link margins, terrestrial status, and emergency priority.
          </p>
          <a
            href={`/api/reports/subscribers.csv?mask_identifiers=${maskIds}`}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
          >
            <Download className="w-3.5 h-3.5" /> Export Subscribers CSV
          </a>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-5 space-y-3">
          <div className="flex items-center gap-2 font-semibold text-sm text-cyan-400">
            <FileSpreadsheet className="w-4 h-4" /> Emergency Communication Logs (CSV)
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Exports every SOS/Text transmission attempt, uplink/downlink margins, delays, packet error probability, and retry status.
          </p>
          <a
            href="/api/reports/communication-logs.csv"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold"
          >
            <Download className="w-3.5 h-3.5" /> Export Comms Logs CSV
          </a>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-5 space-y-3">
          <div className="flex items-center gap-2 font-semibold text-sm text-purple-400">
            <ShieldCheck className="w-4 h-4" /> Rescue Assignments (CSV)
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Exports rescue unit dispatch records, Haversine straight-line distances, workflow statuses, and resolution timestamps.
          </p>
          <a
            href="/api/reports/rescue-assignments.csv"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold"
          >
            <Download className="w-3.5 h-3.5" /> Export Rescue CSV
          </a>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-5 space-y-3 md:col-span-2">
          <div className="flex items-center gap-2 font-semibold text-sm text-amber-400">
            <FileText className="w-4 h-4" /> Link Budget, Experiments & Full Simulation Bundle (JSON)
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Complete machine-readable snapshot containing link budget baselines, What-If experiment results, disaster settings, and analytics metrics.
          </p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={downloadJson}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold"
            >
              <Download className="w-3.5 h-3.5" /> Download JSON Bundle
            </button>
            <button
              type="button"
              onClick={handleLoadJson}
              className="px-4 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs"
            >
              {loadingJson ? "Loading..." : "Preview JSON Snapshot"}
            </button>
          </div>
        </div>
      </div>

      {previewJson && (
        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4">
          <h2 className="text-sm font-semibold mb-2">JSON Summary Preview</h2>
          <pre className="text-[11px] font-mono bg-slate-100 dark:bg-navy-950 p-3 rounded-lg max-h-80 overflow-auto">
            {JSON.stringify(previewJson, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
