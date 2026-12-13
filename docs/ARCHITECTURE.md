# System Architecture & Engineering Diagrams – SatRescue

## 1. System Architecture Diagram

```mermaid
flowchart TB
    subgraph Frontend["Frontend (React + Vite + Tailwind CSS)"]
        UI["12 Interactive Pages & Collapsible Sidebar"]
        Charts["Recharts (Sweeps, Waterfall, Analytics)"]
        Map["Leaflet + OSM (with Offline Vector Fallback)"]
        ThreeD["Three.js 3D Satellite Orbit Visualizer"]
        Ctx["SimulationContext (Live Polling & Controls)"]
    end

    subgraph Backend["Backend (FastAPI + Python 3.12)"]
        Routers["REST API Routers (/api/* + Swagger /docs)"]
        LB["Link Budget Engine (NumPy + Mathematical Equations)"]
        Geo["Spherical Geometry & Simplified Orbit Engine"]
        Sim["Centralized Simulation & Store-and-Forward Engine (SciPy)"]
        Prio["Rule-Based P1-P4 Prioritization & Haversine Rescue Recommender"]
        Rep["Analytics & ReportLab PDF / CSV Exporter"]
    end

    subgraph Storage["Persistence Layer"]
        SQLite[("SQLite Database (11 Relational Tables)")]
    end

    UI --> Ctx
    Ctx --> Routers
    UI --> Charts
    UI --> Map
    UI --> ThreeD
    Routers --> LB
    Routers --> Geo
    Routers --> Sim
    Routers --> Prio
    Routers --> Rep
    Sim --> LB
    Sim --> Geo
    Sim --> Prio
    LB --> SQLite
    Sim --> SQLite
    Prio --> SQLite
    Rep --> SQLite
```

## 2. Data Flow Diagram (Level 1)

```mermaid
flowchart LR
    Operator["Engineer / Disaster Coordinator"] -->|Configures Satellite & Link Params| P1["1.0 Link Budget & Orbit Engine"]
    Operator -->|Registers / Updates Subscribers| P2["2.0 Subscriber Location DB"]
    Operator -->|Configures Disaster & Triggers Step| P3["3.0 Disaster & Coverage Engine"]
    Operator -->|Sends Virtual SOS / Text / GPS| P4["4.0 SOS Transmission & Retry Engine"]
    Operator -->|Dispatches Rescue Units| P5["5.0 Prioritization & Rescue Manager"]

    P1 -->|Link Margins, Delays, Formulas| DB[("SQLite DB")]
    P2 -->|Coordinates, Location History| DB
    P3 -->|Outages, Attenuation, Visibility| DB
    P4 -->|Communication Logs, Queued/Delivered| DB
    P5 -->|P1-P4 Scores, Assignments| DB
    DB -->|Aggregated KPIs & Exports| P6["6.0 Analytics & PDF/CSV Reports"]
    P6 -->|Dashboards, CSV, PDF| Operator
```

## 3. Use Case Diagram

```mermaid
flowchart LR
    Eng(["Satellite RF Engineer"])
    Coord(["Disaster Response Coordinator"])
    SimSub(["Virtual Subscriber Handset"])

    Eng --> UC1["Configure LEO / MEO / GEO Presets"]
    Eng --> UC2["Compute Multi-Hop Link Budget & Waterfall"]
    Eng --> UC3["Run Parametric Sweeps & What-If Comparisons"]
    Coord --> UC4["Manage Subscriber Location Database"]
    Coord --> UC5["Simulate Flood / Cyclone / Blackout"]
    Coord --> UC6["Inspect Coverage Map & Toggle Gateways"]
    Coord --> UC7["Prioritize SOS & Dispatch Rescue Teams"]
    Coord --> UC8["Export CSV & Academic PDF Reports"]
    SimSub --> UC9["Transmit SOS / Share GPS / Store-and-Forward"]
```

## 4. Emergency SOS Communication Sequence Diagram

