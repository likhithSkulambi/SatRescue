# SatRescue – Satellite-Phone Emergency Network

An interactive, full-stack engineering simulation platform for the **Satellite System Design** Activity Based Learning (ABL) micro-project. SatRescue models **ITU-R P.525 satellite link budget physics**, **spherical Earth satellite visibility**, a **relational subscriber location database**, **disaster network disruptions**, **store-and-forward SOS communications**, and **Haversine-guided emergency rescue dispatch** across Karnataka demonstration scenarios.

> **Academic Simulation Notice:** This software is an educational engineering prototype. All subscriber identities (`SATSIM-*`), locations, ground gateways, and emergency requests are simulated demonstration records. It does not connect to operational emergency services or commercial satellite modems.

---

## 1. Objectives

1. **Mathematical Link Budget Design & Evaluation:** Compute slant range, EIRP, ITU-R P.525 free-space path loss, environmental impairments, received power, thermal noise, SNR, $C/N_0$, $E_b/N_0$, $G/T$, link margin, sensitivity margin, and propagation delay across independent uplink, downlink, and gateway feeder hops.
2. **Subscriber Location Database & Disaster Response Coordination:** Maintain subscriber coordinates, location freshness states, GPS location history, disaster outages, rule-based emergency prioritization (`P1–P4`), and rescue unit recommendations.

---

## 2. Technology Stack

- **Frontend:** React 18, Vite, Tailwind CSS, Lucide React, Recharts, Leaflet + OpenStreetMap (with built-in Offline Vector Map Fallback), Three.js (3D orbital visualization), Vitest + Testing Library
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, NumPy, SciPy, ReportLab (PDF export), Uvicorn
- **Database:** SQLite (`backend/data/satrescue.db`, 11 relational tables with foreign keys & indexes)
- **Testing:** Pytest + HTTPX (backend), Vitest + React Testing Library (frontend)

---

## 3. Project Structure

```text
d:\OE-Project\
├── backend\
│   ├── app\
│   │   ├── config.py, database.py, main.py, models.py, schemas.py, seed.py
│   │   ├── routers\      # satellites, link_budget, subscribers, disaster, simulation, coverage, emergency, rescue, analytics, reports
│   │   └── services\     # link_budget.py, geometry.py, simulation_engine.py, prioritization.py, analytics.py, reports.py
│   ├── tests\            # test_link_budget.py, test_geometry.py, test_api_integration.py, test_simulation_rescue.py
│   └── requirements.txt
├── frontend\
│   ├── src\
│   │   ├── api\client.js
│   │   ├── context\SimulationContext.jsx
│   │   ├── components\   # Layout, CoverageMapView, SatelliteOrbit3D, WaterfallChart, FormulaCard, StatusBadge, ConfirmDialog
│   │   ├── pages\        # 12 interactive pages covering Dashboard, Satellites, Link Budget, What-If, Map, DB, Disaster, SOS, Rescue, Analytics, Reports, About
│   │   └── test\         # LinkBudgetPage.test.jsx, AppWorkflow.test.jsx
│   └── package.json
├── docs\
│   ├── ARCHITECTURE.md
│   ├── DATABASE_SCHEMA.md
│   ├── LINK_BUDGET_THEORY.md
│   └── TEST_REPORT.md
└── README.md
```

---

## 4. Installation & Execution (Windows PowerShell)

### Backend Setup

```powershell
cd d:\OE-Project\backend
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

FastAPI Swagger docs are automatically available at `http://127.0.0.1:8000/docs`.
SQLite schema creation and Karnataka demonstration seeding execute automatically on first startup.

### Frontend Setup

```powershell
cd d:\OE-Project\frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies all `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## 5. Core API Endpoints

