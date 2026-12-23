# Day 6 — Advanced Analytics + Risk Metrics

## Project Overview

This phase extends the Mutual Fund Analytics project with advanced risk measurement, investor behaviour analysis, fund recommendation, and portfolio concentration analysis.

The implementation uses Python, Pandas, NumPy, Matplotlib, and Seaborn.

## Analytical Tasks

### 1. Historical Value at Risk (VaR) and Conditional Value at Risk (CVaR)
- Calculates historical VaR at the 95% confidence level.
- Calculates CVaR (Expected Shortfall) to measure the average return in the worst 5% of observations.
- Compares downside risk across mutual fund schemes.

### 2. Rolling 90-Day Sharpe Ratio
- Calculates rolling 90-day Sharpe ratios using daily returns.
- Uses 252 trading days for annualisation.
- Visualises risk-adjusted performance for the five largest funds by AUM.

### 3. Investor Cohort Analysis
- Groups investors by the year of their first transaction.
- Compares investor behaviour across the available cohorts.
- The supplied transaction data covers January 2024 to May 2025.

### 4. SIP Continuity Analysis
- Examines gaps between consecutive SIP transactions.
- Identifies investors with longer-than-expected SIP intervals.
- Provides a relative ranking of investors based on SIP continuity.

**Data limitation:** The supplied SIP transactions are much sparser than a typical monthly SIP schedule. Therefore, the 35-day threshold flags many investors as potentially at risk. The resulting at-risk percentage is not a reliable real-world churn estimate. Relative gap rankings are more useful for this dataset.

### 5. Risk-Based Fund Recommender
- Provides sample fund recommendations for Low, Moderate, and High risk appetites.
- Uses risk-category mapping and Sharpe ratio ranking.
- Implemented as a standalone Python script: `recommender.py`.

**Important:** This is an educational project demonstration, not personalised financial advice or a validated investment recommendation system. A high Sharpe ratio, particularly for low-volatility funds, should not be interpreted as high absolute returns.

### 6. Sector Concentration Analysis (HHI)
- Calculates the Herfindahl-Hirschman Index (HHI) from sector portfolio weights.
- Compares concentration across equity funds.
- Higher HHI indicates greater sector concentration.

## Project Structure

```text
day-6-advanced-analytics-risk-metrics/
├── Advanced_Analytics.ipynb
├── recommender.py
├── requirements.txt
├── var_cvar_report.csv
├── rolling_sharpe_chart.png
├── charts/
│   ├── 01_cvar_by_fund.png
│   ├── 03_cohort_analysis.png
│   ├── 04_sip_continuity_distribution.png
│   ├── 06_sector_hhi_by_fund.png
│   └── rolling_sharpe_chart.png
└── data/
    ├── 01_fund_master.csv
    ├── 02_nav_history.csv
    ├── 03_aum_by_fund_house.csv
    ├── 04_monthly_sip_inflows.csv
    ├── 05_category_inflows.csv
    ├── 06_industry_folio_count.csv
    ├── 07_scheme_performance.csv
    ├── 08_investor_transactions.csv
    ├── 09_portfolio_holdings.csv
    └── 10_benchmark_indices.csv
```

## Installation

Install dependencies:

pip install -r requirements.txt

## Run the Analysis

jupyter notebook Advanced_Analytics.ipynb

## Run the Fund Recommender

python recommender.py

## Key Insights

1. Low-volatility funds can show high Sharpe ratios.
2. Equity and small/mid-cap funds can exhibit greater downside risk.
3. SIP continuity results are affected by transaction frequency.
4. Investor cohorts can differ in average SIP size and total investment.
5. Sector concentration provides a risk perspective separate from returns and Sharpe ratios.

## Limitations

- Results depend on the supplied datasets and their coverage.
- Investor transaction history spans January 2024 to May 2025.
- SIP continuity thresholds should be recalibrated for real monthly SIP data.
- The recommender is an educational demonstration, not a standalone investment decision tool.
- Historical risk and return measurements do not guarantee future performance.

## Technologies Used

- Python
- Pandas
- NumPy
- Matplotlib
- Seaborn
- Jupyter Notebook
- CSV datasets
