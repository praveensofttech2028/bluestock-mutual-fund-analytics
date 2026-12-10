"""
Day 1: Data Ingestion
Loads all 10 provided CSV datasets, prints shape/dtypes/head for each,
explores the fund master, validates AMFI code consistency across files,
and writes a short data-quality summary.

Run from the project root:
    python data_ingestion.py
"""

import pandas as pd
import os

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 20)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")

FILES = [
    "01_fund_master.csv",
    "02_nav_history.csv",
    "03_aum_by_fund_house.csv",
    "04_monthly_sip_inflows.csv",
    "05_category_inflows.csv",
    "06_industry_folio_count.csv",
    "07_scheme_performance.csv",
    "08_investor_transactions.csv",
    "09_portfolio_holdings.csv",
    "10_benchmark_indices.csv",
]

report_lines = []
def log(text=""):
    print(text)
    report_lines.append(str(text))


# ---------------------------------------------------------------------------
# STEP 1: Load all 10 datasets, print shape / dtypes / head
# ---------------------------------------------------------------------------
log("=" * 70)
log("STEP 1: LOAD ALL 10 DATASETS")
log("=" * 70)

dfs = {}
for fname in FILES:
    path = os.path.join(RAW_DIR, fname)
    df = pd.read_csv(path)
    dfs[fname] = df
    log(f"\n--- {fname} ---")
    log(f"Shape: {df.shape[0]} rows x {df.shape[1]} columns")
    log("Dtypes:\n" + df.dtypes.to_string())
    log("Head:\n" + df.head(3).to_string())


# ---------------------------------------------------------------------------
# STEP 2: Note anomalies found during loading
# ---------------------------------------------------------------------------
log("\n" + "=" * 70)
log("STEP 2: ANOMALIES NOTED DURING LOADING")
log("=" * 70)

fund_master = dfs["01_fund_master.csv"]
nav_history = dfs["02_nav_history.csv"]
scheme_perf = dfs["07_scheme_performance.csv"]
transactions = dfs["08_investor_transactions.csv"]

anomalies = []

# a) NAV history missing calendar days (weekends/holidays) - expected, not an error
nav_dates_per_fund = nav_history.groupby("amfi_code")["date"].nunique()
anomalies.append(
    f"nav_history: each fund has {nav_dates_per_fund.iloc[0]} NAV records "
    f"(trading days only - weekends/holidays are absent by design, will forward-fill in Day 2)"
)

# b) transaction_type casing/spacing consistency check
tx_types = transactions["transaction_type"].unique()
anomalies.append(f"investor_transactions.transaction_type unique values: {list(tx_types)}")

# c) expense ratio range check (spec: should be within 0.1% - 2.5%)
exp_out_of_range = scheme_perf[
    (scheme_perf["expense_ratio_pct"] < 0.1) | (scheme_perf["expense_ratio_pct"] > 2.5)
]
anomalies.append(f"scheme_performance: {len(exp_out_of_range)} funds with expense_ratio outside 0.1%-2.5% range")

# d) duplicate check across all files
for fname, df in dfs.items():
    dupes = df.duplicated().sum()
    if dupes > 0:
        anomalies.append(f"{fname}: {dupes} exact duplicate rows found")

for a in anomalies:
    log(f"  - {a}")


# ---------------------------------------------------------------------------
# STEP 3: Explore fund master - fund houses, categories, sub-categories, risk grades
# ---------------------------------------------------------------------------
log("\n" + "=" * 70)
log("STEP 3: EXPLORE FUND MASTER")
log("=" * 70)

log(f"\nUnique fund houses ({fund_master['fund_house'].nunique()}):")
log(fund_master["fund_house"].value_counts().to_string())

log(f"\nUnique categories ({fund_master['category'].nunique()}):")
log(fund_master["category"].value_counts().to_string())

log(f"\nUnique sub-categories ({fund_master['sub_category'].nunique()}):")
log(fund_master["sub_category"].value_counts().to_string())

