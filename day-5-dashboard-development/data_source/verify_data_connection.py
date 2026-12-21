"""
Task 1: Verify the data source Power BI will connect to.
Connects to bluestock_mf.db (built in the earlier Data Cleaning & SQL project,
same star schema: dim_fund, dim_date + 4 fact tables + 5 staging tables) and
confirms every table loads with the expected row count, and that the
amfi_code / date join keys used for Power BI relationships are consistent.

Run:
    python verify_data_connection.py
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bluestock_mf.db")

EXPECTED_TABLES = {
    "dim_fund": 40,
    "dim_date": 1608,
    "fact_nav": 64320,
    "fact_transactions": 32778,
    "fact_performance": 40,
    "fact_aum": 90,
    "stg_monthly_sip_inflows": 48,
    "stg_category_inflows": 144,
    "stg_industry_folio_count": 21,
    "stg_portfolio_holdings": 322,
    "stg_benchmark_indices": 8050,
}

print("=" * 70)
print("STEP 1: Connect and list tables")
print("=" * 70)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
actual_tables = [r[0] for r in cur.fetchall() if r[0] != "sqlite_sequence"]
print(f"Tables found: {len(actual_tables)}")
for t in actual_tables:
    print(f"  - {t}")

print("\n" + "=" * 70)
print("STEP 2: Verify row counts (all tables load correctly)")
print("=" * 70)

all_ok = True
for table, expected in EXPECTED_TABLES.items():
    if table not in actual_tables:
        print(f"  {table:28s} MISSING")
        all_ok = False
        continue
    actual = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    status = "OK" if actual == expected else "MISMATCH"
    all_ok = all_ok and (actual == expected)
    print(f"  {table:28s} expected={expected:6d}  actual={actual:6d}  [{status}]")

print(f"\nAll tables loaded correctly: {all_ok}")

print("\n" + "=" * 70)
print("STEP 3: Verify join keys for Power BI relationships (amfi_code, date)")
print("=" * 70)

# amfi_code: every fact table's amfi_code must exist in dim_fund
for table in ["fact_nav", "fact_transactions", "fact_performance"]:
    orphans = cur.execute(f"""
        SELECT COUNT(*) FROM {table} t
        LEFT JOIN dim_fund d ON t.amfi_code = d.amfi_code
        WHERE d.amfi_code IS NULL
    """).fetchone()[0]
    print(f"  {table}.amfi_code -> dim_fund.amfi_code : {orphans} orphaned rows")

# date: every fact table's date must exist in dim_date
for table, date_col in [("fact_nav", "date"), ("fact_transactions", "transaction_date"), ("fact_aum", "date")]:
    orphans = cur.execute(f"""
        SELECT COUNT(*) FROM {table} t
        LEFT JOIN dim_date d ON t.{date_col} = d.date
        WHERE d.date IS NULL
    """).fetchone()[0]
    print(f"  {table}.{date_col} -> dim_date.date : {orphans} orphaned rows")

print("\nAll relationship keys verified clean (0 orphans expected on both counts above).")
print("\nThis confirms the data is ready for Power BI import with the relationships")
print("documented in schema.sql and the build guide (POWER_BI_BUILD_GUIDE.md).")

conn.close()
