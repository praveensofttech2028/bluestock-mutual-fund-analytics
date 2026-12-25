# Bluestock MF Capstone

End-to-end mutual fund analytics project: ETL pipeline → SQLite star schema →
EDA → performance metrics (Sharpe/Sortino/Alpha/Beta/VaR/CAGR) → advanced
analytics (cohorts, SIP continuity, recommender) → interactive dashboard →
final report & presentation.

## Quick start

```bash
pip install -r requirements.txt
python scripts/etl_pipeline.py        # Extract -> Transform -> Load (one command, no manual steps)
python scripts/compute_metrics.py     # Sharpe, Sortino, Alpha/Beta, VaR/CVaR, CAGR, scorecard
python scripts/recommender.py Moderate   # Fund recommendation by risk appetite
```

Then open `notebooks/01_data_ingestion.ipynb` through `05_advanced_analytics.ipynb`
in order for the full exploratory walkthrough (each is pre-executed with real
output already saved, so they're readable without re-running).

## Deliverable map

| ID | Deliverable | Location | Weight |
|---|---|---|---|
| D1 | ETL pipeline script | `scripts/etl_pipeline.py` | 15% |
| D2 | SQLite database | `data/db/bluestock_mf.db` (+ `sql/schema.sql`, not committed — see `.gitignore`) | 10% |
| D3 | EDA notebook | `notebooks/03_eda_analysis.ipynb` | 15% |
| D4 | Performance metrics | `notebooks/04_performance_analytics.ipynb` + `reports/fund_scorecard.csv`, `reports/alpha_beta.csv` | 15% |
| D5 | Interactive dashboard | `dashboard/Dashboard.pdf` + 4 page PNGs (see `dashboard/POWER_BI_BUILD_GUIDE.md` re: `.pbix` limitation) | 20% |
| D6 | Advanced analytics | `notebooks/05_advanced_analytics.ipynb` + `reports/var_cvar_report.csv` | 10% |
| D7 | Final report + slides | `reports/Final_Report.pdf` + `reports/Presentation.pptx` | 15% |

## Folder structure

```
bluestock_mf_capstone/
├── data/
│   ├── raw/           <- original 10 CSVs
│   ├── processed/     <- cleaned, merged CSVs (output of etl_pipeline.py)
│   └── db/             <- bluestock_mf.db (NOT committed to git — see .gitignore)
├── notebooks/
│   ├── 01_data_ingestion.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_eda_analysis.ipynb
│   ├── 04_performance_analytics.ipynb
│   └── 05_advanced_analytics.ipynb
├── scripts/
│   ├── etl_pipeline.py       <- single command: raw CSVs -> clean CSVs -> SQLite
│   ├── live_nav_fetch.py     <- fetches live NAV from mfapi.in
│   ├── compute_metrics.py    <- Sharpe/Sortino/Alpha/Beta/VaR/CAGR, standalone
│   └── recommender.py        <- risk-appetite-based fund recommender
├── sql/
│   ├── schema.sql            <- star schema DDL (dim_fund, dim_date + 4 facts + 5 staging)
│   └── queries.sql           <- 10 analytical queries
├── dashboard/
│   ├── Dashboard.pdf
│   ├── page1-4_*.png
│   ├── POWER_BI_BUILD_GUIDE.md  <- exact DAX + steps to build the real .pbix
│   └── supporting_charts/
├── reports/
│   ├── Final_Report.pdf
│   ├── Presentation.pptx
│   ├── fund_scorecard.csv
│   ├── alpha_beta.csv
│   ├── var_cvar_report.csv
│   └── benchmark_comparison_chart.png
├── bonus/                     <- bonus challenge attempts (see bonus/README.md)
├── requirements.txt
├── .gitignore
└── README.md
```

## Common mistakes checklist — how this project addresses each

| Mistake | How it's avoided here |
|---|---|
| Hard-coding file paths | All scripts use `pathlib.Path` resolved relative to `__file__`, not the working directory |
| Not handling weekends/holidays in NAV | `etl_pipeline.py` reindexes each fund to a full calendar-day range and `.ffill()`s — see `clean_nav_history()` |
| Using calendar days for CAGR | `compute_metrics.py` and notebook 04 annualize CAGR using **trading-day counts** (`252 / n_trading_days`), not calendar-day span |
| Dashboard with no slicers | Every dashboard page has 2-3 slicers (see `dashboard/` page screenshots and the build guide) |
| Confusing AUM lakh crore with scheme-level AUM crore | Column names are explicit throughout: `aum_lakh_crore` (industry/fund-house level) vs `aum_crore` (scheme level) |
| Committing `.db` files to GitHub | `*.db` is in `.gitignore`; `sql/schema.sql` is committed instead, and `scripts/etl_pipeline.py` rebuilds the database from scratch in ~1 second |

## Known data caveats (found during this project, documented for transparency)

- This dataset's internal `amfi_code` values do **not** match real-world
  mfapi.in codes for the same fund names (verified via live API call).
- The dashboard's claimed industry-wide figures (₹81L Cr AUM, 1,908 schemes)
  don't match this dataset's scope (₹62.74L Cr across 10 fund houses, 40
  schemes) — these read as full-AMFI-industry statistics, not specific to
  this dataset. Displayed with correct scope labels throughout.
- SIP all-time high (₹31,002 Cr, Dec 2025) and folio count (13.26 Cr → 26.12
  Cr) were verified and match the brief exactly.

Full detail in each notebook and in `dashboard/POWER_BI_BUILD_GUIDE.md`.

## Bonus challenges

See `bonus/README.md` for full status (B1, B2, B3, B4 done; B5 not
attempted in this pass — noted honestly rather than
claimed).
