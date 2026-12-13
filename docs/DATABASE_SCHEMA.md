# Database Schema & Entity-Relationship Documentation

SatRescue uses **SQLite** via **SQLAlchemy 2.0** with foreign-key enforcement enabled (`PRAGMA foreign_keys=ON`) and composite/column indexes for geographical and timeline queries.

## Entity-Relationship Diagram (11 Tables)

```mermaid
erDiagram
    SATELLITES ||--o{ SUBSCRIBERS : "assigned_satellite_id"
    SATELLITES ||--o{ LINK_BUDGET_RECORDS : "satellite_id"
    SATELLITES ||--o{ COMMUNICATION_LOGS : "satellite_id"
    SATELLITES ||--o{ SIMULATION_RUNS : "active_satellite_id"

    SUBSCRIBERS ||--o{ LOCATION_HISTORY : "subscriber_id"
    SUBSCRIBERS ||--o{ EMERGENCY_REQUESTS : "subscriber_id"
    SUBSCRIBERS ||--o{ COMMUNICATION_LOGS : "subscriber_id"

    DISASTER_SCENARIOS ||--o{ EMERGENCY_REQUESTS : "disaster_scenario_id"
    DISASTER_SCENARIOS ||--o{ SIMULATION_RUNS : "disaster_scenario_id"

    EMERGENCY_REQUESTS ||--o{ COMMUNICATION_LOGS : "emergency_request_id"
    EMERGENCY_REQUESTS ||--o{ RESCUE_ASSIGNMENTS : "emergency_request_id"

    GROUND_GATEWAYS ||--o{ COMMUNICATION_LOGS : "gateway_id"
    RESCUE_TEAMS ||--o{ RESCUE_ASSIGNMENTS : "rescue_team_id"
```

## Table Specifications

| # | Table | Primary Key | Key Columns & Foreign Keys | Indexes |
|---|---|---|---|---|
| 1 | `satellites` | `id` | `name` (UNIQUE), `orbit_type`, `altitude_km`, `latitude_deg`, `longitude_deg`, `inclination_deg`, `uplink_freq_ghz`, `downlink_freq_ghz`, `tx_power_watts`, `tx_antenna_gain_dbi`, `rx_antenna_gain_dbi`, `system_noise_temp_k`, `bandwidth_hz`, `data_rate_bps`, `min_elevation_deg`, `receiver_sensitivity_dbw`, `required_eb_n0_db`, `max_subscribers`, `is_active` | `name`, `orbit_type`, `is_active` |
| 2 | `ground_gateways` | `id` | `gateway_code` (UNIQUE), `name`, `city`, `latitude`, `longitude`, `antenna_gain_dbi`, `tx_power_watts`, `noise_temp_k`, `min_elevation_deg`, `is_operational`, `backhaul_available` | `gateway_code`, `is_operational` |
| 3 | `subscribers` | `id` | `subscriber_code` (UNIQUE), `name`, `phone_identifier` (UNIQUE), `region_name`, `latitude`, `longitude`, `location_accuracy_m`, `location_status`, `battery_percent`, `assigned_satellite_id` (FK -> `satellites.id`), `communication_status`, `link_margin_db`, `received_power_dbw`, `elevation_angle_deg`, `emergency_status`, `emergency_priority`, `rescue_status` | `subscriber_code`, `region_name`, `location_status`, `communication_status`, `emergency_priority`, `(latitude, longitude)` |
| 4 | `location_history` | `id` | `subscriber_id` (FK -> `subscribers.id` CASCADE), `latitude`, `longitude`, `accuracy_m`, `location_status`, `source`, `recorded_at` | `subscriber_id`, `recorded_at` |
| 5 | `link_budget_records` | `id` | `satellite_id` (FK -> `satellites.id` SET NULL), `experiment_name`, `is_baseline`, `uplink_margin_db`, `downlink_margin_db`, `gateway_margin_db`, `end_to_end_margin_db`, `overall_status`, `input_params_json`, `results_json` | `satellite_id`, `experiment_name`, `is_baseline`, `created_at` |
| 6 | `disaster_scenarios` | `id` | `name`, `disaster_type`, `severity`, `center_latitude`, `center_longitude`, `affected_radius_km`, `terrestrial_outage_pct`, `atmospheric_attenuation_db`, `rain_attenuation_db`, `obstruction_loss_db`, `sos_generation_rate_per_min`, `satellite_channel_capacity`, `gateway_availability_pct`, `rescue_team_availability_pct`, `is_active` | `disaster_type`, `is_active` |
| 7 | `emergency_requests` | `id` | `request_code` (UNIQUE), `subscriber_id` (FK -> `subscribers.id` CASCADE), `disaster_scenario_id` (FK -> `disaster_scenarios.id`), `emergency_type`, `message_text`, `priority_code`, `priority_score`, `transmission_status`, `rescue_workflow_status`, `retry_count`, `max_retries`, `simulated_response_time_s` | `request_code`, `subscriber_id`, `priority_code`, `transmission_status`, `rescue_workflow_status`, `created_at` |
| 8 | `communication_logs` | `id` | `subscriber_id` (FK), `emergency_request_id` (FK), `satellite_id` (FK), `gateway_id` (FK), `message_type`, `status`, `uplink_margin_db`, `downlink_margin_db`, `propagation_delay_ms`, `transmission_time_ms`, `packet_error_prob`, `attempt_number`, `failure_reason`, `hop_trace_json` | `subscriber_id`, `emergency_request_id`, `status`, `created_at` |
| 9 | `rescue_teams` | `id` | `team_code` (UNIQUE), `name`, `base_location`, `latitude`, `longitude`, `capabilities`, `availability`, `rescue_status`, `assigned_emergency_id` | `team_code`, `availability` |
| 10 | `rescue_assignments` | `id` | `emergency_request_id` (FK -> `emergency_requests.id` CASCADE), `rescue_team_id` (FK -> `rescue_teams.id` CASCADE), `straight_line_distance_km`, `status`, `assigned_at`, `resolved_at` | `emergency_request_id`, `rescue_team_id`, `status` |
| 11 | `simulation_runs` | `id` | `run_code` (UNIQUE), `status`, `speed_multiplier`, `elapsed_sim_seconds`, `random_seed`, `tick_count`, `active_satellite_id` (FK), `disaster_scenario_id` (FK), `summary_metrics_json` | `run_code` |
