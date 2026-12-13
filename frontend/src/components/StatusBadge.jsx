export function StatusBadge({ value }) {
  const styles = {
    Excellent: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    Good: "bg-cyan-500/15 text-cyan-400 border-cyan-500/30",
    Reliable: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    Delivered: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    Acknowledged: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    Available: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    Resolved: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    Marginal: "bg-amber-500/15 text-amber-400 border-amber-500/30",
    Queued: "bg-amber-500/15 text-amber-400 border-amber-500/30",
    Retrying: "bg-amber-500/15 text-amber-400 border-amber-500/30",
    Dispatched: "bg-cyan-500/15 text-cyan-400 border-cyan-500/30",
    Busy: "bg-amber-500/15 text-amber-400 border-amber-500/30",
    "Team Assigned": "bg-cyan-500/15 text-cyan-400 border-cyan-500/30",
    "Rescue In Progress": "bg-amber-500/15 text-amber-400 border-amber-500/30",
    "SOS Received": "bg-rose-500/15 text-rose-400 border-rose-500/30",
    "SOS Active": "bg-rose-500/15 text-rose-400 border-rose-500/30",
    Failed: "bg-rose-500/15 text-rose-400 border-rose-500/30",
    "No Gateway": "bg-rose-500/15 text-rose-400 border-rose-500/30",
    Unavailable: "bg-slate-500/15 text-slate-400 border-slate-500/30",
    "Out of Coverage": "bg-slate-500/20 text-slate-400 border-slate-500/30",
    P1: "bg-rose-600 text-white border-rose-500 font-bold",
    P2: "bg-orange-500/20 text-orange-400 border-orange-500/40 font-semibold",
    P3: "bg-amber-500/15 text-amber-400 border-amber-500/30",
    P4: "bg-slate-500/15 text-slate-400 border-slate-500/30",
  };
  const cls = styles[value] || "bg-slate-500/15 text-slate-400 border-slate-500/30";
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs border whitespace-nowrap ${cls}`}>
      {value}
    </span>
  );
}
