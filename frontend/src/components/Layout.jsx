import { useState } from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Calculator,
  ChevronLeft,
  ChevronRight,
  CloudLightning,
  Database,
  FileText,
  FlaskConical,
  Info,
  LayoutDashboard,
  Map as MapIcon,
  Moon,
  Pause,
  Play,
  Radio,
  RotateCcw,
  Satellite,
  ShieldAlert,
  StepForward,
  Sun,
} from "lucide-react";
import { useSimulation } from "../context/SimulationContext";

const NAV_ITEMS = [
  { to: "/", label: "Overview Dashboard", icon: LayoutDashboard },
  { to: "/satellite", label: "Satellite Configuration", icon: Satellite },
  { to: "/link-budget", label: "Link Budget Simulator", icon: Calculator },
  { to: "/experiments", label: "What-If Experiments", icon: FlaskConical },
  { to: "/coverage-map", label: "Network Coverage Map", icon: MapIcon },
  { to: "/subscribers", label: "Subscriber Location DB", icon: Database },
  { to: "/disaster", label: "Disaster Simulation", icon: CloudLightning },
  { to: "/emergency-sos", label: "Emergency Communication", icon: Radio },
  { to: "/rescue", label: "Rescue Operations", icon: ShieldAlert },
  { to: "/analytics", label: "Simulation Analytics", icon: BarChart3 },
  { to: "/reports", label: "Reports and Export", icon: FileText },
  { to: "/about", label: "About the Project", icon: Info },
];

export function Layout({ children }) {
  const [collapsed, setCollapsed] = useState(false);
  const {
    darkMode,
    setDarkMode,
    simRun,
    overview,
    apiError,
    setApiError,
    startSim,
    pauseSim,
    stepSim,
    resetSim,
  } = useSimulation();

  const isRunning = simRun?.status === "Running";

  return (
    <div className="min-h-screen flex bg-slate-100 dark:bg-navy-950 text-slate-900 dark:text-slate-100">
      {/* Collapsible Aerospace Sidebar */}
      <aside
        className={`${
          collapsed ? "w-20" : "w-68"
        } shrink-0 border-r border-slate-200 dark:border-navy-800 bg-white dark:bg-navy-900 flex flex-col transition-all duration-200`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-slate-200 dark:border-navy-800">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-9 h-9 rounded-lg bg-cyan-500/15 border border-cyan-500/40 flex items-center justify-center shrink-0">
              <Satellite className="w-5 h-5 text-cyan-500" />
            </div>
            {!collapsed && (
              <div className="leading-tight">
                <div className="font-bold text-sm tracking-wide text-slate-900 dark:text-white">SatRescue</div>
                <div className="text-[11px] text-cyan-600 dark:text-cyan-400">Emergency Link Sim</div>
              </div>
            )}
          </div>
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            aria-label="Toggle sidebar"
            className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-navy-800"
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto py-3 px-2.5 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                title={item.label}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 border border-cyan-500/30"
                      : "text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>

        {!collapsed && (
          <div className="p-3 m-2.5 rounded-lg bg-slate-100 dark:bg-navy-950 border border-slate-200 dark:border-navy-800 text-[11px] text-slate-500 dark:text-slate-400">
            <div className="font-semibold text-slate-700 dark:text-slate-200">Academic Prototype</div>
            <div>Simulated Karnataka emergency network & ITU-R P.525 link model.</div>
          </div>
        )}
      </aside>

      {/* Main Content Shell */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Global Simulation & Telemetry Header */}
        <header className="h-16 px-4 lg:px-6 border-b border-slate-200 dark:border-navy-800 bg-white/90 dark:bg-navy-900/90 backdrop-blur flex items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-cyan-500/10 text-cyan-700 dark:text-cyan-300 border border-cyan-500/30 font-medium">
              <Activity className="w-3.5 h-3.5" />
              {overview?.active_satellite?.name || "Loading Satellite..."}
            </span>
            <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-500/10 text-amber-700 dark:text-amber-300 border border-amber-500/30">
              Scenario: {overview?.current_disaster?.name || "Clear Sky"}
            </span>
            <span className="hidden sm:inline font-mono text-slate-500 dark:text-slate-400">
              T+{Math.round(simRun?.elapsed_sim_seconds || 0)}s (Tick {simRun?.tick_count || 0})
            </span>
          </div>

          <div className="flex items-center gap-2">
            {isRunning ? (
              <button
                type="button"
                onClick={pauseSim}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500/15 text-amber-600 dark:text-amber-300 border border-amber-500/30 text-xs font-semibold hover:bg-amber-500/25"
              >
                <Pause className="w-3.5 h-3.5" /> Pause
              </button>
            ) : (
              <button
                type="button"
                onClick={startSim}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30 text-xs font-semibold hover:bg-emerald-500/25"
              >
                <Play className="w-3.5 h-3.5" /> Start
              </button>
            )}
            <button
              type="button"
              onClick={() => stepSim(15)}
              title="Advance simulation by 15s"
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 text-xs hover:bg-slate-100 dark:hover:bg-navy-800"
            >
              <StepForward className="w-3.5 h-3.5" /> Step
            </button>
            <button
              type="button"
              onClick={resetSim}
              title="Reset simulation clock and satellite start point"
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-navy-700 text-xs hover:bg-slate-100 dark:hover:bg-navy-800"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Reset
            </button>

            <button
              type="button"
              onClick={() => setDarkMode((d) => !d)}
              aria-label="Toggle color theme"
              className="p-2 rounded-lg border border-slate-300 dark:border-navy-700 hover:bg-slate-100 dark:hover:bg-navy-800"
            >
              {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-navy-800" />}
            </button>
          </div>
        </header>

        {apiError && (
          <div className="mx-4 lg:mx-6 mt-3 px-4 py-2.5 rounded-lg bg-rose-500/15 border border-rose-500/40 text-rose-700 dark:text-rose-200 text-xs flex items-center justify-between">
            <span>API Notice: {apiError}</span>
            <button type="button" onClick={() => setApiError(null)} className="underline ml-4">
              Dismiss
            </button>
          </div>
        )}

        <main className="flex-1 p-4 lg:p-6 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}
