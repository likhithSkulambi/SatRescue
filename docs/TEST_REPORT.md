# Test Cases & Verified Results – SatRescue

## 1. Backend Automated Test Suite (`pytest`)

Command:
```powershell
cd d:\OE-Project\backend
.\.venv\Scripts\python.exe -m pytest -v
```

Result: **18 passed in 0.97s** (2 deprecation warnings from third-party libraries `starlette` and `reportlab`).

| Test File | Test Case | Verified Scope & Reference Assertions | Status |
|---|---|---|---|
| `tests/test_link_budget.py` | `test_power_unit_conversion` | Watts $\leftrightarrow$ dBW conversions (`1 W = 0 dBW`, `2 W ≈ 3.0103 dBW`) | PASSED |
| `tests/test_link_budget.py` | `test_reference_fspl_1_6ghz_1000km` | ITU-R P.525 FSPL at `1.6 GHz` and `1000 km` $\approx 156.53\text{ dB}$ | PASSED |
| `tests/test_link_budget.py` | `test_reference_slant_range_at_90_deg` | At elevation $90^\circ$, slant range equals altitude (`550, 780, 8000, 35786 km`) | PASSED |
| `tests/test_link_budget.py` | `test_reference_propagation_delay_1000km` | Propagation delay over `1000 km` path $\approx 3.3356\text{ ms}$ ($\approx 3.34\text{ ms}$) | PASSED |
| `tests/test_link_budget.py` | `test_reference_doubling_data_rate_reduces_eb_n0` | Doubling $R_b$ (`4800 -> 9600 bps`) reduces $E_b/N_0$ by $\approx 3.0103\text{ dB}$ | PASSED |
| `tests/test_link_budget.py` | `test_eirp_received_power_noise_snr_margin` | EIRP, $P_r$, thermal noise $N$, SNR, and link margin consistency | PASSED |
| `tests/test_link_budget.py` | `test_link_classification_success_marginal_failure` | Success (`Good/Excellent`), `Marginal` (`0–3 dB`), and `Failed` (margin $< 0$ and $E < E_{\min}$) | PASSED |
| `tests/test_link_budget.py` | `test_invalid_zero_negative_inputs_rejected` | Pydantic validation rejects zero/negative frequency, bandwidth, power, noise temp | PASSED |
| `tests/test_geometry.py` | `test_nadir_visibility_90_deg` | Sub-satellite nadir yields $90^\circ$ elevation and $d = h$ | PASSED |
| `tests/test_geometry.py` | `test_antipodal_and_far_terminal_not_visible` | Far terminal (`34.15°N` Ladakh vs `780 km` LEO over Karnataka) flagged non-visible | PASSED |
| `tests/test_geometry.py` | `test_haversine_bengaluru_to_madikeri` | Haversine distance between Bengaluru and Kodagu (`200–225 km`) | PASSED |
| `tests/test_geometry.py` | `test_footprint_polygon_generation` | Spherical Earth footprint polygon generation at $E_{\min} = 10^\circ$ | PASSED |
| `tests/test_api_integration.py` | `test_health_and_seeded_dashboard` | Health check and seeded 12 Karnataka subscribers & initial SOS requests | PASSED |
| `tests/test_api_integration.py` | `test_subscriber_registration_location_history_and_persistence` | Subscriber creation, GPS update, and SQLite location history persistence | PASSED |
| `tests/test_api_integration.py` | `test_sos_delivery_failure_and_store_and_forward_retry` | Bengaluru delivery (`P1`), out-of-footprint `Queued`, retry `Failed`, GEO activation recovery `Delivered` | PASSED |
| `tests/test_api_integration.py` | `test_rescue_assignment_and_workflow_resolution` | Haversine team recommendation, dispatch, `Rescue In Progress`, and `Resolved` | PASSED |
| `tests/test_api_integration.py` | `test_invalid_inputs_and_reports_export` | `422` validation error, masked CSV export (`XXXX`), and `%PDF` binary header verification | PASSED |
| `tests/test_simulation_rescue.py` | `test_disaster_activation_gateway_failure_and_simulation_step` | `100%` terrestrial blackout, all gateways offline -> `No Gateway`, step & reset orbit | PASSED |

## 2. Frontend Automated Test Suite (`vitest`) & Build

Commands:
```powershell
cd d:\OE-Project\frontend
npm test
npm run build
```

Results:
- **Vitest:** `2 passed (2)` test files (`src/test/LinkBudgetPage.test.jsx`, `src/test/AppWorkflow.test.jsx`), 0 errors (`mocked API` client).
- **Vite Production Build:** Succeeded cleanly (`dist/index.html`, `dist/assets/index-*.css`, `dist/assets/index-*.js`).

## 3. Live Vite Proxy & FastAPI End-to-End Smoke Verification

Verified live HTTP `200 OK` responses through Vite dev proxy (`http://127.0.0.1:5173`) to FastAPI (`http://127.0.0.1:8000`) across 22 routes including `/`, `/api/health`, `/api/analytics/overview`, `/api/coverage/snapshot`, `/api/reports/subscribers.csv`, `/api/reports/simulation-summary.pdf` (`%PDF`), and `/api/link-budget/calculate-single` (`FSPL = 156.5324 dB`, `Delay = 3.3356 ms`).
*Note: Interactive Chrome DevTools browser automation could not connect in this environment because Chrome remote debugging (`DevToolsActivePort`) was not active.*
