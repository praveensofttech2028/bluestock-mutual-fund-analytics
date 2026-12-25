"""
Bluestock MF Capstone — ETL Pipeline
=====================================
Single entry point that runs the full pipeline end-to-end with no manual
steps: Extract (load raw CSVs) -> Transform (clean + validate) -> Load
(build the SQLite star schema and populate it).

Run from anywhere (paths are resolved relative to this file, not the
current working directory):

    python scripts/etl_pipeline.py

Exit code 0 = success. Non-zero = failure, with a clear error message
identifying which stage failed.
"""

from __future__ import annotations

import logging
import sys
import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np

# ---------------------------------------------------------------------------
# Paths (never hard-coded — always relative to this file's location)
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DB_DIR = PROJECT_ROOT / "data" / "db"
SQL_DIR = PROJECT_ROOT / "sql"
LOG_DIR = PROJECT_ROOT / "reports"

DB_PATH = DB_DIR / "bluestock_mf.db"
SCHEMA_PATH = SQL_DIR / "schema.sql"

RAW_FILES = [
    "01_fund_master.csv", "02_nav_history.csv", "03_aum_by_fund_house.csv",
    "04_monthly_sip_inflows.csv", "05_category_inflows.csv", "06_industry_folio_count.csv",
    "07_scheme_performance.csv", "08_investor_transactions.csv", "09_portfolio_holdings.csv",
    "10_benchmark_indices.csv",
]

EXPENSE_RATIO_MIN, EXPENSE_RATIO_MAX = 0.1, 2.5
ALLOWED_TX_TYPES = {"SIP", "Lumpsum", "Redemption"}
ALLOWED_KYC = {"Verified", "Pending", "Rejected"}


# ---------------------------------------------------------------------------
# Logging setup — writes to both console and a timestamped log file
# ---------------------------------------------------------------------------
def setup_logging() -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOG_DIR / f"etl_run_{datetime.now():%Y%m%d_%H%M%S}.log"
    logger = logging.getLogger("etl_pipeline")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", datefmt="%H:%M:%S")
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    logger.addHandler(console)

    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)

    return logger


log = setup_logging()


class ETLError(Exception):
    """Raised when a pipeline stage fails in a way that should stop the run."""


# ===========================================================================
# STAGE 1: EXTRACT
# ===========================================================================
def extract() -> dict[str, pd.DataFrame]:
    log.info("STAGE 1/3: EXTRACT — loading raw CSVs from %s", RAW_DIR)
    if not RAW_DIR.exists():
        raise ETLError(f"Raw data directory not found: {RAW_DIR}")

    dfs = {}
    missing = []
    for fname in RAW_FILES:
        path = RAW_DIR / fname
        if not path.exists():
            missing.append(fname)
            continue
        try:
            dfs[fname] = pd.read_csv(path)
            log.info("  loaded %-35s %6d rows x %d cols", fname, *dfs[fname].shape)
        except Exception as e:
            raise ETLError(f"Failed to read {fname}: {e}") from e

    if missing:
        raise ETLError(f"Missing required raw files: {missing}")

    log.info("EXTRACT complete: %d/%d files loaded successfully", len(dfs), len(RAW_FILES))
    return dfs


# ===========================================================================
# STAGE 2: TRANSFORM (clean + validate)
# ===========================================================================
def clean_nav_history(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df.drop_duplicates()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["amfi_code", "date"]).reset_index(drop=True)

    invalid = (df["nav"] <= 0).sum()
    df = df[df["nav"] > 0]

    # Forward-fill onto a full calendar-day range per fund (weekends/holidays)
    filled = []
    for code, grp in df.groupby("amfi_code"):
        grp = grp.set_index("date").sort_index()
        full_range = pd.date_range(grp.index.min(), grp.index.max(), freq="D")
        grp = grp.reindex(full_range)
        grp["amfi_code"] = code
        grp["nav"] = grp["nav"].ffill()
        filled.append(grp)
    result = pd.concat(filled).reset_index().rename(columns={"index": "date"})[["amfi_code", "date", "nav"]]

    log.info("  nav_history: %d dupes removed, %d invalid NAV removed, %d->%d rows after ffill",
              before - len(df) - invalid, invalid, len(df), len(result))
    return result