- `GET /api/health` — Backend readiness probe
- `GET /api/analytics/overview` & `GET /api/analytics/detailed` — Live KPIs and SQLite analytics
- `GET/POST/PATCH /api/satellites`, `POST /api/satellites/{id}/activate` — LEO/MEO/GEO presets & parameters
- `POST /api/link-budget/calculate`, `/calculate-single`, `/sweep`, `/compare-orbits`, `GET/DELETE /api/link-budget/experiments`
- `GET/POST/PATCH/DELETE /api/subscribers`, `POST /api/subscribers/{id}/location`, `GET .../location-history`, `GET .../communication-history`
- `GET /api/coverage/snapshot`, `GET/PATCH /api/coverage/gateways/{id}` — Visibility footprint & gateway toggles
- `GET/POST/PATCH /api/disasters`, `POST /api/disasters/{id}/activate`, `POST /api/disasters/clear`
- `POST /api/simulation/start`, `/pause`, `/resume`, `/step`, `/reset`, `PATCH /api/simulation/config`
- `GET/POST /api/emergency/requests`, `POST /api/emergency/send`, `POST .../retry`, `POST .../acknowledge`, `PATCH .../priority`
- `GET/POST /api/rescue/teams`, `GET /api/rescue/recommendations/{req_id}`, `POST /api/rescue/assign`, `PATCH /api/rescue/assignments/{id}/status`
- `GET /api/reports/subscribers.csv`, `/communication-logs.csv`, `/rescue-assignments.csv`, `/simulation-summary.json`, `/simulation-summary.pdf`

---

## 6. Link Budget Equations & Sample Input/Output

See [docs/LINK_BUDGET_THEORY.md](docs/LINK_BUDGET_THEORY.md) for all 13 equations.

**Sample Nominal L-Band Handset Uplink (`1.621 GHz`, `780 km` LEO, `30°` Elevation, `1.5 W`, `0 dBi` Handset, `14 dBi` Sat Rx, `9600 bps`, `500 K`):**
- Slant Range: `1363.2 km`
- EIRP: `1.26 dBW`
- FSPL: `159.34 dB`
- Total Propagation Loss: `162.44 dB`
- Received Power: `-148.18 dBW` (`-118.18 dBm`)
- Thermal Noise Power (`25 kHz`): `-157.63 dBW`
- Available $E_b/N_0$: `13.61 dB` (`Link Margin = +7.11 dB` -> **Good**)
- One-Way Propagation Delay: `4.55 ms`

---

## 7. Automated Testing

```powershell
# Backend Pytest (18 tests)
cd d:\OE-Project\backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend Vitest + Production Build
cd d:\OE-Project\frontend
npm test
npm run build
```

---

## 8. Faculty Demonstration Workflow

1. **Overview Dashboard (`/`):** Show live KPIs, Karnataka map with Kodagu flood disaster zone, and active LEO sub-satellite footprint.
2. **Link Budget Simulator (`/link-budget`):** Adjust elevation angle (`10°` -> `30°`), doubling data rate (`4800` -> `9600 bps` drops $E_b/N_0$ by `3.01 dB`), inspect the Waterfall chart, and walk through the viva Formula Explanation cards.
3. **What-If Experiments (`/experiments`):** Compare LEO vs GEO delay & FSPL, clear-sky vs cyclone attenuation, and save a custom experiment against the baseline.
4. **Network Coverage Map (`/coverage-map`) & Subscriber DB (`/subscribers`):** Click a subscriber to inspect elevation, $P_r$, and margin; register a new fictional subscriber via map click; inspect GPS Location History.
5. **Disaster Simulation (`/disaster`):** Activate *Complete terrestrial network blackout* (`100%` terrestrial outage) and step simulation (`+20s`) to watch satellite orbital motion and link recalculations.
6. **Emergency Communication (`/emergency-sos`):** Send a Critical SOS from Kodagu (delivered via `Subscriber -> Satellite -> Gateway -> ECC -> Rescue`) and from Ladakh edge (`SUB-KA-012`, enters Store-and-Forward `Queued`), then switch to GEO satellite on Satellite Configuration and retry to see it deliver!
7. **Rescue Operations (`/rescue`):** Review rule-based `P1` scoring rationale, check Haversine straight-line recommendations, dispatch NDRF Kodagu Swiftwater Unit, and transition status through `Rescue In Progress -> Resolved`.
8. **Reports & Export (`/reports`):** Download the generated Academic PDF Simulation Summary and masked CSV exports.

---

## 9. Assumptions, Limitations & Future Enhancements

- **Orbital Propagation:** Simplified circular Keplerian ground-track model (not SGP4/SDP4 perturbed TLE propagation).
- **Channel & Error Model:** Educational BPSK/QPSK AWGN packet-error approximation; rain attenuation is frequency-scaled from scenario inputs rather than full ITU-R P.618 site-specific rainfall statistics.
- **Distance Estimation:** Rescue distances use Haversine straight-line geodesics rather than road-routing graphs.
- **Future Enhancements:** Multi-satellite Walker constellation handovers, SGP4 TLE orbit ingestion, ITU-R P.618/P.676 atmospheric models, and OpenRouteService navigable road-time routing.
