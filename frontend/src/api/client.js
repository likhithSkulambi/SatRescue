/** Centralized REST API client with clean error handling for SatRescue backend. */

const API_BASE = "";

async function request(path, options = {}) {
  const config = {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  };

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, config);
  } catch (err) {
    throw new Error(`Network error reaching backend API (${err.message}). Ensure FastAPI is running on port 8000.`);
  }

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") {
        detail = body.detail;
      } else if (Array.isArray(body.detail)) {
        detail = body.detail.map((d) => `${d.loc?.join(".")}: ${d.msg}`).join("; ");
      }
    } catch {
      // keep status code
    }
    throw new Error(detail);
  }

  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  health: () => request("/api/health"),

  // Analytics & Dashboard
  getOverview: () => request("/api/analytics/overview"),
  getDetailedAnalytics: () => request("/api/analytics/detailed"),

  // Satellites
  listSatellites: () => request("/api/satellites"),
  getActiveSatellite: () => request("/api/satellites/active"),
  createSatellite: (data) => request("/api/satellites", { method: "POST", body: JSON.stringify(data) }),
  updateSatellite: (id, data) => request(`/api/satellites/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  activateSatellite: (id) => request(`/api/satellites/${id}/activate`, { method: "POST" }),
  getOrbitalInfo: (id) => request(`/api/satellites/${id}/orbital-info`),

  // Link Budget & Experiments
  calculateSingleLink: (data) => request("/api/link-budget/calculate-single", { method: "POST", body: JSON.stringify(data) }),
  calculateMultiHop: (data) => request("/api/link-budget/calculate", { method: "POST", body: JSON.stringify(data) }),
  sweepParameter: (data) => request("/api/link-budget/sweep", { method: "POST", body: JSON.stringify(data) }),
  compareOrbits: (data) => request("/api/link-budget/compare-orbits", { method: "POST", body: JSON.stringify(data) }),
  listExperiments: () => request("/api/link-budget/experiments"),
  deleteExperiment: (id) => request(`/api/link-budget/experiments/${id}`, { method: "DELETE" }),

  // Coverage & Gateways
  getCoverageSnapshot: () => request("/api/coverage/snapshot"),
  listGateways: () => request("/api/coverage/gateways"),
  updateGateway: (id, data) => request(`/api/coverage/gateways/${id}`, { method: "PATCH", body: JSON.stringify(data) }),

  // Subscribers
  listSubscribers: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") qs.set(k, v);
    });
    const q = qs.toString();
    return request(`/api/subscribers${q ? `?${q}` : ""}`);
  },
  createSubscriber: (data) => request("/api/subscribers", { method: "POST", body: JSON.stringify(data) }),
  updateSubscriber: (id, data) => request(`/api/subscribers/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteSubscriber: (id) => request(`/api/subscribers/${id}`, { method: "DELETE" }),
  updateSubscriberLocation: (id, data) =>
    request(`/api/subscribers/${id}/location`, { method: "POST", body: JSON.stringify(data) }),
  getLocationHistory: (id) => request(`/api/subscribers/${id}/location-history`),
  getCommunicationHistory: (id) => request(`/api/subscribers/${id}/communication-history`),

  // Disasters
  listDisasters: () => request("/api/disasters"),
  getSeverityPresets: () => request("/api/disasters/severity-presets"),
  createDisaster: (data) => request("/api/disasters", { method: "POST", body: JSON.stringify(data) }),
  updateDisaster: (id, data) => request(`/api/disasters/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  activateDisaster: (id) => request(`/api/disasters/${id}/activate`, { method: "POST" }),
  clearDisaster: () => request("/api/disasters/clear", { method: "POST" }),

  // Simulation
  getSimulationStatus: () => request("/api/simulation/status"),
  startSimulation: (data = {}) => request("/api/simulation/start", { method: "POST", body: JSON.stringify(data) }),
  pauseSimulation: () => request("/api/simulation/pause", { method: "POST" }),
  resumeSimulation: () => request("/api/simulation/resume", { method: "POST" }),
  stepSimulation: (data = {}) => request("/api/simulation/step", { method: "POST", body: JSON.stringify(data) }),
  resetSimulation: () => request("/api/simulation/reset", { method: "POST" }),
  updateSimulationConfig: (data) => request("/api/simulation/config", { method: "PATCH", body: JSON.stringify(data) }),

  // Emergency SOS & Comms
  listEmergencyRequests: () => request("/api/emergency/requests"),
  sendEmergencyMessage: (data) => request("/api/emergency/send", { method: "POST", body: JSON.stringify(data) }),
  retryEmergencyRequest: (id) => request(`/api/emergency/requests/${id}/retry`, { method: "POST" }),
  acknowledgeEmergencyRequest: (id) => request(`/api/emergency/requests/${id}/acknowledge`, { method: "POST" }),
  overridePriority: (id, data) =>
    request(`/api/emergency/requests/${id}/priority`, { method: "PATCH", body: JSON.stringify(data) }),
  listCommLogs: (limit = 100) => request(`/api/emergency/logs?limit=${limit}`),

  // Rescue Operations
  listRescueTeams: () => request("/api/rescue/teams"),
  createRescueTeam: (data) => request("/api/rescue/teams", { method: "POST", body: JSON.stringify(data) }),
  getTeamRecommendations: (reqId) => request(`/api/rescue/recommendations/${reqId}`),
  listAssignments: () => request("/api/rescue/assignments"),
  assignRescueTeam: (data) => request("/api/rescue/assign", { method: "POST", body: JSON.stringify(data) }),
  updateAssignmentStatus: (id, data) =>
    request(`/api/rescue/assignments/${id}/status`, { method: "PATCH", body: JSON.stringify(data) }),

  // Reports
  getSummaryJson: () => request("/api/reports/simulation-summary.json"),
};
