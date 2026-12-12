"""
Day 2: Clean all 10 datasets
- nav_history: parse dates, sort by amfi_code+date, forward-fill missing NAV for
  holidays/weekends, remove duplicates, validate NAV > 0
- investor_transactions: standardise transaction_type, validate amount > 0, fix date
  formats, check KYC status enum values
- scheme_performance: validate all return values are numeric, flag anomalies, check
  expense_ratio range (0.1% - 2.5%)
- All other files: dedupe + basic type/whitespace cleanup, so all 10 cleaned CSVs
  are written to data/processed/

Run from the project root:
    python clean_data.py
"""

import pandas as pd
import numpy as np
import os

pd.set_option("display.width", 160)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

RAW_DIR = os.path.join(PROJECT_ROOT, "day-1-data-ingestion", "data", "raw")
PROC_DIR = os.path.join(BASE_DIR, "data", "processed")
REPORT_DIR = os.path.join(BASE_DIR, "reports")

os.makedirs(PROC_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

report_lines = []
def log(text=""):
    print(text)
    report_lines.append(str(text))


# ===========================================================================
# 1. CLEAN nav_history.csv
# ===========================================================================
log("=" * 70)
log("CLEANING: 02_nav_history.csv")
log("=" * 70)

nav = pd.read_csv(os.path.join(RAW_DIR, "02_nav_history.csv"))
before = len(nav)

# Remove exact duplicates
nav = nav.drop_duplicates()
log(f"Duplicates removed: {before - len(nav)}")

# Parse dates, sort by amfi_code + date
nav["date"] = pd.to_datetime(nav["date"])
nav = nav.sort_values(["amfi_code", "date"]).reset_index(drop=True)

# Validate NAV > 0
invalid_nav = (nav["nav"] <= 0).sum()
log(f"Invalid NAV values (<=0) found: {invalid_nav}")
nav = nav[nav["nav"] > 0]

# Forward-fill missing NAV for holidays/weekends: reindex each fund onto a full
# calendar-day range and forward-fill from the prior trading day's NAV
filled_frames = []
for code, grp in nav.groupby("amfi_code"):
    grp = grp.set_index("date").sort_index()
    full_range = pd.date_range(grp.index.min(), grp.index.max(), freq="D")
    grp = grp.reindex(full_range)
    grp["amfi_code"] = code
    grp["nav"] = grp["nav"].ffill()
    filled_frames.append(grp)

nav_clean = pd.concat(filled_frames).reset_index().rename(columns={"index": "date"})
nav_clean = nav_clean[["amfi_code", "date", "nav"]]
log(f"Rows before forward-fill (trading days only): {len(nav)}")
log(f"Rows after forward-fill (full calendar days): {len(nav_clean)}")
log(f"Calendar days added via forward-fill: {len(nav_clean) - len(nav)}")

remaining_invalid = (nav_clean["nav"] <= 0).sum() + nav_clean["nav"].isnull().sum()
log(f"Remaining invalid/null NAV after cleaning: {remaining_invalid}")

nav_clean.to_csv(os.path.join(PROC_DIR, "02_nav_history_clean.csv"), index=False)
log(f"Saved: data/processed/02_nav_history_clean.csv ({len(nav_clean)} rows)\n")


# ===========================================================================
# 2. CLEAN investor_transactions.csv
# ===========================================================================
log("=" * 70)
log("CLEANING: 08_investor_transactions.csv")
log("=" * 70)

tx = pd.read_csv(os.path.join(RAW_DIR, "08_investor_transactions.csv"))
before = len(tx)
tx = tx.drop_duplicates()
log(f"Duplicates removed: {before - len(tx)}")

# Standardise transaction_type: trim whitespace, title-case, map known variants
tx["transaction_type"] = tx["transaction_type"].astype(str).str.strip()
type_map = {
    "sip": "SIP", "SIP": "SIP",
    "lumpsum": "Lumpsum", "Lump Sum": "Lumpsum", "LUMPSUM": "Lumpsum", "Lumpsum": "Lumpsum",
    "redemption": "Redemption", "REDEMPTION": "Redemption", "Redemption": "Redemption",
}
tx["transaction_type"] = tx["transaction_type"].apply(lambda x: type_map.get(x, type_map.get(x.lower(), x)))
allowed_types = {"SIP", "Lumpsum", "Redemption"}
invalid_types = tx[~tx["transaction_type"].isin(allowed_types)]
log(f"transaction_type values after standardisation: {sorted(tx['transaction_type'].unique())}")
log(f"Rows with non-standard transaction_type after mapping: {len(invalid_types)}")

# Validate amount > 0
invalid_amount = (tx["amount_inr"] <= 0).sum()
log(f"Invalid amount_inr values (<=0) found: {invalid_amount}")
tx = tx[tx["amount_inr"] > 0]

# Fix date formats (coerce mixed formats -> proper datetime)
tx["transaction_date"] = pd.to_datetime(tx["transaction_date"], errors="coerce")
bad_dates = tx["transaction_date"].isnull().sum()
log(f"Transaction dates that failed to parse: {bad_dates}")
tx = tx.dropna(subset=["transaction_date"])

# Check KYC status enum values
allowed_kyc = {"Verified", "Pending", "Rejected"}
tx["kyc_status"] = tx["kyc_status"].astype(str).str.strip().str.title()
invalid_kyc = tx[~tx["kyc_status"].isin(allowed_kyc)]
log(f"kyc_status values found: {sorted(tx['kyc_status'].unique())}")
log(f"Rows with kyc_status outside {{Verified, Pending, Rejected}}: {len(invalid_kyc)}")

tx.to_csv(os.path.join(PROC_DIR, "08_investor_transactions_clean.csv"), index=False)
log(f"Saved: data/processed/08_investor_transactions_clean.csv ({len(tx)} rows)\n")


# ===========================================================================
# 3. CLEAN scheme_performance.csv
# ===========================================================================
log("=" * 70)
log("CLEANING: 07_scheme_performance.csv")
log("=" * 70)

sp = pd.read_csv(os.path.join(RAW_DIR, "07_scheme_performance.csv"))
before = len(sp)
sp = sp.drop_duplicates()
log(f"Duplicates removed: {before - len(sp)}")

# Validate all return/ratio columns are numeric
numeric_cols = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct",
                 "alpha", "beta", "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct",
                 "max_drawdown_pct", "aum_crore", "expense_ratio_pct"]

