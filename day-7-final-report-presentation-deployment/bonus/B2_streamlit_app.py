"""
B2 — Bluestock MF Analytics: Streamlit Dashboard
A fully interactive web-app alternative to the Power BI dashboard (D5),
covering the same 4 pages with real, functional filters.

Run:
    pip install streamlit
    streamlit run bonus/B2_streamlit_app.py

(Run from the project root, or adjust DATA_DIR below if you move this file.)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import streamlit as st

# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DATA_DIR = PROJECT_ROOT / "data" / "processed"

NAVY = "#0B2C4D"
BLUE = "#1B6FC2"
GOLD = "#D9A441"
GREY = "#6B7280"
RED = "#B3261E"

st.set_page_config(page_title="Bluestock MF Analytics", layout="wide", page_icon="📊")


# ---------------------------------------------------------------------------
# Data loading (cached so filters re-run instantly without re-reading CSVs)
# ---------------------------------------------------------------------------
@st.cache_data
def load_data():
    nav = pd.read_csv(DATA_DIR / "02_nav_history_clean.csv", parse_dates=["date"])
    aum = pd.read_csv(DATA_DIR / "03_aum_by_fund_house_clean.csv", parse_dates=["date"])
    sip = pd.read_csv(DATA_DIR / "04_monthly_sip_inflows_clean.csv")
    sip["month"] = pd.to_datetime(sip["month"])
    cat_inflow = pd.read_csv(DATA_DIR / "05_category_inflows_clean.csv")
    cat_inflow["month"] = pd.to_datetime(cat_inflow["month"])
    scheme_perf = pd.read_csv(DATA_DIR / "07_scheme_performance_clean.csv")
    tx = pd.read_csv(DATA_DIR / "08_investor_transactions_clean.csv", parse_dates=["transaction_date"])
    fund_master = pd.read_csv(DATA_DIR / "01_fund_master_clean.csv")
    bench = pd.read_csv(DATA_DIR / "10_benchmark_indices_clean.csv", parse_dates=["date"])
    return nav, aum, sip, cat_inflow, scheme_perf, tx, fund_master, bench


nav, aum, sip, cat_inflow, scheme_perf, tx, fund_master, bench = load_data()
scheme_perf = scheme_perf.merge(fund_master[["amfi_code", "category"]], on="amfi_code",
                                 suffixes=("_sub", ""))  # true Equity/Debt category

# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
st.sidebar.markdown("## 📊 BLUESTOCK")
st.sidebar.caption("Mutual Fund Analytics")
page = st.sidebar.radio("Page", [
    "1. Industry Overview", "2. Fund Performance",
    "3. Investor Analytics", "4. SIP & Market Trends",
])
st.sidebar.markdown("---")
st.sidebar.caption("Streamlit alternative to the Power BI dashboard (B2 bonus). "
                    "Same underlying data as dashboard/Dashboard.pdf.")


def kpi_row(items):
    cols = st.columns(len(items))
    for c, (label, value, sub) in zip(cols, items):
        c.metric(label, value, help=sub)


# ===========================================================================
# PAGE 1 — INDUSTRY OVERVIEW
# ===========================================================================
if page.startswith("1"):
    st.title("Industry Overview")

    # --- Slicers (functional) ---
    c1, c2 = st.columns(2)
    fund_houses = c1.multiselect("Fund House", sorted(aum["fund_house"].unique()),
                                  default=sorted(aum["fund_house"].unique()))
    years = c2.multiselect("Year", sorted(aum["date"].dt.year.unique()),
                            default=sorted(aum["date"].dt.year.unique()))

    f_aum = aum[aum["fund_house"].isin(fund_houses) & aum["date"].dt.year.isin(years)]

    latest_date = f_aum["date"].max()
    total_aum_cr = f_aum[f_aum["date"] == latest_date]["aum_crore"].sum()
    kpi_row([
        ("Total AUM (filtered)", f"₹{total_aum_cr/100000:.2f}L Cr", "Sum across selected fund houses, latest date in selection"),
        ("SIP All-Time High", f"₹{int(sip['sip_inflow_crore'].max()):,} Cr", sip.loc[sip['sip_inflow_crore'].idxmax(), 'month'].strftime("%b %Y")),
        ("Folios (latest)", "26.12 Cr", "Dec 2025"),
        ("Schemes Tracked", f"{fund_master['amfi_code'].nunique()}", f"Across {fund_master['fund_house'].nunique()} AMCs"),
    ])

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Industry AUM Trend")
        trend = f_aum.groupby("date")["aum_crore"].sum() / 100000
        st.line_chart(trend, color=NAVY)
    with col2:
        st.subheader("AUM by AMC (latest snapshot)")
        latest = f_aum[f_aum["date"] == latest_date].set_index("fund_house")["aum_crore"] / 100000
        st.bar_chart(latest.sort_values(), horizontal=True, color=GOLD)

    st.caption("Filters above apply live to both charts and the Total AUM KPI card.")


# ===========================================================================
# PAGE 2 — FUND PERFORMANCE
# ===========================================================================
elif page.startswith("2"):
    st.title("Fund Performance")

    c1, c2, c3 = st.columns(3)
    fh_opt = ["All"] + sorted(scheme_perf["fund_house"].unique())
    cat_opt = ["All"] + sorted(scheme_perf["category"].unique())
    plan_opt = ["All"] + sorted(scheme_perf["plan"].dropna().unique())
    sel_fh = c1.selectbox("Fund House", fh_opt)
    sel_cat = c2.selectbox("Category", cat_opt)
    sel_plan = c3.selectbox("Plan", plan_opt)

    f = scheme_perf.copy()
    if sel_fh != "All":
        f = f[f["fund_house"] == sel_fh]
    if sel_cat != "All":
        f = f[f["category"] == sel_cat]
    if sel_plan != "All":
        f = f[f["plan"] == sel_plan]

    kpi_row([
        ("Funds in selection", f"{len(f)}", "After filters"),
        ("Avg 3Yr Return", f"{f['return_3yr_pct'].mean():.1f}%" if len(f) else "—", ""),
        ("Avg Sharpe", f"{f['sharpe_ratio'].mean():.2f}" if len(f) else "—", ""),
        ("Avg Expense Ratio", f"{f['expense_ratio_pct'].mean():.2f}%" if len(f) else "—", ""),
    ])

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Return vs Risk (bubble = AUM)")
        fig, ax = plt.subplots(figsize=(6, 5))
        for c, color in [("Equity", BLUE), ("Debt", GOLD)]:
            sub = f[f["category"] == c]
            ax.scatter(sub["return_3yr_pct"], sub["std_dev_ann_pct"], s=sub["aum_crore"] / 400,
                       color=color, alpha=0.65, edgecolor="white", label=c)
        ax.set_xlabel("3-Year Return (%)"); ax.set_ylabel("Std Dev (%)")
        ax.legend()
        st.pyplot(fig)
    with col2:
        st.subheader("NAV vs Benchmark (top fund in selection)")
        if len(f):
            top_code = f.sort_values("aum_crore", ascending=False)["amfi_code"].iloc[0]
            fnav = nav[nav["amfi_code"] == top_code]
            n100 = bench[bench["index_name"] == "NIFTY100"]
            fig, ax = plt.subplots(figsize=(6, 5))
            ax.plot(fnav["date"], fnav["nav"] / fnav["nav"].iloc[0] * 100, color=BLUE, label="Fund (indexed)")
            ax.plot(n100["date"], n100["close_value"] / n100["close_value"].iloc[0] * 100, color=GREY, linestyle="--", label="NIFTY100")
            ax.legend()
            st.pyplot(fig)
        else:
            st.info("No funds match the current filters.")

    st.subheader("Fund Scorecard (click any column header to sort)")
    st.dataframe(
        f[["scheme_name", "category", "return_3yr_pct", "sharpe_ratio", "expense_ratio_pct", "risk_grade"]]
        .rename(columns={"scheme_name": "Scheme", "category": "Category", "return_3yr_pct": "3Yr Ret %",
                          "sharpe_ratio": "Sharpe", "expense_ratio_pct": "Exp %", "risk_grade": "Risk"}),
        use_container_width=True, hide_index=True,
    )


# ===========================================================================
# PAGE 3 — INVESTOR ANALYTICS
# ===========================================================================
elif page.startswith("3"):
    st.title("Investor Analytics")

    c1, c2, c3 = st.columns(3)
    states = c1.multiselect("State", sorted(tx["state"].unique()), default=sorted(tx["state"].unique()))
    ages = c2.multiselect("Age Group", sorted(tx["age_group"].unique()), default=sorted(tx["age_group"].unique()))
    tiers = c3.multiselect("City Tier", sorted(tx["city_tier"].unique()), default=sorted(tx["city_tier"].unique()))

    f = tx[tx["state"].isin(states) & tx["age_group"].isin(ages) & tx["city_tier"].isin(tiers)]

    kpi_row([
        ("Investors (filtered)", f"{f['investor_id'].nunique():,}", ""),
        ("Transactions (filtered)", f"{len(f):,}", ""),
        ("Total Amount", f"₹{f['amount_inr'].sum()/1e7:.1f} Cr", ""),
        ("Avg Transaction", f"₹{f['amount_inr'].mean():,.0f}" if len(f) else "—", ""),
    ])

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Transaction Amount by State")
        state_amt = f.groupby("state")["amount_inr"].sum().sort_values() / 1e7
        st.bar_chart(state_amt, horizontal=True, color=BLUE)
    with col2:
        st.subheader("SIP / Lumpsum / Redemption Split")
        type_counts = f["transaction_type"].value_counts()
        fig, ax = plt.subplots(figsize=(5, 5))
        ax.pie(type_counts, labels=type_counts.index, autopct="%1.1f%%",
               colors=[NAVY, BLUE, "#7FB8E8"], wedgeprops=dict(width=0.42))
        st.pyplot(fig)

    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Avg SIP Amount by Age Group")
        sip_f = f[f["transaction_type"] == "SIP"]
        age_avg = sip_f.groupby("age_group")["amount_inr"].mean().sort_index()
        st.bar_chart(age_avg, color=GOLD)
    with col4:
        st.subheader("Monthly Transaction Volume")
        f_month = f.copy()
        f_month["month"] = f_month["transaction_date"].dt.to_period("M").astype(str)
        monthly = f_month.groupby("month").size()
        st.line_chart(monthly, color=NAVY)

    st.caption("All 3 slicers above apply live to every chart and KPI card on this page.")


# ===========================================================================
# PAGE 4 — SIP & MARKET TRENDS
# ===========================================================================
elif page.startswith("4"):
    st.title("SIP & Market Trends")

    categories = st.multiselect("Category", sorted(cat_inflow["category"].unique()),
                                 default=sorted(cat_inflow["category"].unique()))
    fy_option = st.selectbox("Fiscal Year", ["FY25 (Apr24-Mar25)", "All available months"])

    kpi_row([
        ("SIP All-Time High", f"₹{int(sip['sip_inflow_crore'].max()):,} Cr", sip.loc[sip['sip_inflow_crore'].idxmax(), 'month'].strftime("%b %Y")),
        ("Latest YoY Growth", f"{sip.sort_values('month')['yoy_growth_pct'].iloc[-1]:.1f}%", ""),
        ("Categories tracked", f"{cat_inflow['category'].nunique()}", ""),
        ("Selected categories", f"{len(categories)}", ""),
    ])

    st.subheader("SIP Inflow vs NIFTY 50")
    n50 = bench[bench["index_name"] == "NIFTY50"].set_index("date")["close_value"].resample("MS").last()
    n50 = n50[(n50.index >= sip["month"].min()) & (n50.index <= sip["month"].max())]
    fig, ax1 = plt.subplots(figsize=(11, 4.5))
    ax1.bar(sip["month"], sip["sip_inflow_crore"], color=BLUE, width=20)
    ax1.set_ylabel("SIP Inflow (₹Cr)", color=BLUE)
    ax2 = ax1.twinx()
    ax2.plot(n50.index, n50.values, color=RED, linewidth=2)
    ax2.set_ylabel("NIFTY 50", color=RED)
    ax2.grid(False)
    st.pyplot(fig)

    f_cat = cat_inflow[cat_inflow["category"].isin(categories)]
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Category Net Inflow Heatmap")
        pivot = f_cat.pivot_table(index="category", columns="month", values="net_inflow_crore", aggfunc="sum")
        st.dataframe(pivot.style.background_gradient(cmap="Blues", axis=None).format("{:.0f}"),
                     use_container_width=True)
    with col2:
        if fy_option.startswith("FY25"):
            window = f_cat[(f_cat["month"] >= "2024-04-01") & (f_cat["month"] <= "2025-03-31")]
            title = "Top 5 Categories — FY25"
        else:
            window = f_cat
            title = "Top 5 Categories — All Available Months"
        st.subheader(title)
        top5 = window.groupby("category")["net_inflow_crore"].sum().sort_values(ascending=False).head(5)
        st.bar_chart(top5, color=GOLD)

    st.caption("Category slicer applies to the heatmap and Top-5 chart; Fiscal Year selector controls the Top-5 window.")
