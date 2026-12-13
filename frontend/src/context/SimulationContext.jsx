import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api } from "../api/client";

const SimulationContext = createContext(null);

export function SimulationProvider({ children }) {
  const [darkMode, setDarkMode] = useState(true);
  const [overview, setOverview] = useState(null);
  const [simRun, setSimRun] = useState(null);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState(null);
  const [refreshTick, setRefreshTick] = useState(0);
  const timerRef = useRef(null);

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) root.classList.add("dark");
    else root.classList.remove("dark");
  }, [darkMode]);

  const refreshAll = useCallback(async () => {
    try {
      const [ov, run] = await Promise.all([api.getOverview(), api.getSimulationStatus()]);
      setOverview(ov);
      setSimRun(run);
      setApiError(null);
      setRefreshTick((t) => t + 1);
    } catch (err) {
      setApiError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  // Automatic simulation tick loop when status === "Running"
  useEffect(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (simRun?.status === "Running") {
      timerRef.current = setInterval(async () => {
        try {
          await api.stepSimulation({ step_seconds: 15 });
          await refreshAll();
        } catch (err) {
          setApiError(err.message);
        }
      }, 2500);
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [simRun?.status, refreshAll]);

  const startSim = async () => {
    await api.startSimulation({});
    await refreshAll();
  };
  const pauseSim = async () => {
    await api.pauseSimulation();
    await refreshAll();
  };
  const stepSim = async (seconds = 15) => {
    await api.stepSimulation({ step_seconds: seconds });
    await refreshAll();
  };
  const resetSim = async () => {
    await api.resetSimulation();
    await refreshAll();
  };

  return (
    <SimulationContext.Provider
      value={{
        darkMode,
        setDarkMode,
        overview,
        simRun,
        loading,
        apiError,
        setApiError,
        refreshTick,
        refreshAll,
        startSim,
        pauseSim,
        stepSim,
        resetSim,
      }}
    >
      {children}
    </SimulationContext.Provider>
  );
}

export function useSimulation() {
  const ctx = useContext(SimulationContext);
  if (!ctx) throw new Error("useSimulation must be used inside SimulationProvider");
  return ctx;
}
