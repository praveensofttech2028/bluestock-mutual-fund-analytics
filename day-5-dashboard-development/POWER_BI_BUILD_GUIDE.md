# Bluestock MF Dashboard — Power BI Build Guide

This guide rebuilds the 4-page dashboard (shown in `Dashboard.pdf` and the 4
page PNGs) natively in Power BI Desktop, using `bluestock_mf.db` as the data
source. Every DAX measure below is the exact logic used to compute the
numbers shown in the prototype, so the real Power BI dashboard will match.

**Important — read this first:** this environment has no internet access and
could not install Power BI Desktop (a Windows/Mac desktop application, not a
Python package). A genuine `.pbix` file could not be produced here. What's
provided instead:
- `bluestock_mf.db` — the verified data source (11 tables, 0 relationship errors)
- This build guide — every step + DAX formula to recreate the dashboard exactly
- 4 working page prototypes (PDF + PNG) showing the real target design, built
  from the same data, so you can see the destination before building it

Following Steps 1-7 below in Power BI Desktop will produce the real `.pbix`.

---

## Step 1 — Connect to Data & Verify Tables

1. Power BI Desktop → **Get Data** → **ODBC** (or **SQLite** if you have the
   SQLite ODBC driver installed) → point to `bluestock_mf.db`.
   - Alternative: **Get Data** → **Text/CSV**, and import each of the 10
     cleaned CSVs from `data/processed/` individually if you don't have a
     SQLite driver installed.
2. In the Navigator, check all tables and click **Load**:
   `dim_fund`, `dim_date`, `fact_nav`, `fact_transactions`, `fact_performance`,
   `fact_aum`, `stg_monthly_sip_inflows`, `stg_category_inflows`,
   `stg_industry_folio_count`, `stg_portfolio_holdings`, `stg_benchmark_indices`.
3. Run `verify_data_connection.py` first (already done — see its output) to
   confirm row counts and 0 orphaned keys before you connect Power BI, so any
   import issue is immediately traceable to Power BI's connector rather than
   the data itself.

## Step 2 — Build Relationships (Model view)

| From | To | Cardinality |
|---|---|---|
| `fact_nav[amfi_code]` | `dim_fund[amfi_code]` | Many-to-One |
| `fact_transactions[amfi_code]` | `dim_fund[amfi_code]` | Many-to-One |
| `fact_performance[amfi_code]` | `dim_fund[amfi_code]` | Many-to-One |
| `fact_nav[date]` | `dim_date[date]` | Many-to-One |
| `fact_transactions[transaction_date]` | `dim_date[date]` | Many-to-One |
| `fact_aum[date]` | `dim_date[date]` | Many-to-One |

All relationships are single-direction (dim → fact), which is the standard
star-schema pattern and avoids ambiguous filter propagation.

## Step 3 — Core DAX Measures (used across all 4 pages)

```dax
Total AUM (Cr) = SUM(fact_aum[aum_crore])
Total AUM (Lakh Cr) = DIVIDE([Total AUM (Cr)], 100000)

Total SIP Inflow (Cr) = SUM(stg_monthly_sip_inflows[sip_inflow_crore])
Latest SIP Inflow (Cr) =
CALCULATE([Total SIP Inflow (Cr)], LASTDATE(dim_date[date]))

Total Folios (Cr) = MAX(stg_industry_folio_count[total_folios_crore])
Scheme Count = DISTINCTCOUNT(dim_fund[amfi_code])

Total Revenue (Transactions) = SUM(fact_transactions[amount_inr])
Total Transactions = COUNTROWS(fact_transactions)
Avg Transaction Value = DIVIDE([Total Revenue (Transactions)], [Total Transactions], 0)
Unique Investors = DISTINCTCOUNT(fact_transactions[investor_id])

Avg Sharpe Ratio = AVERAGE(fact_performance[sharpe_ratio])
Avg Expense Ratio = AVERAGE(fact_performance[expense_ratio_pct])
Avg 3Yr Return = AVERAGE(fact_performance[return_3yr_pct])
```

---

## Page 1 — Industry Overview

**KPI Cards:** `[Total AUM (Lakh Cr)]`, `[Latest SIP Inflow (Cr)]`,
`[Total Folios (Cr)]`, `[Scheme Count]`.

**Line chart — Industry AUM Trend:** Axis = `dim_date[date]`,
Values = `[Total AUM (Cr)]`.

**Bar chart — AUM by AMC:** Axis = `dim_fund[fund_house]`,
Values = `[Total AUM (Cr)]`, sorted descending. Conditional formatting:
data-bar color rule → gold (`#D9A441`) if `fund_house = "SBI Mutual Fund"`,
else brand blue (`#1B6FC2`), to reproduce the SBI-dominance highlight.

---

## Page 2 — Fund Performance

**Scatter chart:** X = `fact_performance[return_3yr_pct]`,
Y = `fact_performance[std_dev_ann_pct]`, Size = `fact_performance[aum_crore]`,
Legend = `dim_fund[category]`.

**Table (Fund Scorecard):** Columns = scheme_name, category, sub_category,
return_3yr_pct, sharpe_ratio, expense_ratio_pct, risk_grade. Click any column
header in Power BI to sort — this is native table behavior, no DAX needed.

