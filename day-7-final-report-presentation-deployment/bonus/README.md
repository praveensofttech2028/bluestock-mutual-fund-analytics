# Bonus Challenges — Status

| ID | Challenge | Status | Files |
|---|---|---|---|
| B1 | Cron job — auto-fetch NAV from mfapi.in every weekday 8 PM | Documented | `B1_cron_scheduling.md` |
| B2 | Streamlit web app (Power BI alternative) | Done (code verified, not run live) | `B2_streamlit_app.py`, `B2_requirements.txt` |
| B3 | Monte Carlo simulation — 5yr NAV projection with uncertainty bands | Done | `B3_monte_carlo_simulation.py`, `B3_monte_carlo_projection.png`, `B3_monte_carlo_summary.csv` |
| B4 | Markowitz Efficient Frontier (5 funds) | Done | `B4_markowitz_efficient_frontier.py`, `B4_efficient_frontier.png`, `B4_portfolio_weights.csv` |
| B5 | Automated HTML email report generator | Not attempted | — |

## B1 — Cron Scheduling
`B1_cron_scheduling.md` documents the exact crontab entry and wrapper script
needed to run `scripts/live_nav_fetch.py` every weekday at 8 PM — not
scheduled live in this sandboxed environment (no persistent cron daemon
available here), but the configuration is complete and ready to install on
any real server.

## B2 — Streamlit Web App
`B2_streamlit_app.py` — a 4-page interactive web app covering the same
ground as the Power BI dashboard (D5), with real functional filters
(multiselect/selectbox widgets that actually filter the underlying
dataframes, not just decorative UI): Industry Overview, Fund Performance,
Investor Analytics, SIP & Market Trends.

**Important caveat:** `pip install streamlit` failed in this sandbox (no
internet access), so the app could not actually be launched and visually
verified here — the same limitation documented for the `.pbix` dashboard.
What *was* done to maximize confidence without a live run:
- `python3 -m py_compile` — confirms valid Python syntax
- Every page's exact data-loading, filtering, and chart-prep logic was
  extracted and run standalone against the real cleaned CSVs (outside
  Streamlit) — confirmed 0 KeyErrors and non-empty results on all 4 pages
- Checked all Streamlit API calls against the documented API (`st.metric`,
  `st.multiselect`, `st.line_chart`, `st.bar_chart`, `st.pyplot`,
  `st.dataframe`, column-config args) for correct usage

To actually run it:
```bash
pip install -r bonus/B2_requirements.txt
streamlit run bonus/B2_streamlit_app.py
```
If anything breaks on your machine despite the checks above, it's most
likely a Streamlit version difference in one specific widget call — the
data logic itself is verified correct.

## B3 — Monte Carlo Simulation
Runs 2,000 Geometric Brownian Motion simulations per fund (drift = historical
mean daily return, volatility = historical daily std dev) across the same
top-5-by-AUM funds selected in B4, for consistency. Reports the median
projected NAV path plus 10th/90th percentile uncertainty bands over a 5-year
(1,260 trading day) horizon. See the script's closing methodology note for
the GBM assumption caveat (constant drift/volatility — a simplification vs.
real market regime shifts).

## B4 — Markowitz Efficient Frontier
Selects the top 5 funds by AUM, computes expected return/covariance from
historical daily returns, and simulates random portfolio weightings to trace
the efficient frontier, identifying the max-Sharpe and min-volatility
portfolios.

## B5 — Not Attempted
Noted honestly rather than left unexplained:
- **B5 (automated email report)**: requires SMTP credentials/a mail-sending
  service this environment doesn't have configured; the report *content*
  (HTML template + weekly summary logic) could be built on request, with the
  actual send step left for you to wire to your own mail provider.

Happy to build it on request.
