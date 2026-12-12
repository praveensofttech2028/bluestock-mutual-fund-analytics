# Day 2 — Data Cleaning & SQL Database Design

## Bluestock Mutual Fund Analytics

### Overview

Day 2 focuses on transforming the raw mutual fund datasets into clean, structured data and organizing them into a relational SQLite database for further analysis.

The objective is to improve data quality, maintain consistency across datasets, and prepare a reliable database for downstream analytics.

### Objectives

- Clean and standardize all 10 project datasets.
- Handle missing values, duplicate records, and data inconsistencies.
- Standardize transaction types and categorical values.
- Validate numerical and date fields.
- Design a relational SQLite database using a star-schema approach.
- Load cleaned datasets into their corresponding database tables.
- Verify database row counts and integrity.

### Project Structure

```text
day-2-data-cleaning-sql/
│
├── clean_data.py
├── load_to_sqlite.py
├── requirements.txt
├── README.md
│
├── data/
│   └── processed/
│       ├── 01_fund_master_clean.csv
│       ├── 02_nav_history_clean.csv
│       ├── 03_aum_by_fund_house_clean.csv
│       ├── 04_monthly_sip_inflows_clean.csv
│       ├── 05_category_inflows_clean.csv
│       ├── 06_industry_folio_count_clean.csv
│       ├── 07_scheme_performance_clean.csv
│       ├── 08_investor_transactions_clean.csv
│       ├── 09_portfolio_holdings_clean.csv
│       └── 10_benchmark_indices_clean.csv
│
├── database/
│   └── bluestock_mf.db
│
├── sql/
│   ├── schema.sql
│   └── queries.sql
│
└── reports/
    └── day2_cleaning_report.txt
```

### Data Cleaning

The cleaning pipeline processes 10 datasets using Python, Pandas, and NumPy.

Key operations include:

- Date parsing and standardization.
- Duplicate record checks.
- Numeric field validation.
- Transaction type standardization.
- KYC status validation.
- NAV calendar-date completion.
- Expense ratio range validation.
- Generation of a cleaning summary report.

### Data Cleaning Results

| Dataset | Processed Rows |
|---|---:|
| Fund Master | 40 |
| NAV History | 64,320 |
| AUM by Fund House | 90 |
| Monthly SIP Inflows | 48 |
| Category Inflows | 144 |
| Industry Folio Count | 21 |
| Scheme Performance | 40 |
| Investor Transactions | 32,778 |
| Portfolio Holdings | 322 |
| Benchmark Indices | 8,050 |

All 10 processed CSV files were generated successfully.

### SQL Database Design

The project uses SQLite and SQLAlchemy to create and populate a relational database.

The schema includes:

**Dimension tables**
- `dim_fund`
- `dim_date`

**Fact tables**
- `fact_nav`
- `fact_transactions`
- `fact_performance`
- `fact_aum`

**Staging tables**
- `stg_monthly_sip_inflows`
- `stg_category_inflows`
- `stg_industry_folio_count`
- `stg_portfolio_holdings`
- `stg_benchmark_indices`

The database uses primary keys and foreign-key relationships where defined in the schema.

### SQL Analytical Queries

The `sql/queries.sql` file contains 10 analytical queries covering:

1. Top five funds by AUM.
2. Average NAV by month.
3. SIP year-over-year growth.
4. Transaction volume and amounts by state.
5. Funds with expense ratios below 1%.
6. Top fund houses by latest recorded AUM.
7. Monthly transaction amount trends by transaction type.
8. Category-wise average three-year returns and Sharpe ratios.
9. Top sectors by portfolio market value.
10. Investor transaction behaviour by age group and transaction type.

### Technologies Used

- Python
- Pandas
- NumPy
- SQLite
- SQLAlchemy
- SQL

### How to Run

Run commands from the repository root.

**1. Activate the Day 2 virtual environment**

```bash
source "day-2-data-cleaning-sql/.venv/bin/activate"
```

**2. Install dependencies**

```bash
pip install -r "day-2-data-cleaning-sql/requirements.txt"
```

**3. Run the data-cleaning pipeline**

```bash
python "day-2-data-cleaning-sql/clean_data.py"
```

**4. Load the cleaned datasets into a new SQLite database**

```bash
python "day-2-data-cleaning-sql/load_to_sqlite.py" --db-path "/tmp/bluestock_mf_day2_test.db"
```

The loader intentionally refuses to overwrite an existing database. Choose a new path when building another database.

### Validation

The separate test database was successfully validated.

- All 10 cleaned datasets loaded successfully.
- Database row counts matched the expected CSV row counts.
- `PRAGMA integrity_check` returned `ok`.
- `PRAGMA foreign_key_check` reported no violations.

### Day 2 Outcome

Successfully completed the data-cleaning pipeline, generated 10 processed datasets, designed the SQLite database schema, loaded the datasets, and validated the resulting test database.

This establishes the data foundation for the next phase: Exploratory Data Analysis (EDA).

---

**Project:** Bluestock Mutual Fund Analytics  
**Phase:** Day 2 — Data Cleaning & SQL Database Design