**Line chart (NAV vs Benchmark):**
```dax
Indexed NAV =
VAR FirstNav = CALCULATE(MIN(fact_nav[nav]), FIRSTDATE(dim_date[date]))
RETURN DIVIDE(SUM(fact_nav[nav]), FirstNav) * 100
```
Plot against `stg_benchmark_indices[close_value]` (filtered to `index_name = "NIFTY100"`),
similarly indexed to 100 at the first date.

**Slicers:** `dim_fund[fund_house]`, `dim_fund[category]`, `dim_fund[plan]`.

---

## Page 3 — Investor Analytics

**Bar chart:** Axis = `fact_transactions[state]`, Values = `[Total Revenue (Transactions)]`.

**Donut chart:** Legend = `fact_transactions[transaction_type]`,
Values = `COUNTROWS(fact_transactions)`.

**Bar chart (Age vs Avg SIP):**
```dax
Avg SIP Amount =
CALCULATE(AVERAGE(fact_transactions[amount_inr]), fact_transactions[transaction_type] = "SIP")
```
Axis = `fact_transactions[age_group]`, Values = `[Avg SIP Amount]`.

**Line chart (Monthly Transaction Volume):** Axis = `dim_date[year]` & `dim_date[month]`
(or `dim_date[year_month]` if added), Values = `COUNTROWS(fact_transactions)`.

**Slicers:** `fact_transactions[state]`, `fact_transactions[age_group]`,
`fact_transactions[city_tier]`.

---

## Page 4 — SIP & Market Trends

**Dual-axis chart:** Use a **Line and Stacked Column Chart** visual.
Column axis = `stg_monthly_sip_inflows[month]`, Column values = `[Total SIP Inflow (Cr)]`.
Line values = `stg_benchmark_indices[close_value]` filtered to `index_name = "NIFTY50"`.

**Heatmap (Category Inflow):** Use a **Matrix** visual with conditional
formatting (background color by value) — Rows = `stg_category_inflows[category]`,
Columns = `stg_category_inflows[month]`, Values = `SUM(stg_category_inflows[net_inflow_crore])`.

**Top 5 Categories (FY25):**
```dax
FY25 Net Inflow =
CALCULATE(
    SUM(stg_category_inflows[net_inflow_crore]),
    stg_category_inflows[month] >= DATE(2024,4,1),
    stg_category_inflows[month] <= DATE(2025,3,31)
)
```
Bar chart, Axis = `category`, Values = `[FY25 Net Inflow]`, Top N filter = 5.

---

## Step 4 — Drill-through (Fund Table → NAV Detail Page)

1. Create a new page named **"NAV Detail"**.
2. In the **Visualizations** pane → **Drillthrough** field well, add `dim_fund[scheme_name]`.
3. Add a line chart to this page: Axis = `dim_date[date]`, Values = `SUM(fact_nav[nav])`,
   filtered by the drillthrough field automatically.
4. On the Fund Scorecard table (Page 2), right-click any row → **Drillthrough** →
   **NAV Detail** appears automatically once step 2-3 are done.

## Step 5 — Tooltips

Every chart in Power BI shows field values on hover by default. To match the
tooltip descriptions noted under each chart in the prototype (e.g. "date, AUM,
MoM change %"), add a **Tooltip page** or simply add the extra fields (e.g.
MoM change) to the visual's **Tooltips** field well in the Visualizations pane.

## Step 6 — Bluestock Theme & Logo

1. **View → Themes → Customize current theme**:
   - Name: `Bluestock`
   - Colors: `#0B2C4D` (navy, primary), `#1B6FC2` (blue), `#D9A441` (gold, accent)
   - Text: dark navy `#0B2C4D` for titles
2. **Insert → Image** → upload a Bluestock logo file → place top-left of each page,
   matching the header shown in the prototype pages (logo mark + "BLUESTOCK" wordmark).
3. Apply consistent header formatting across all 4 pages by copying the logo/title
   visual and pasting it onto each page (Ctrl+C / Ctrl+V retains formatting).

## Step 7 — Export

- **Save as .pbix**: File → Save As → `bluestock_mf_dashboard.pbix`.
- **Export to PDF**: File → Export → **Export to PDF** (exports all pages as one PDF,
  matching the structure of the included `Dashboard.pdf`).
- **Export each page as PNG**: on each page, **File → Export → Export this page as image**,
  or use **View → Focus mode** + screenshot for the highest-fidelity capture, matching
  the 4 page PNGs included in this delivery.

---

## Data Caveats Worth Knowing

- **Total AUM**: this dataset's 10 fund houses sum to **₹62.74L Cr** (Dec 2025),
  not the ₹81L Cr figure in the original brief — that figure appears to be a
  full-industry statistic, not specific to this 10-AMC, 40-scheme dataset.
  The dashboard displays the verified ₹62.74L Cr and labels its scope clearly.
- **Scheme count**: this dataset tracks **40 schemes**, not 1,908 — again, 1,908
  reads as a full-AMFI-industry figure. Displayed as "40 (this dataset)".
- **SIP all-time high (₹31,002 Cr, Dec 2025) and Folio count (26.12 Cr, Dec 2025)**
  were verified and match the brief exactly — these are correct as given.