for col in numeric_cols:
    non_numeric_before = sp[col].apply(lambda x: not isinstance(x, (int, float, np.integer, np.floating))).sum()
    sp[col] = pd.to_numeric(sp[col], errors="coerce")
    non_numeric_after_coerce = sp[col].isnull().sum()
    if non_numeric_before > 0 or non_numeric_after_coerce > 0:
        log(f"  {col}: {non_numeric_after_coerce} values could not be parsed as numeric (set to NaN)")

log(f"All {len(numeric_cols)} numeric columns validated (non-numeric values would be coerced to NaN and flagged above).")

# Flag statistical anomalies: returns outside a plausible -50% to +100% band
for col in ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct"]:
    anomalies = sp[(sp[col] < -50) | (sp[col] > 100)]
    if len(anomalies) > 0:
        log(f"  ANOMALY: {len(anomalies)} rows with {col} outside plausible [-50%, 100%] range")

# Check expense_ratio range (0.1% - 2.5%)
exp_low, exp_high = 0.1, 2.5
out_of_range = sp[(sp["expense_ratio_pct"] < exp_low) | (sp["expense_ratio_pct"] > exp_high)]
log(f"expense_ratio_pct range in data: {sp['expense_ratio_pct'].min():.2f}% - {sp['expense_ratio_pct'].max():.2f}%")
log(f"Funds with expense_ratio outside [{exp_low}%, {exp_high}%]: {len(out_of_range)}")
sp["expense_ratio_flag"] = np.where(
    (sp["expense_ratio_pct"] < exp_low) | (sp["expense_ratio_pct"] > exp_high), "OUT_OF_RANGE", "OK"
)

sp.to_csv(os.path.join(PROC_DIR, "07_scheme_performance_clean.csv"), index=False)
log(f"Saved: data/processed/07_scheme_performance_clean.csv ({len(sp)} rows)\n")


# ===========================================================================
# 4. CLEAN remaining 7 files (dedupe + whitespace/type cleanup)
# ===========================================================================
log("=" * 70)
log("CLEANING: remaining 7 files (dedupe + basic normalisation)")
log("=" * 70)

remaining_files = {
    "01_fund_master.csv": "01_fund_master_clean.csv",
    "03_aum_by_fund_house.csv": "03_aum_by_fund_house_clean.csv",
    "04_monthly_sip_inflows.csv": "04_monthly_sip_inflows_clean.csv",
    "05_category_inflows.csv": "05_category_inflows_clean.csv",
    "06_industry_folio_count.csv": "06_industry_folio_count_clean.csv",
    "09_portfolio_holdings.csv": "09_portfolio_holdings_clean.csv",
    "10_benchmark_indices.csv": "10_benchmark_indices_clean.csv",
}

for src, dst in remaining_files.items():
    df = pd.read_csv(os.path.join(RAW_DIR, src))
    before = len(df)
    df = df.drop_duplicates()
    # Trim whitespace on all string/object columns
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip()
    df.to_csv(os.path.join(PROC_DIR, dst), index=False)
    log(f"{src}: {before} -> {len(df)} rows (dedup: {before - len(df)}) -> saved {dst}")

log("\nAll 10 cleaned CSVs saved to data/processed/")

with open(os.path.join(REPORT_DIR, "day2_cleaning_report.txt"), "w") as f:
    f.write("\n".join(report_lines))
log("Full cleaning report saved to reports/day2_cleaning_report.txt")
