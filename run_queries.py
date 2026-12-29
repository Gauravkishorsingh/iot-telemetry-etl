# ==============================================================================
# BLOCK 1: IMPORTS & SAFE DATABASE CONNECTION
# ==============================================================================
import sqlite3
import pandas as pd

DB_PATH = "iot_telemetry.db"
SQL_PATH = "sql/analytics_queries.sql"


# ==============================================================================
# BLOCK 2: READ, SPLIT & EXECUTE ALL 5 ANALYTICAL QUERIES
# ==============================================================================
with open(SQL_PATH, "r", encoding="utf-8") as file:
    raw_sql = file.read()

queries = [q.strip() for q in raw_sql.split(";") if q.strip()]

conn = sqlite3.connect(DB_PATH)
try:
    for idx, query in enumerate(queries, start=1):
        print(f"\n{'=' * 70}")
        print(f"QUERY {idx} RESULTS")
        print(f"{'=' * 70}")
        df = pd.read_sql_query(query, conn)
        print(df.to_string(index=False))
finally:
    conn.close()

print("\nSUCCESS: All 5 analytical SQL queries executed cleanly.")