def clean_investor_transactions(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df.drop_duplicates()

    type_map = {"sip": "SIP", "lumpsum": "Lumpsum", "lump sum": "Lumpsum", "redemption": "Redemption"}
    df["transaction_type"] = df["transaction_type"].astype(str).str.strip()
    df["transaction_type"] = df["transaction_type"].apply(
        lambda x: x if x in ALLOWED_TX_TYPES else type_map.get(x.lower(), x)
    )
    invalid_types = (~df["transaction_type"].isin(ALLOWED_TX_TYPES)).sum()

    invalid_amount = (df["amount_inr"] <= 0).sum()
    df = df[df["amount_inr"] > 0]

    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    bad_dates = df["transaction_date"].isnull().sum()
    df = df.dropna(subset=["transaction_date"])

    df["kyc_status"] = df["kyc_status"].astype(str).str.strip().str.title()
    invalid_kyc = (~df["kyc_status"].isin(ALLOWED_KYC)).sum()

    log.info("  investor_transactions: %d dupes, %d invalid amounts, %d bad dates removed "
              "(%d non-standard types, %d non-standard KYC flagged, not dropped)",
              before - len(df), invalid_amount, bad_dates, invalid_types, invalid_kyc)
    return df


def clean_scheme_performance(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df.drop_duplicates()

    numeric_cols = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct",
                     "alpha", "beta", "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct",
                     "max_drawdown_pct", "aum_crore", "expense_ratio_pct"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    non_numeric_total = df[numeric_cols].isnull().sum().sum()
    out_of_range = df[(df["expense_ratio_pct"] < EXPENSE_RATIO_MIN) |
                       (df["expense_ratio_pct"] > EXPENSE_RATIO_MAX)]
    df["expense_ratio_flag"] = np.where(
        (df["expense_ratio_pct"] < EXPENSE_RATIO_MIN) | (df["expense_ratio_pct"] > EXPENSE_RATIO_MAX),
        "OUT_OF_RANGE", "OK"
    )

    log.info("  scheme_performance: %d dupes removed, %d non-numeric values coerced, "
              "%d funds flagged expense_ratio out of [%.1f%%, %.1f%%]",
              before - len(df), non_numeric_total, len(out_of_range), EXPENSE_RATIO_MIN, EXPENSE_RATIO_MAX)
    return df


def transform(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    log.info("STAGE 2/3: TRANSFORM — cleaning all 10 datasets")
    clean = {}

    clean["02_nav_history_clean.csv"] = clean_nav_history(raw["02_nav_history.csv"])
    clean["08_investor_transactions_clean.csv"] = clean_investor_transactions(raw["08_investor_transactions.csv"])
    clean["07_scheme_performance_clean.csv"] = clean_scheme_performance(raw["07_scheme_performance.csv"])

    passthrough = {
        "01_fund_master.csv": "01_fund_master_clean.csv",
        "03_aum_by_fund_house.csv": "03_aum_by_fund_house_clean.csv",
        "04_monthly_sip_inflows.csv": "04_monthly_sip_inflows_clean.csv",
        "05_category_inflows.csv": "05_category_inflows_clean.csv",
        "06_industry_folio_count.csv": "06_industry_folio_count_clean.csv",
        "09_portfolio_holdings.csv": "09_portfolio_holdings_clean.csv",
        "10_benchmark_indices.csv": "10_benchmark_indices_clean.csv",
    }
    for src, dst in passthrough.items():
        df = raw[src].drop_duplicates()
        for col in df.select_dtypes(include=["object", "string"]).columns:
            df[col] = df[col].astype(str).str.strip()
        clean[dst] = df
        log.info("  %-30s -> %s (%d rows)", src, dst, len(df))

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for fname, df in clean.items():
        df.to_csv(PROCESSED_DIR / fname, index=False)

    log.info("TRANSFORM complete: 10/10 files cleaned and saved to %s", PROCESSED_DIR)
    return clean


# ===========================================================================
# STAGE 3: LOAD (build SQLite star schema)
# ===========================================================================
def load(clean: dict[str, pd.DataFrame]) -> None:
    log.info("STAGE 3/3: LOAD — building SQLite star schema at %s", DB_PATH)
    if not SCHEMA_PATH.exists():
        raise ETLError(f"Schema file not found: {SCHEMA_PATH}")

    DB_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA_PATH.read_text())

        nav = clean["02_nav_history_clean.csv"]
        full_range = pd.date_range(nav["date"].min(), nav["date"].max(), freq="D")
        dim_date = pd.DataFrame({"date": full_range})
        dim_date["year"] = dim_date["date"].dt.year
        dim_date["month"] = dim_date["date"].dt.month
        dim_date["month_name"] = dim_date["date"].dt.strftime("%b")
        dim_date["quarter"] = "Q" + dim_date["date"].dt.quarter.astype(str)
        dim_date["day_name"] = dim_date["date"].dt.day_name()
        dim_date["is_weekend"] = dim_date["date"].dt.dayofweek.isin([5, 6]).astype(int)
        dim_date["date"] = dim_date["date"].dt.strftime("%Y-%m-%d")
        dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
        log.info("  dim_date: %d rows loaded", len(dim_date))

        load_map = [
            ("01_fund_master_clean.csv", "dim_fund"),
            ("02_nav_history_clean.csv", "fact_nav"),
            ("08_investor_transactions_clean.csv", "fact_transactions"),
            ("07_scheme_performance_clean.csv", "fact_performance"),
            ("03_aum_by_fund_house_clean.csv", "fact_aum"),
            ("04_monthly_sip_inflows_clean.csv", "stg_monthly_sip_inflows"),
            ("05_category_inflows_clean.csv", "stg_category_inflows"),
            ("06_industry_folio_count_clean.csv", "stg_industry_folio_count"),
            ("09_portfolio_holdings_clean.csv", "stg_portfolio_holdings"),
            ("10_benchmark_indices_clean.csv", "stg_benchmark_indices"),
        ]

        row_checks = []
        for fname, table in load_map:
            df = clean[fname].copy()
            for col in df.columns:
                if col in ("date", "transaction_date", "launch_date", "portfolio_date", "month"):
                    try:
                        df[col] = pd.to_datetime(df[col]).dt.strftime("%Y-%m-%d")
                    except Exception:
                        pass
            if table == "fact_performance":
                df = df.drop(columns=["scheme_name", "fund_house", "category", "plan"])
            df.to_sql(table, conn, if_exists="append", index=False)
            row_checks.append((table, len(df)))
            log.info("  %-30s -> %-22s %6d rows loaded", fname, table, len(df))

        # Verification: row counts + foreign key integrity
        cur = conn.cursor()
        all_ok = True
        for table, expected in row_checks:
            actual = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            if actual != expected:
                all_ok = False
                log.error("  ROW COUNT MISMATCH in %s: expected %d, got %d", table, expected, actual)

        fk_issues = cur.execute("PRAGMA foreign_key_check").fetchall()
        if fk_issues:
            all_ok = False
            log.error("  FOREIGN KEY issues found: %d", len(fk_issues))

        if not all_ok:
            raise ETLError("Post-load verification failed — see log for details")

        conn.commit()
        log.info("LOAD complete: all row counts verified, 0 foreign key issues")

    except sqlite3.Error as e:
        conn.rollback()
        raise ETLError(f"Database error during load: {e}") from e
    finally:
        conn.close()


# ===========================================================================
# MAIN
# ===========================================================================
def main() -> int:
    start = datetime.now()
    log.info("=" * 70)
    log.info("Bluestock MF ETL Pipeline starting")
    log.info("=" * 70)

    try:
        raw = extract()
        clean = transform(raw)
        load(clean)
    except ETLError as e:
        log.error("PIPELINE FAILED: %s", e)
        return 1
    except Exception as e:
        log.error("PIPELINE FAILED with unexpected error: %s", e, exc_info=True)
        return 1

    elapsed = (datetime.now() - start).total_seconds()
    log.info("=" * 70)
    log.info("Pipeline completed successfully in %.1f seconds", elapsed)
    log.info("=" * 70)
    return 0


if __name__ == "__main__":
    sys.exit(main())
