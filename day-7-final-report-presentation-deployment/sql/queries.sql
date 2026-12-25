-- ============================================================================
-- Bluestock Mutual Fund Analytics - Analytical Queries
-- Database: bluestock_mf.db
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Q1. Top 5 funds by AUM
-- ----------------------------------------------------------------------------
SELECT
    df.scheme_name,
    df.fund_house,
    df.category,
    fp.aum_crore
FROM fact_performance fp
JOIN dim_fund df ON fp.amfi_code = df.amfi_code
ORDER BY fp.aum_crore DESC
LIMIT 5;

-- ----------------------------------------------------------------------------
-- Q2. Average NAV per month (across all funds)
-- ----------------------------------------------------------------------------
SELECT
    strftime('%Y-%m', date) AS month,
    ROUND(AVG(nav), 2) AS avg_nav,
    COUNT(DISTINCT amfi_code) AS num_funds
FROM fact_nav
GROUP BY month
ORDER BY month;

-- ----------------------------------------------------------------------------
-- Q3. SIP Year-over-Year growth (from stg_monthly_sip_inflows, precomputed)
-- ----------------------------------------------------------------------------
SELECT
    month,
    sip_inflow_crore,
    yoy_growth_pct
FROM stg_monthly_sip_inflows
ORDER BY month;

-- ----------------------------------------------------------------------------
-- Q4. Transactions by state (volume + revenue)
-- ----------------------------------------------------------------------------
SELECT
    state,
    COUNT(*) AS num_transactions,
    ROUND(SUM(amount_inr), 0) AS total_amount_inr,
    ROUND(AVG(amount_inr), 2) AS avg_amount_inr
FROM fact_transactions
GROUP BY state
ORDER BY total_amount_inr DESC;

-- ----------------------------------------------------------------------------
-- Q5. Funds with expense_ratio < 1%
-- ----------------------------------------------------------------------------
SELECT
    df.scheme_name,
    df.fund_house,
    df.category,
    fp.expense_ratio_pct
FROM fact_performance fp
JOIN dim_fund df ON fp.amfi_code = df.amfi_code
WHERE fp.expense_ratio_pct < 1.0
ORDER BY fp.expense_ratio_pct ASC;

-- ----------------------------------------------------------------------------
-- Q6. Top 5 fund houses by total AUM (latest month on record)
-- ----------------------------------------------------------------------------
SELECT
    fund_house,
    aum_crore,
    num_schemes
FROM fact_aum
WHERE date = (SELECT MAX(date) FROM fact_aum)
ORDER BY aum_crore DESC
LIMIT 5;

-- ----------------------------------------------------------------------------
-- Q7. Monthly transaction revenue trend (Lumpsum + SIP + Redemption combined)
-- ----------------------------------------------------------------------------
SELECT
    strftime('%Y-%m', transaction_date) AS month,
    transaction_type,
    ROUND(SUM(amount_inr), 0) AS total_amount_inr,
    COUNT(*) AS num_transactions
FROM fact_transactions
GROUP BY month, transaction_type
ORDER BY month, transaction_type;

-- ----------------------------------------------------------------------------
-- Q8. Category-wise average 3-year return and Sharpe ratio
-- ----------------------------------------------------------------------------
SELECT
    df.category,
    COUNT(*) AS num_funds,
    ROUND(AVG(fp.return_3yr_pct), 2) AS avg_return_3yr_pct,
    ROUND(AVG(fp.sharpe_ratio), 2) AS avg_sharpe_ratio,
    ROUND(AVG(fp.expense_ratio_pct), 2) AS avg_expense_ratio_pct
FROM fact_performance fp
JOIN dim_fund df ON fp.amfi_code = df.amfi_code
GROUP BY df.category
ORDER BY avg_return_3yr_pct DESC;

-- ----------------------------------------------------------------------------
-- Q9. Top 10 sectors by total portfolio weight across all fund holdings
-- ----------------------------------------------------------------------------
SELECT
    sector,
    COUNT(DISTINCT amfi_code) AS num_funds_holding,
    ROUND(SUM(market_value_cr), 2) AS total_market_value_cr,
    ROUND(AVG(weight_pct), 2) AS avg_weight_pct
FROM stg_portfolio_holdings
GROUP BY sector
ORDER BY total_market_value_cr DESC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Q10. Investor transaction behaviour by age group and transaction type
-- ----------------------------------------------------------------------------
SELECT
    age_group,
    transaction_type,
    COUNT(*) AS num_transactions,
    ROUND(AVG(amount_inr), 2) AS avg_amount_inr,
    ROUND(SUM(amount_inr), 0) AS total_amount_inr
FROM fact_transactions
GROUP BY age_group, transaction_type
ORDER BY age_group, transaction_type;
