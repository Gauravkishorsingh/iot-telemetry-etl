# IoT Smart-Lock Telemetry ETL Pipeline

## Business Problem
Raw smart-lock telemetry logs contain duplicate events, missing device identifiers, impossible battery readings (>100%), and negative latency glitches. Without automated cleaning and structured relational modeling, operations teams cannot reliably diagnose field failures or schedule preventive battery swaps.

## Architecture
`Raw CSVs (500 devices, 52k+ lock events, 92k+ battery logs)` -> `Pandas ETL (deduplication, device-level median imputation, outlier handling, schema enforcement)` -> `SQLite Relational DB (Star Schema)` -> `5 Analytical SQL Queries`

## Project Structure
- `generate_data.py`: Generates synthetic IoT device metadata, lock event logs, and battery telemetry with injected real-world anomalies.
- `etl_pipeline.py`: Cleans raw datasets, enforces schema/range rules, loads indexed tables into `iot_telemetry.db`, and exports clean CSVs for Power BI.
- `sql/analytics_queries.sql`: 5 business-focused SQL queries using CTEs, `DENSE_RANK()`, `LAG()`, and `julianday()` for failure cohorts, error-code ranking, MoM trends, `<15%` battery alerts, and MTBF.
- `run_queries.py`: Executes all 5 SQL queries against `iot_telemetry.db` and prints formatted analytical tables.

## Key Analytical Outputs
1. **Cohort Failure Rate:** Compares failure rate `%` across Residential vs. Commercial segments and firmware versions (`v1.2`, `v1.3`, `v2.0`).
2. **Error-Code Ranking:** Ranks top failure drivers (`BLE_TIMEOUT`, `FIRMWARE_ERR`, `HIGH_INTERFERENCE`, `AUTH_FAIL`) within each segment.
3. **Monthly Trend (MoM):** Tracks month-over-month shifts in fleet failure rate.
4. **Proactive Battery Alerts:** Flags devices crossing the `<15%` battery threshold with minimum recorded voltage for preventive swaps.
5. **Mean Time Between Failures (MTBF):** Calculates average hours between consecutive failures per device to surface the highest-risk locks.

## Note on Synthetic Data
The synthetic generator assigns a uniform baseline failure probability across segments and firmware versions, so small cohort differences typically reflect random variance rather than real firmware regressions. Query logic and data-quality checks mirror production telemetry workflows.

## How to Run
```bash
python generate_data.py
python etl_pipeline.py
python run_queries.py
```