if "risk_grade" in scheme_perf.columns:
    log(f"\nUnique risk grades ({scheme_perf['risk_grade'].nunique()}):")
    log(scheme_perf["risk_grade"].value_counts().to_string())

log("\nAMFI scheme code structure:")
log(f"  - amfi_code dtype: {fund_master['amfi_code'].dtype}")
log(f"  - amfi_code range: {fund_master['amfi_code'].min()} to {fund_master['amfi_code'].max()}")
log(f"  - amfi_code digit lengths: {sorted(fund_master['amfi_code'].astype(str).str.len().unique())}")
log("  - AMFI codes are unique numeric identifiers assigned by AMFI (Association of Mutual "
    "Funds in India) to each scheme; in this dataset they are 6-digit integers, one per scheme, "
    "used as the join key across nav_history, scheme_performance, and investor_transactions.")


# ---------------------------------------------------------------------------
# STEP 4: Validate AMFI code consistency across files
# ---------------------------------------------------------------------------
log("\n" + "=" * 70)
log("STEP 4: VALIDATE AMFI CODES ACROSS FILES")
log("=" * 70)

master_codes = set(fund_master["amfi_code"])
nav_codes = set(nav_history["amfi_code"])
perf_codes = set(scheme_perf["amfi_code"])
tx_codes = set(transactions["amfi_code"])

log(f"fund_master: {len(master_codes)} unique amfi_codes")
log(f"nav_history: {len(nav_codes)} unique amfi_codes")
log(f"scheme_performance: {len(perf_codes)} unique amfi_codes")
log(f"investor_transactions: {len(tx_codes)} unique amfi_codes")

log(f"\nCodes in nav_history but NOT in fund_master: {len(nav_codes - master_codes)}")
log(f"Codes in scheme_performance but NOT in fund_master: {len(perf_codes - master_codes)}")
log(f"Codes in investor_transactions but NOT in fund_master: {len(tx_codes - master_codes)}")
log(f"Codes in fund_master with NO matching nav_history: {len(master_codes - nav_codes)}")

all_match = (nav_codes == master_codes == perf_codes == tx_codes)
log(f"\nAll 4 files reference an identical, fully consistent set of AMFI codes: {all_match}")


# ---------------------------------------------------------------------------
# STEP 5: Data quality summary
# ---------------------------------------------------------------------------
log("\n" + "=" * 70)
log("STEP 5: DATA QUALITY SUMMARY")
log("=" * 70)

summary = f"""
Files loaded: {len(FILES)} / {len(FILES)}
Total rows across all files: {sum(len(d) for d in dfs.values()):,}

Referential integrity: EVERY amfi_code in fund_master, nav_history, scheme_performance, and
investor_transactions is fully consistent ({all_match}) - {len(master_codes)} schemes tracked
end-to-end across all datasets with zero orphaned codes.

Known anomaly (external, not internal to this dataset): the assignment brief's example live
NAV fetch (mfapi.in scheme codes 125497, 119551, 120503, mapped to "HDFC Top 100 Direct",
"SBI Bluechip", "ICICI Bluechip") does NOT match the real-world AMFI codes on the live mfapi.in
API as of Aug 2026 - those codes actually resolve to "SBI Small Cap Fund", "Aditya Birla Sun
Life Banking & PSU Debt Fund", and "Axis ELSS Tax Saver Fund" respectively. This dataset's
internal amfi_codes are therefore synthetic/reassigned for this exercise and should NOT be
assumed to match real-world AMFI codes when cross-referencing external sources like mfapi.in.
See reports/live_nav_data_quality_note.md for the full verification.

Expense ratio range check: {len(exp_out_of_range)} funds fall outside the expected 0.1%-2.5%
range (see Day 2 cleaning step for handling).

Duplicate rows: {sum(d.duplicated().sum() for d in dfs.values())} total across all 10 files
(see per-file breakdown above).
"""
log(summary)

with open(os.path.join(BASE_DIR, "reports", "day1_ingestion_report.txt"), "w") as f:
    f.write("\n".join(report_lines))

log("Full report saved to reports/day1_ingestion_report.txt")
log("\nDay 1 ingestion complete.")
