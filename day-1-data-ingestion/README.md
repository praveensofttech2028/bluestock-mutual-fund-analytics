# Day 1 – Project Setup & Data Ingestion (ETL)

## Overview
This phase establishes the foundation of the Bluestock Mutual Fund Analytics project by organizing the project structure, ingesting raw datasets, and examining their initial data quality.

## Objectives
- Load and inspect all 10 source datasets.
- Understand dataset structures, dimensions, and data types.
- Explore mutual fund information and key attributes.
- Validate AMFI code consistency across related datasets.
- Retrieve sample live NAV data using the MFAPI public API.
- Document data-quality observations and external API mismatches.

## Project Structure

```text
day-1-data-ingestion/
│
├── data/
│   └── raw/
│       ├── 01_fund_master.csv
│       ├── 02_nav_history.csv
│       ├── 03_aum_by_fund_house.csv
│       ├── 04_monthly_sip_inflows.csv
│       ├── 05_category_inflows.csv
│       ├── 06_industry_folio_count.csv
│       ├── 07_scheme_performance.csv
│       ├── 08_investor_transactions.csv
│       ├── 09_portfolio_holdings.csv
│       ├── 10_benchmark_indices.csv
│       └── live_nav/
│
├── reports/
│   ├── day1_ingestion_report.txt
│   └── live_nav_data_quality_note.md
│
├── data_ingestion.py
└── live_nav_fetch.py
```

## Technologies Used
- Python
- Pandas
- Requests
- CSV data processing
- MFAPI public API

## Initial Ingestion Results

| Metric | Result |
|---|---:|
| Datasets loaded | 10 |
| Total records | 87,533 |
| Mutual fund schemes | 40 |
| Duplicate rows reported | 0 |
| Orphaned AMFI codes | 0 |

## Data Quality Observations
- All 10 datasets were loaded successfully.
- AMFI code sets were consistent across the four related datasets checked.
- No duplicate rows were reported.
- No expense ratios were outside the checked 0.1%–2.5% range.
- Live API scheme-code mismatches were documented separately.

**Important:** The internal AMFI identifiers in the project datasets are treated as project-specific synthetic identifiers. They must not be assumed to correspond to real-world MFAPI scheme codes.

## How to Run

Install dependencies:

```bash
pip install pandas requests
```

Run the ingestion script from this directory:

```bash
python data_ingestion.py
```

To fetch live NAV data (makes external API requests):

```bash
python live_nav_fetch.py
```

## Reports
- `reports/day1_ingestion_report.txt` – Dataset loading, exploration, and validation results.
- `reports/live_nav_data_quality_note.md` – Documentation of live NAV API mismatches.

## Status
**Day 1 – Project Setup & Data Ingestion: Completed**

