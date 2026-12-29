-- ==============================================================================
-- QUERY 1: FLEET FAILURE RATE BY SEGMENT & FIRMWARE VERSION (COHORT BREAKDOWN)
-- ==============================================================================
SELECT
    d.segment,
    d.firmware_version,
    COUNT(e.event_id) AS total_events,
    SUM(CASE WHEN e.status = 'Failed' THEN 1 ELSE 0 END) AS failed_events,
    ROUND(100.0 * SUM(CASE WHEN e.status = 'Failed' THEN 1 ELSE 0 END) / COUNT(e.event_id), 2) AS failure_rate_pct
FROM fact_lock_events e
JOIN dim_devices d ON e.device_id = d.device_id
GROUP BY d.segment, d.firmware_version
ORDER BY failure_rate_pct DESC;

-- ==============================================================================
-- QUERY 2: TOP ERROR CODES RANKED WITHIN EACH SEGMENT (CTE + DENSE_RANK)
-- ==============================================================================
WITH error_counts AS (
    SELECT
        d.segment,
        e.error_code,
        COUNT(*) AS error_cnt
    FROM fact_lock_events e
    JOIN dim_devices d ON e.device_id = d.device_id
    WHERE e.status = 'Failed'
    GROUP BY d.segment, e.error_code
)
SELECT
    segment,
    error_code,
    error_cnt,
    DENSE_RANK() OVER (PARTITION BY segment ORDER BY error_cnt DESC) AS error_rank
FROM error_counts;

-- ==============================================================================
-- QUERY 3: MONTHLY FAILURE RATE TREND & MOM CHANGE (CTE + LAG WINDOW FUNCTION)
-- ==============================================================================
WITH monthly_stats AS (
    SELECT
        strftime('%Y-%m', event_timestamp) AS event_month,
        COUNT(*) AS total_events,
        ROUND(100.0 * SUM(CASE WHEN status = 'Failed' THEN 1 ELSE 0 END) / COUNT(*), 2) AS failure_rate_pct
    FROM fact_lock_events
    GROUP BY strftime('%Y-%m', event_timestamp)
)
SELECT
    event_month,
    total_events,
    failure_rate_pct,
    ROUND(failure_rate_pct - LAG(failure_rate_pct) OVER (ORDER BY event_month), 2) AS mom_change_pct_pts
FROM monthly_stats;

-- ==============================================================================
-- QUERY 4: BATTERY DISCHARGE ANOMALIES (<15% THRESHOLD ALERTS BY DEVICE)
-- ==============================================================================
SELECT
    d.device_id,
    d.segment,
    d.city,
    COUNT(b.log_id) AS total_logs,
    SUM(b.low_battery_alert) AS low_battery_events,
    ROUND(MIN(b.voltage_v), 2) AS min_voltage_v
FROM fact_battery_logs b
JOIN dim_devices d ON b.device_id = d.device_id
GROUP BY d.device_id, d.segment, d.city
HAVING SUM(b.low_battery_alert) >= 1
ORDER BY low_battery_events DESC, min_voltage_v ASC
LIMIT 15;

-- ==============================================================================
-- QUERY 5: MEAN TIME BETWEEN FAILURES (MTBF IN HOURS) PER DEVICE (CTE + LAG)
-- ==============================================================================
WITH failure_gaps AS (
    SELECT
        device_id,
        event_timestamp,
        LAG(event_timestamp) OVER (PARTITION BY device_id ORDER BY event_timestamp) AS prev_failure_ts
    FROM fact_lock_events
    WHERE status = 'Failed'
)
SELECT
    device_id,
    COUNT(*) AS failure_count,
    ROUND(AVG((julianday(event_timestamp) - julianday(prev_failure_ts)) * 24), 1) AS mtbf_hours
FROM failure_gaps
WHERE prev_failure_ts IS NOT NULL
GROUP BY device_id
HAVING COUNT(*) >= 3
ORDER BY mtbf_hours ASC
LIMIT 15;
