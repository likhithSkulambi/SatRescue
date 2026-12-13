import { useEffect, useState } from "react";
import { Navigation, Plus, ShieldAlert, Truck } from "lucide-react";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useSimulation } from "../context/SimulationContext";

export function RescueOperationsPage() {
  const { refreshAll, refreshTick, setApiError } = useSimulation();
  const [requests, setRequests] = useState([]);
  const [teams, setTeams] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [selectedReq, setSelectedReq] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [showAddTeam, setShowAddTeam] = useState(false);
  const [teamForm, setTeamForm] = useState({
    name: "",
    base_location: "Bengaluru",
    latitude: 12.9716,
    longitude: 77.5946,
    capabilities: "Medical, Evacuation, USAR",
  });

  const load = async () => {
    try {
      const [reqs, tms, asg] = await Promise.all([
        api.listEmergencyRequests(),
        api.listRescueTeams(),
        api.listAssignments(),
      ]);
      setRequests(reqs);
      setTeams(tms);
      setAssignments(asg);
      if (selectedReq) {
        const rec = await api.getTeamRecommendations(selectedReq.id);
        setRecommendations(rec.candidates);
      } else if (reqs.length > 0) {
        const open = reqs.find((r) => r.rescue_workflow_status !== "Resolved") || reqs[0];
        setSelectedReq(open);
        const rec = await api.getTeamRecommendations(open.id);
        setRecommendations(rec.candidates);
      }
    } catch (err) {
      setApiError(err.message);
    }
  };

  useEffect(() => {
    load();
  }, [refreshTick]);

  const selectEmergency = async (req) => {
    setSelectedReq(req);
    try {
      const rec = await api.getTeamRecommendations(req.id);
      setRecommendations(rec.candidates);
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleOverridePriority = async (reqId, priorityCode) => {
    try {
      await api.overridePriority(reqId, { priority_code: priorityCode });
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleAssignTeam = async (reqId, teamId = null) => {
    try {
      await api.assignRescueTeam({ emergency_request_id: reqId, rescue_team_id: teamId });
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleWorkflowUpdate = async (assignId, workflowStatus) => {
    try {
      await api.updateAssignmentStatus(assignId, { workflow_status: workflowStatus });
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  const handleCreateTeam = async (e) => {
    e.preventDefault();
    try {
      await api.createRescueTeam({
        ...teamForm,
        latitude: Number(teamForm.latitude),
        longitude: Number(teamForm.longitude),
      });
      setShowAddTeam(false);
      setTeamForm({ ...teamForm, name: "" });
      await refreshAll();
      await load();
    } catch (err) {
      setApiError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-cyan-400" /> Emergency Prioritization & Rescue Operations
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Transparent rule-based P1–P4 dispatch scoring, Haversine straight-line recommendations, and rescue workflow tracking
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowAddTeam((s) => !s)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold"
        >
          <Plus className="w-3.5 h-3.5" /> Add Virtual Rescue Team
        </button>
      </div>

      {showAddTeam && (
        <form
          onSubmit={handleCreateTeam}
          className="rounded-xl border border-cyan-500/40 bg-white dark:bg-navy-900 p-4 grid grid-cols-1 sm:grid-cols-5 gap-3 text-xs"
        >
          <input
            type="text"
            required
            placeholder="Team Name"
            value={teamForm.name}
            onChange={(e) => setTeamForm({ ...teamForm, name: e.target.value })}
            className="px-3 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950"
          />
          <input
            type="text"
            required
            placeholder="Base City"
            value={teamForm.base_location}
            onChange={(e) => setTeamForm({ ...teamForm, base_location: e.target.value })}
            className="px-3 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950"
          />
          <input
            type="text"
            required
            placeholder="Capabilities"
            value={teamForm.capabilities}
            onChange={(e) => setTeamForm({ ...teamForm, capabilities: e.target.value })}
            className="px-3 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950"
          />
          <div className="flex gap-1.5">
            <input
              type="number"
              step="0.01"
              value={teamForm.latitude}
              onChange={(e) => setTeamForm({ ...teamForm, latitude: e.target.value })}
              className="w-1/2 px-2 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 font-mono"
            />
            <input
              type="number"
              step="0.01"
              value={teamForm.longitude}
              onChange={(e) => setTeamForm({ ...teamForm, longitude: e.target.value })}
              className="w-1/2 px-2 py-1.5 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-950 font-mono"
            />
          </div>
          <button type="submit" className="px-3 py-1.5 rounded bg-emerald-600 text-white font-semibold">
            Save Team
          </button>
        </form>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Emergency Queue with Rule-Based Scoring & Manual Priority Override */}
        <div className="xl:col-span-6 rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
          <h2 className="text-sm font-semibold">Prioritized Emergency Requests ({requests.length})</h2>
          <div className="space-y-2.5 max-h-[460px] overflow-y-auto">
            {requests.map((r) => (
              <div
                key={r.id}
                onClick={() => selectEmergency(r)}
                className={`p-3.5 rounded-xl border cursor-pointer transition ${
                  selectedReq?.id === r.id
                    ? "border-cyan-500 bg-cyan-500/10"
                    : "border-slate-200 dark:border-navy-800 bg-slate-50 dark:bg-navy-950"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-cyan-400">{r.request_code}</span>
                    <span className="text-xs font-semibold">{r.emergency_type}</span>
                    <StatusBadge value={r.priority_code} />
                  </div>
                  <StatusBadge value={r.rescue_workflow_status} />
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-1.5">{r.message_text}</p>
                {r.priority_rationale && (
                  <p className="text-[11px] text-slate-400 mt-1 font-mono">{r.priority_rationale}</p>
                )}
                <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-xs" onClick={(e) => e.stopPropagation()}>
                  <div className="flex items-center gap-1">
                    <span className="text-[11px] text-slate-400 mr-1">Override:</span>
                    {["P1", "P2", "P3", "P4"].map((p) => (
                      <button
                        key={p}
                        type="button"
                        onClick={() => handleOverridePriority(r.id, p)}
                        className={`px-2 py-0.5 rounded text-[11px] border ${
                          r.priority_code === p ? "border-cyan-400 bg-cyan-500/20 font-semibold" : "border-navy-700"
                        }`}
                      >
                        {p}
                      </button>
                    ))}
                  </div>
                  {r.rescue_workflow_status !== "Resolved" && r.rescue_workflow_status !== "Team Assigned" && r.rescue_workflow_status !== "Rescue In Progress" && (
                    <button
                      type="button"
                      onClick={() => handleAssignTeam(r.id)}
                      className="px-2.5 py-1 rounded bg-cyan-600 hover:bg-cyan-500 text-white text-[11px] font-semibold"
                    >
                      Auto-Assign Best Team
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Haversine Team Recommendations */}
        <div className="xl:col-span-6 rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <Navigation className="w-4 h-4 text-cyan-400" />
              Haversine Rescue Team Recommendations {selectedReq ? `for ${selectedReq.request_code}` : ""}
            </h2>
          </div>
          <p className="text-[11px] text-amber-400">
            Note: Straight-line geodesic distances (Haversine formula) — actual navigable road rescue routes depend on terrain and disaster damage.
          </p>
          <div className="space-y-2.5 max-h-[410px] overflow-y-auto">
            {recommendations.map((c) => (
              <div
                key={c.team_id}
                className={`p-3 rounded-xl border text-xs flex flex-wrap items-center justify-between gap-2 ${
                  c.recommended
                    ? "border-emerald-500/50 bg-emerald-500/10"
                    : "border-slate-200 dark:border-navy-800 bg-slate-50 dark:bg-navy-950"
                }`}
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-cyan-400">{c.team_code}</span>
                    <span className="font-semibold">{c.name}</span>
                    {c.recommended && (
                      <span className="px-2 py-0.5 rounded-full bg-emerald-500 text-navy-950 text-[10px] font-bold">
                        RECOMMENDED
                      </span>
                    )}
                    <StatusBadge value={c.availability} />
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    Base: {c.base_location} • Straight-line: <strong>{c.straight_line_distance_km} km</strong> • Match: {c.capability_match_pct}%
                  </div>
                  <div className="text-[11px] text-slate-500 mt-0.5">Capabilities: {c.capabilities}</div>
                </div>
                {selectedReq && c.availability === "Available" && (
                  <button
                    type="button"
                    onClick={() => handleAssignTeam(selectedReq.id, c.team_id)}
                    className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-semibold"
                  >
                    Dispatch
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Active Rescue Workflow Assignments + Rescue Fleet Table */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Truck className="w-4 h-4 text-cyan-400" /> Rescue Dispatch Workflow ({assignments.length})
          </h2>
          {assignments.length === 0 ? (
            <p className="text-xs text-slate-400 py-4">No teams dispatched yet. Select an emergency above to dispatch.</p>
          ) : (
            <div className="space-y-2.5">
              {assignments.map((a) => {
                const req = requests.find((r) => r.id === a.emergency_request_id);
                const tm = teams.find((t) => t.id === a.rescue_team_id);
                return (
                  <div key={a.id} className="p-3 rounded-lg border border-slate-200 dark:border-navy-800 bg-slate-50 dark:bg-navy-950 text-xs space-y-2">
                    <div className="flex items-center justify-between">
                      <div>
                        <span className="font-mono text-cyan-400 mr-2">{req?.request_code || `SOS#${a.emergency_request_id}`}</span>
                        <strong>{tm?.name || `Team#${a.rescue_team_id}`}</strong> ({a.straight_line_distance_km} km straight-line)
                      </div>
                      <StatusBadge value={a.status} />
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {["Team Assigned", "Rescue In Progress", "Resolved"].map((st) => (
                        <button
                          key={st}
                          type="button"
                          disabled={a.status === st}
                          onClick={() => handleWorkflowUpdate(a.id, st)}
                          className={`px-2.5 py-1 rounded text-[11px] border ${
                            a.status === st
                              ? "bg-cyan-500/20 border-cyan-500 text-cyan-300 font-semibold"
                              : "border-slate-300 dark:border-navy-700 hover:border-cyan-500/50"
                          }`}
                        >
                          {st}
                        </button>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 p-4 space-y-3">
          <h2 className="text-sm font-semibold">Virtual Rescue Units Roster ({teams.length})</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-navy-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-2">Code</th>
                  <th className="py-2 pr-2">Unit</th>
                  <th className="py-2 pr-2">Base</th>
                  <th className="py-2 pr-2">Availability</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-navy-800">
                {teams.map((t) => (
                  <tr key={t.id}>
                    <td className="py-2 pr-2 font-mono text-cyan-400">{t.team_code}</td>
                    <td className="py-2 pr-2 font-medium">{t.name}</td>
                    <td className="py-2 pr-2">{t.base_location}</td>
                    <td className="py-2 pr-2"><StatusBadge value={t.availability} /></td>
                    <td className="py-2">{t.rescue_status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
