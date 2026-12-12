"""
Day 2: Load all cleaned datasets into SQLite via SQLAlchemy
- Creates the star schema (sql/schema.sql)
- Loads each cleaned CSV into its corresponding table with df.to_sql()
- Verifies row counts in the DB match the source cleaned CSVs

Run from the project root:
    python load_to_sqlite.py
"""

import pandas as pd
import os
import argparse

from sqlalchemy import create_engine, text, event

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PROC_DIR = os.path.join(BASE_DIR, "data", "processed")
DB_DIR = os.path.join(BASE_DIR, "database")
SCHEMA_PATH = os.path.join(BASE_DIR, "sql", "schema.sql")

os.makedirs(DB_DIR, exist_ok=True)

parser = argparse.ArgumentParser(description="Load cleaned mutual fund data into SQLite.")
parser.add_argument(
    "--db-path",
    default=os.path.join(DB_DIR, "bluestock_mf.db"),
    help="Database file path. Defaults to database/bluestock_mf.db"
)

args = parser.parse_args()
DB_PATH = os.path.abspath(args.db_path)

# Protect existing databases: never overwrite or delete automatically.
if os.path.exists(DB_PATH):
    raise SystemExit(
        f"ERROR: Database already exists: {DB_PATH}\n"
        "Choose a new --db-path for testing. Existing database was not modified."
    )
engine = create_engine(f"sqlite:///{DB_PATH}")



# Enable SQLite foreign-key enforcement on every connection.
@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# ---------------------------------------------------------------------------
# STEP 1: Create schema
# ---------------------------------------------------------------------------
print("STEP 1: Creating star schema from sql/schema.sql ...")
with open(SCHEMA_PATH) as f:
    schema_sql = f.read()

with engine.begin() as conn:
    for statement in schema_sql.split(";"):
        statement = statement.strip()
        if statement:
            conn.execute(text(statement))
print("  Schema created.\n")


# ---------------------------------------------------------------------------
# STEP 2: Build & load dim_date (generated from the full nav_history date range)
# ---------------------------------------------------------------------------
print("STEP 2: Building dim_date ...")
nav = pd.read_csv(os.path.join(PROC_DIR, "02_nav_history_clean.csv"), parse_dates=["date"])
full_range = pd.date_range(nav["date"].min(), nav["date"].max(), freq="D")
dim_date = pd.DataFrame({"date": full_range})
dim_date["year"] = dim_date["date"].dt.year
dim_date["month"] = dim_date["date"].dt.month
dim_date["month_name"] = dim_date["date"].dt.strftime("%b")
dim_date["quarter"] = "Q" + dim_date["date"].dt.quarter.astype(str)
dim_date["day_name"] = dim_date["date"].dt.day_name()
dim_date["is_weekend"] = dim_date["date"].dt.day_of_week.isin([5, 6]).astype(int)
dim_date["date"] = dim_date["date"].dt.strftime("%Y-%m-%d")
dim_date.to_sql("dim_date", engine, if_exists="append", index=False)
print(f"  dim_date: {len(dim_date)} rows loaded.\n")


# ---------------------------------------------------------------------------
# STEP 3: Load each cleaned CSV into its table
# ---------------------------------------------------------------------------
print("STEP 3: Loading cleaned CSVs into SQLite ...")

LOAD_MAP = [
    ("01_fund_master_clean.csv", "dim_fund", ["date_cols:launch_date"]),
    ("02_nav_history_clean.csv", "fact_nav", []),
    ("08_investor_transactions_clean.csv", "fact_transactions", []),
    ("07_scheme_performance_clean.csv", "fact_performance", []),
    ("03_aum_by_fund_house_clean.csv", "fact_aum", []),
    ("04_monthly_sip_inflows_clean.csv", "stg_monthly_sip_inflows", []),
    ("05_category_inflows_clean.csv", "stg_category_inflows", []),
    ("06_industry_folio_count_clean.csv", "stg_industry_folio_count", []),
    ("09_portfolio_holdings_clean.csv", "stg_portfolio_holdings", []),
    ("10_benchmark_indices_clean.csv", "stg_benchmark_indices", []),
]

row_count_check = []

for fname, table, _ in LOAD_MAP:
    df = pd.read_csv(os.path.join(PROC_DIR, fname))

    # Normalize date-like columns to ISO strings for consistent SQLite storage/joins
    for col in df.columns:
        if col in ("date", "transaction_date", "launch_date", "portfolio_date", "month"):
            try:
                df[col] = pd.to_datetime(df[col]).dt.strftime("%Y-%m-%d")
            except Exception:
                pass

    if table == "fact_performance":
        # scheme_name/fund_house/category/plan are denormalized descriptive
        # columns that belong to dim_fund, not the fact table
        df = df.drop(columns=["scheme_name", "fund_house", "category", "plan"])

    df.to_sql(table, engine, if_exists="append", index=False)
    row_count_check.append((fname, table, len(df)))
    print(f"  {fname} -> {table}: {len(df)} rows loaded")

print()


# ---------------------------------------------------------------------------
# STEP 4: Verify row counts match source CSVs
# ---------------------------------------------------------------------------
print("STEP 4: Verifying row counts (DB table vs source cleaned CSV) ...")
all_match = True
with engine.connect() as conn:
    for fname, table, expected_rows in row_count_check:
        actual_rows = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
        match = actual_rows == expected_rows
        all_match = all_match and match
        status = "OK" if match else "MISMATCH"
        print(f"  {table:25s} expected={expected_rows:6d}  actual={actual_rows:6d}  [{status}]")

    dim_date_count = conn.execute(text("SELECT COUNT(*) FROM dim_date")).scalar()
    print(f"  {'dim_date':25s} expected={len(dim_date):6d}  actual={dim_date_count:6d}  "
          f"[{'OK' if dim_date_count == len(dim_date) else 'MISMATCH'}]")

print(f"\nAll row counts match: {all_match}")
print(f"\nDatabase written to: {DB_PATH}")
