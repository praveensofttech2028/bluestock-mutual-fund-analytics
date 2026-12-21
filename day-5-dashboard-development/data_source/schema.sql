-- ============================================================================
-- Bluestock Mutual Fund Analytics - SQLite Star Schema
-- Database: bluestock_mf.db
-- ============================================================================
-- Design: one central date dimension + one fund dimension, surrounded by
-- 4 fact tables (nav, transactions, performance, aum). 5 additional staging
-- tables hold reference data that doesn't fit the star schema grain but is
-- still needed for analysis (SIP inflows, category inflows, folio counts,
-- portfolio holdings, benchmark indices).
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ----------------------------------------------------------------------------
-- DIMENSION: dim_fund
-- Grain: one row per mutual fund scheme (source: 01_fund_master_clean.csv)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_fund (
    amfi_code           INTEGER PRIMARY KEY,
    fund_house          TEXT NOT NULL,
    scheme_name          TEXT NOT NULL,
    category             TEXT NOT NULL,
    sub_category          TEXT,
    plan                  TEXT,
    launch_date            TEXT,
    benchmark              TEXT,
    expense_ratio_pct        REAL,
    exit_load_pct           REAL,
    min_sip_amount          REAL,
    min_lumpsum_amount        REAL,
    fund_manager            TEXT,
    risk_category            TEXT,
    sebi_category_code         TEXT
);

-- ----------------------------------------------------------------------------
-- DIMENSION: dim_date
-- Grain: one row per calendar day spanning the full range covered by
-- nav_history / benchmark_indices (generated, not sourced from a raw CSV)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date          TEXT PRIMARY KEY,      -- 'YYYY-MM-DD'
    year           INTEGER NOT NULL,
    month           INTEGER NOT NULL,
    month_name        TEXT NOT NULL,
    quarter          TEXT NOT NULL,
    day_name          TEXT NOT NULL,
    is_weekend         INTEGER NOT NULL   -- 0/1
);

-- ----------------------------------------------------------------------------
-- FACT: fact_nav
-- Grain: one row per (fund, calendar day) - source: 02_nav_history_clean.csv
-- ----------------------------------------------------------------------------
CREATE TABLE fact_nav (
    nav_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    amfi_code      INTEGER NOT NULL,
    date           TEXT NOT NULL,
    nav            REAL NOT NULL,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date) REFERENCES dim_date (date),
    UNIQUE (amfi_code, date)
);
CREATE INDEX idx_fact_nav_fund ON fact_nav (amfi_code);
CREATE INDEX idx_fact_nav_date ON fact_nav (date);

-- ----------------------------------------------------------------------------
-- FACT: fact_transactions
-- Grain: one row per investor transaction - source: 08_investor_transactions_clean.csv
-- ----------------------------------------------------------------------------
CREATE TABLE fact_transactions (
    transaction_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    investor_id           TEXT NOT NULL,
    transaction_date        TEXT NOT NULL,
    amfi_code             INTEGER NOT NULL,
    transaction_type         TEXT NOT NULL,     -- SIP / Lumpsum / Redemption
    amount_inr             REAL NOT NULL,
    state                  TEXT,
    city                   TEXT,
    city_tier                TEXT,
    age_group                TEXT,
    gender                  TEXT,
    annual_income_lakh          REAL,
    payment_mode              TEXT,
    kyc_status               TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (transaction_date) REFERENCES dim_date (date)
);
CREATE INDEX idx_fact_tx_fund ON fact_transactions (amfi_code);
CREATE INDEX idx_fact_tx_date ON fact_transactions (transaction_date);
CREATE INDEX idx_fact_tx_investor ON fact_transactions (investor_id);

-- ----------------------------------------------------------------------------
-- FACT: fact_performance
-- Grain: one row per fund (latest snapshot) - source: 07_scheme_performance_clean.csv
-- ----------------------------------------------------------------------------
CREATE TABLE fact_performance (
    performance_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    amfi_code             INTEGER NOT NULL,
    return_1yr_pct           REAL,
    return_3yr_pct           REAL,
    return_5yr_pct           REAL,
    benchmark_3yr_pct          REAL,
    alpha                  REAL,
    beta                   REAL,
    sharpe_ratio              REAL,
    sortino_ratio             REAL,
    std_dev_ann_pct            REAL,
    max_drawdown_pct           REAL,
    aum_crore                REAL,
    expense_ratio_pct           REAL,
    morningstar_rating          INTEGER,
    risk_grade               TEXT,
    expense_ratio_flag          TEXT,     -- OK / OUT_OF_RANGE
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    UNIQUE (amfi_code)
);
CREATE INDEX idx_fact_perf_fund ON fact_performance (amfi_code);

-- ----------------------------------------------------------------------------
-- FACT: fact_aum
-- Grain: one row per (fund_house, month) - source: 03_aum_by_fund_house_clean.csv
-- Note: fund_house is denormalized here rather than a separate dim, since
-- fund_house is a fund-level attribute already living in dim_fund, and this
-- fact aggregates at the fund_house level rather than the individual fund level.
-- ----------------------------------------------------------------------------
CREATE TABLE fact_aum (
    aum_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    date               TEXT NOT NULL,
    fund_house            TEXT NOT NULL,
    aum_lakh_crore          REAL,
    aum_crore             REAL,
    num_schemes            INTEGER,
    FOREIGN KEY (date) REFERENCES dim_date (date)
);
CREATE INDEX idx_fact_aum_date ON fact_aum (date);
CREATE INDEX idx_fact_aum_house ON fact_aum (fund_house);

-- ----------------------------------------------------------------------------
-- STAGING TABLES (reference data, not part of the star schema grain)
-- ----------------------------------------------------------------------------
CREATE TABLE stg_monthly_sip_inflows (
    month                  TEXT PRIMARY KEY,
    sip_inflow_crore            REAL,
    active_sip_accounts_crore       REAL,
    new_sip_accounts_lakh         REAL,
    sip_aum_lakh_crore           REAL,
    yoy_growth_pct             REAL
);

CREATE TABLE stg_category_inflows (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    month                  TEXT NOT NULL,
    category                 TEXT NOT NULL,
    net_inflow_crore            REAL
);

CREATE TABLE stg_industry_folio_count (
    month                  TEXT PRIMARY KEY,
    total_folios_crore            REAL,
    equity_folios_crore           REAL,
    debt_folios_crore            REAL,
    hybrid_folios_crore           REAL,
    others_folios_crore           REAL
);

CREATE TABLE stg_portfolio_holdings (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    amfi_code                INTEGER NOT NULL,
    stock_symbol              TEXT,
    stock_name               TEXT,
    sector                  TEXT,
    weight_pct                REAL,
    market_value_cr             REAL,
    current_price_inr            REAL,
    portfolio_date             TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code)
);

CREATE TABLE stg_benchmark_indices (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    date                   TEXT NOT NULL,
    index_name                TEXT NOT NULL,
    close_value               REAL,
    UNIQUE (date, index_name)
);
CREATE INDEX idx_stg_benchmark_date ON stg_benchmark_indices (date);
