# ==============================================================================
# BLOCK 1: SETUP, IMPORTS & SAFE FOLDER CREATION
# ==============================================================================
import os
import numpy as np
import pandas as pd

# Ensures identical synthetic data every time you run the script
np.random.seed(42)

# Safely creates folders even if they don't exist yet (no PowerShell errors)
os.makedirs("data", exist_ok=True)
os.makedirs("sql", exist_ok=True)


# ==============================================================================
# BLOCK 2: GENERATE DEVICE METADATA (500 DEVICES)
# ==============================================================================
n_devices = 500
device_ids = [f"LOCK_{i:04d}" for i in range(1, n_devices + 1)]

dim_devices = pd.DataFrame({
    "device_id": device_ids,
    "segment": np.random.choice(["Residential", "Commercial"], n_devices, p=[0.65, 0.35]),
    "firmware_version": np.random.choice(["v1.2", "v1.3", "v2.0"], n_devices, p=[0.25, 0.45, 0.30]),
    "install_date": pd.to_datetime("2024-01-01") + pd.to_timedelta(np.random.randint(0, 365, n_devices), unit="D"),
    "city": np.random.choice(["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune"], n_devices)
})


# ==============================================================================
# BLOCK 3: GENERATE LOCK EVENT LOGS (52,000 EVENTS)
# ==============================================================================
n_events = 52000
event_dates = pd.to_datetime("2025-01-01") + pd.to_timedelta(
    np.random.randint(0, 180 * 86400, n_events), unit="s"
)
statuses = np.random.choice(["Success", "Failed"], n_events, p=[0.91, 0.09])
error_codes = np.where(
    statuses == "Failed",
    np.random.choice(
        ["BLE_TIMEOUT", "FIRMWARE_ERR", "HIGH_INTERFERENCE", "AUTH_FAIL"],
        n_events,
        p=[0.42, 0.25, 0.20, 0.13]
    ),
    None
)

raw_events = pd.DataFrame({
    "event_id": [f"EVT_{i:06d}" for i in range(1, n_events + 1)],
    "device_id": np.random.choice(device_ids, n_events),
    "event_timestamp": event_dates.astype(str),
    "access_stage": np.where(
        statuses == "Success",
        "Mechanical_Unlock",
        np.random.choice(["Access_Attempt", "Authentication"], n_events)
    ),
    "status": statuses,
    "error_code": error_codes,
    "response_ms": np.random.normal(320, 80, n_events).round(1)
})


# ==============================================================================
# BLOCK 4: GENERATE BATTERY TELEMETRY LOGS (92,000 LOGS)
# ==============================================================================
n_batt = 92000
batt_dates = pd.to_datetime("2025-01-01") + pd.to_timedelta(
    np.random.randint(0, 180 * 86400, n_batt), unit="s"
)
battery_pct = np.random.beta(5, 2, n_batt) * 100
voltage = (3.2 + (battery_pct / 100) * 1.0 + np.random.normal(0, 0.05, n_batt)).round(2)

raw_battery = pd.DataFrame({
    "log_id": [f"BAT_{i:06d}" for i in range(1, n_batt + 1)],
    "device_id": np.random.choice(device_ids, n_batt),
    "recorded_at": batt_dates.astype(str),
    "battery_pct": battery_pct.round(1),
    "voltage_v": voltage
})


# ==============================================================================
# BLOCK 5: INJECT REAL-WORLD MESSINESS & EXPORT RAW CSVs
# ==============================================================================
# Lock events messiness: negative sensor glitches, missing device_ids, duplicates
raw_events.loc[np.random.choice(n_events, 400, replace=False), "response_ms"] = -999.0
raw_events.loc[np.random.choice(n_events, 300, replace=False), "device_id"] = np.nan
raw_events = pd.concat([raw_events, raw_events.sample(500, random_state=42)], ignore_index=True)

# Battery logs messiness: impossible >100% readings, missing voltages, duplicates
raw_battery.loc[np.random.choice(n_batt, 500, replace=False), "battery_pct"] = 145.0
raw_battery.loc[np.random.choice(n_batt, 400, replace=False), "voltage_v"] = np.nan
raw_battery = pd.concat([raw_battery, raw_battery.sample(600, random_state=42)], ignore_index=True)

# Export all 3 raw CSV files
dim_devices.to_csv("data/raw_devices.csv", index=False)
raw_events.to_csv("data/raw_lock_events.csv", index=False)
raw_battery.to_csv("data/raw_battery_logs.csv", index=False)

print("SUCCESS: Raw files generated in /data")
print(f" - raw_devices.csv     : {len(dim_devices):,} rows")
print(f" - raw_lock_events.csv : {len(raw_events):,} rows")
print(f" - raw_battery_logs.csv: {len(raw_battery):,} rows")