```mermaid
sequenceDiagram
    actor Sub as Subscriber SatPhone
    participant Engine as Simulation & Link Engine
    participant Sat as Active Satellite (LEO/MEO/GEO)
    participant GW as Ground Gateway
    participant ECC as Emergency Control Centre
    participant Rescue as Rescue Team

    Sub->>Engine: Send SOS + GPS Coordinates + Emergency Type
    Engine->>Sat: Compute Look Angles (Elevation >= E_min?)
    Engine->>Sat: Evaluate Uplink & Downlink Budgets (Link Margin >= 0 dB?)
    alt Satellite Out of Coverage OR No Operational Gateway
        Engine-->>Sub: Status = Queued (Store-and-Forward Buffer)
        Note over Engine: Retries automatically when satellite pass or gateway recovers
    else Operational Link
        Engine->>GW: Check Gateway Feeder Link & Educational AWGN PEP
        GW->>ECC: Deliver SOS Payload + Hop Latency Trace
        ECC->>ECC: Compute Rule-Based Priority (P1-P4)
        ECC->>Rescue: Recommend Closest Capable Unit (Haversine km)
        Rescue-->>ECC: Workflow: Team Assigned -> In Progress -> Resolved
    end
```

## 5. Disaster Simulation Activity Diagram

```mermaid
flowchart TD
    Start([Start / Step Simulation]) --> Orbit["Advance Sub-Satellite Lat/Lon (Simplified Keplerian Model)"]
    Orbit --> Zone["Check Subscriber Distance to Disaster Epicenter"]
    Zone --> Outage["Apply Terrestrial Outage % & Frequency-Scaled Rain/Obstruction Loss"]
    Outage --> Links["Recompute Every Subscriber Look Angle, Pr, Link Margin & Status"]
    Links --> Capacity{"Active Connections <= Max Capacity?"}
    Capacity -->|Yes| Queue["Process Store-and-Forward Queued/Retrying SOS"]
    Capacity -->|No| Congest["Mark Excess as Failed / Congested"]
    Congest --> Queue
    Queue --> AutoSOS{"Disaster SOS Rate Triggered?"}
    AutoSOS -->|Yes| Raise["Generate Simulated Disaster SOS + Priority"]
    AutoSOS -->|No| Persist["Persist Telemetry & Simulation Tick to SQLite"]
    Raise --> Persist
    Persist --> End([Return Live Snapshot to Dashboard])
```

## 6. Link Budget Calculation Flowchart

```mermaid
flowchart TD
    In["Inputs: f_GHz, Ptx(W/dBW), Gtx, Grx, h_km, E_deg, Losses, T_K, B_Hz, Rb_bps"] --> Slant["d = sqrt((R+h)^2 - R^2 cos^2(E)) - R sin(E)"]
    Slant --> Pconv["P_dBW = 10 log10(P_W)"]
    Pconv --> EIRP["EIRP = P_tx + G_tx - L_tx"]
    EIRP --> FSPL["FSPL = 92.45 + 20 log10(f_GHz) + 20 log10(d_km)"]
    FSPL --> Lprop["L_prop = FSPL + L_atm + L_rain + L_pol + L_shadow"]
    Lprop --> Pr["P_r = EIRP + G_rx - L_prop - L_rx"]
    Pr --> Noise["N = 10 log10(k * T * B) & C/N0 = P_r - 10 log10(k * T)"]
    Noise --> EbN0["Eb/N0 = C/N0 - 10 log10(R_b) & G/T = G_rx - 10 log10(T)"]
    EbN0 --> Margin["Link Margin = Eb/N0 - Required Eb/N0 & Delay = (d_km * 1000) / c"]
    Margin --> Gate{"Visible & E >= E_min & Pr >= Sens?"}
    Gate -->|No| Fail["Status: Failed"]
    Gate -->|Yes| Class{"Margin >= 10 / >= 3 / >= 0?"}
    Class -->|>= 10 dB| Exc["Excellent"]
    Class -->|3 to <10 dB| Good["Good"]
    Class -->|0 to <3 dB| Marg["Marginal"]
    Class -->|< 0 dB| Fail
```
