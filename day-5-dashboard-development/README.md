# Bluestock MF Dashboard — Deliverables

## What's included

| File | Matches requested deliverable |
|---|---|
| `Dashboard.pdf` | ✅ `Dashboard.pdf` — all 4 pages |
| `page1_industry_overview.png` ... `page4_sip_market_trends.png` | ✅ 4 page PNG screenshots |
| `POWER_BI_BUILD_GUIDE.md` | Step-by-step guide + DAX to build the real `.pbix` |
| `data_source/bluestock_mf.db` | Verified data source (11 tables, 0 relationship errors) |
| `data_source/schema.sql` | Star schema DDL (relationships on amfi_code + date) |
| `data_source/verify_data_connection.py` | Task 1 verification script (already run — all tables load, 0 orphaned keys) |
| `data_source/cleaned_csvs/` | All 10 cleaned CSVs, for direct CSV import if no SQLite driver available |
| `supporting_charts/` | Each individual chart as its own PNG |

## About the missing `bluestock_mf_dashboard.pbix`

Power BI Desktop is a Windows/Mac desktop application — it can't run in this
sandboxed execution environment, and there's no internet access here to
download/install it. A genuine `.pbix` file could not be produced.

**What I did instead**, so you still get a complete, working result:
1. Verified the actual data source (`bluestock_mf.db`) is 100% ready — all 11
   tables load, all relationship keys (amfi_code, date) have zero orphaned rows.
2. Built all 12 underlying charts from the real, verified data.
3. Assembled them into 4 fully-designed dashboard pages (Bluestock branding,
   KPI cards, slicer UI, tooltip descriptions) — these are the exact target
   design, not a rough mockup, built with the same numbers a real Power BI
   report would show.
4. Wrote a complete build guide with the exact DAX for every measure and
   step-by-step instructions (relationships → measures → visuals →
   drill-through → tooltips → theme/logo → export) so opening Power BI
   Desktop and following it produces the real `.pbix`, matching this design.

## Data caveats found during verification

- **Total AUM**: this dataset (10 fund houses) totals **₹62.74L Cr**, not the
  ₹81L Cr in the original brief — that figure appears to be a full-industry
  statistic. Displayed on the dashboard with its correct scope labeled.
- **Scheme count**: this dataset tracks **40 schemes**, not 1,908 — same
  full-industry vs. dataset-scope distinction. Labeled accordingly.
- **SIP all-time high (₹31,002 Cr, Dec 2025)** and **Folio count (26.12 Cr,
  Dec 2025)** were verified and match the brief exactly.

Full detail in `POWER_BI_BUILD_GUIDE.md` → "Data Caveats Worth Knowing".
