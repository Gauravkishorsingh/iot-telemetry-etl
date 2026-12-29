# ==============================================================================
# BLOCK 1: IMPORTS & EXTRACT RAW CSVs
# ==============================================================================
import sqlite3
import numpy as np
import pandas as pd

print("--- STARTING ETL PIPELINE ---")

devices = pd.read_csv("data/raw_devices.csv")
events = pd.read_csv("data/raw_lock_events.csv")
battery = pd.read_csv("data/raw_battery_logs.csv")

print(f"Raw counts   -> Devices: {len(devices):,} | Events: {len(events):,} | Battery: {len(battery):,}")


# ==============================================================================
# BLOCK 2: TRANSFORM DEVICE METADATA (dim_devices)
# ==============================================================================
devices = devices.drop_duplicates(subset=["device_id"]).dropna(subset=["device_id"]).copy()
devices["install_date"] = pd.to_datetime(devices["install_date"], errors="coerce").dt.strftime("%Y-%m-%d")


# ==============================================================================
# BLOCK 3: TRANSFORM LOCK EVENT LOGS (fact_lock_events)
# ==============================================================================
events = events.drop_duplicates(subset=["event_id"]).dropna(subset=["device_id", "event_timestamp"]).copy()
events["event_timestamp"] = pd.to_datetime(events["event_timestamp"], errors="coerce")
events = events.dropna(subset=["event_timestamp"]).copy()

# Replace sensor glitches (<= 0 or > 10000 ms) with median of valid response times
valid_median_ms = events.loc[(events["response_ms"] > 0) & (events["response_ms"] <= 10000), "response_ms"].median()
events["response_ms"] = np.where(
    (events["response_ms"] <= 0) | (events["response_ms"] > 10000),
    valid_median_ms,
    events["response_ms"]
).round(1)

# Standardize missing error codes and format timestamps cleanly for SQLite & Power BI
events["error_code"] = events["error_code"].fillna("NONE")
events["event_date"] = events["event_timestamp"].dt.strftime("%Y-%m-%d")
events["event_timestamp"] = events["event_timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")


# ==============================================================================
# BLOCK 4: TRANSFORM BATTERY TELEMETRY LOGS (fact_battery_logs)
# ==============================================================================
battery = battery.drop_duplicates(subset=["log_id"]).dropna(subset=["device_id", "recorded_at"]).copy()
battery["recorded_at"] = pd.to_datetime(battery["recorded_at"], errors="coerce")
battery = battery.dropna(subset=["recorded_at"]).copy()

# Keep only physically valid battery percentages (0% to 100%)
battery = battery[(battery["battery_pct"] >= 0) & (battery["battery_pct"] <= 100)].copy()

# Impute missing voltage using each device's median (fallback to global median if needed)
device_median_v = battery.groupby("device_id")["voltage_v"].transform("median")
battery["voltage_v"] = battery["voltage_v"].fillna(device_median_v).fillna(battery["voltage_v"].median()).round(2)

# Flag <15% battery readings for proactive maintenance alerts
battery["low_battery_alert"] = np.where(battery["battery_pct"] < 15.0, 1, 0)
battery["recorded_date"] = battery["recorded_at"].dt.strftime("%Y-%m-%d")
battery["recorded_at"] = battery["recorded_at"].dt.strftime("%Y-%m-%d %H:%M:%S")

print(f"Clean counts -> Devices: {len(devices):,} | Events: {len(events):,} | Battery: {len(battery):,}")


# ==============================================================================
# BLOCK 5: LOAD INTO SQLITE DATABASE & CREATE INDEXES
# ==============================================================================
conn = sqlite3.connect("iot_telemetry.db")
try:
    devices.to_sql("dim_devices", conn, if_exists="replace", index=False)
    events.to_sql("fact_lock_events", conn, if_exists="replace", index=False)
    battery.to_sql("fact_battery_logs", conn, if_exists="replace", index=False)

    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_device ON fact_lock_events(device_id);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_battery_device ON fact_battery_logs(device_id);")
    conn.commit()
finally:
    conn.close()


# ==============================================================================
# BLOCK 6: EXPORT CLEAN CSVs FOR POWER BI (DELIVERABLE 2)
# ==============================================================================
devices.to_csv("data/clean_dim_devices.csv", index=False)
events.to_csv("data/clean_fact_lock_events.csv", index=False)
battery.to_csv("data/clean_fact_battery_logs.csv", index=False)

print("SUCCESS: Loaded iot_telemetry.db and exported 3 clean CSVs to /data")