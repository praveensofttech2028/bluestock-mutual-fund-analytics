"""
Bluestock MF Capstone — Performance Metrics
=============================================
Standalone, reusable version of the metric calculations from
notebooks/04_performance_analytics.ipynb and 05_advanced_analytics.ipynb.
Computes CAGR, Sharpe, Sortino, Alpha/Beta, Max Drawdown, VaR/CVaR for all
40 schemes and writes the results to CSV.

Run:
    python scripts/compute_metrics.py

Outputs (written to reports/):
    fund_scorecard.csv, alpha_beta.csv, var_cvar_report.csv
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import linregress

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
OUT_DIR = PROJECT_ROOT / "reports"

RF_ANNUAL = 0.065
TRADING_DAYS = 252


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    nav = pd.read_csv(PROCESSED_DIR / "02_nav_history_clean.csv", parse_dates=["date"])
    nav = nav.sort_values(["amfi_code", "date"]).reset_index(drop=True)
    nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()

    bench = pd.read_csv(RAW_DIR / "10_benchmark_indices.csv", parse_dates=["date"])
    fund_master = pd.read_csv(PROCESSED_DIR / "01_fund_master_clean.csv")
    scheme_perf = pd.read_csv(PROCESSED_DIR / "07_scheme_performance_clean.csv")
    return nav, bench, fund_master, scheme_perf


def compute_cagr(fund_nav: pd.DataFrame, years: float, use_full_history: bool = False) -> float:
    """CAGR annualized using trading-day counts (252/n_trading_days), not
    calendar-day span — counting actual NAV observations is more precise
    since NAV only exists on trading days."""
    fund_nav = fund_nav.reset_index(drop=True)
    end_row = fund_nav.iloc[-1]
    if use_full_history:
        start_row = fund_nav.iloc[0]
    else:
        target = end_row["date"] - pd.Timedelta(days=int(years * 365.25))
        sub = fund_nav[fund_nav["date"] <= target]
        if len(sub) == 0:
            return np.nan
        start_row = sub.iloc[-1]

    n_trading_days = len(fund_nav[(fund_nav["date"] >= start_row["date"]) &
                                   (fund_nav["date"] <= end_row["date"])]) - 1
    if n_trading_days <= 0 or start_row["nav"] <= 0:
        return np.nan
    n_years_equiv = n_trading_days / TRADING_DAYS
    return (end_row["nav"] / start_row["nav"]) ** (1 / n_years_equiv) - 1


def compute_sharpe(returns: pd.Series) -> float:
    rf_daily = RF_ANNUAL / TRADING_DAYS
    excess = returns - rf_daily
    return (excess.mean() / returns.std()) * np.sqrt(TRADING_DAYS)


def compute_sortino(returns: pd.Series) -> float:
    rf_daily = RF_ANNUAL / TRADING_DAYS
    excess = returns - rf_daily
    downside = returns[returns < 0]
    downside_std = downside.std()
    if downside_std == 0 or pd.isna(downside_std):
        return np.nan
    return (excess.mean() / downside_std) * np.sqrt(TRADING_DAYS)


def compute_alpha_beta(fund_returns: pd.DataFrame, bench_returns: pd.DataFrame) -> dict:
    merged = fund_returns.merge(bench_returns, on="date", how="inner")
    slope, intercept, r_value, p_value, std_err = linregress(merged["bench_return"], merged["daily_return"])
    return {"beta": slope, "alpha_annual_pct": intercept * TRADING_DAYS * 100,
            "r_squared": r_value ** 2, "p_value": p_value, "n_obs": len(merged)}


def compute_max_drawdown(fund_nav: pd.DataFrame) -> dict:
    fund_nav = fund_nav.copy()
    fund_nav["running_max"] = fund_nav["nav"].cummax()
    fund_nav["drawdown"] = fund_nav["nav"] / fund_nav["running_max"] - 1
    trough_idx = fund_nav["drawdown"].idxmin()
    trough_row = fund_nav.loc[trough_idx]
    peak_row = fund_nav[(fund_nav["nav"] == trough_row["running_max"]) &
                         (fund_nav["date"] <= trough_row["date"])].iloc[-1]
    return {"max_drawdown_pct": trough_row["drawdown"] * 100,
            "peak_date": peak_row["date"].date(), "trough_date": trough_row["date"].date()}


def compute_var_cvar(returns: pd.Series, confidence: float = 0.95) -> dict:
    """Historical VaR: the (1-confidence) percentile of the return distribution.
    CVaR: mean of all returns at or below the VaR threshold (expected shortfall)."""
    returns = returns.dropna()
    var = returns.quantile(1 - confidence)
    cvar = returns[returns <= var].mean()
    return {"var_95_pct": var * 100, "cvar_95_pct": cvar * 100}


def main():
    print("Loading data...")
    nav, bench, fund_master, scheme_perf = load_data()
    schemes = sorted(nav["amfi_code"].unique())
    nifty100 = bench[bench["index_name"] == "NIFTY100"].copy()
    nifty100["bench_return"] = nifty100["close_value"].pct_change()
    nifty100 = nifty100[["date", "bench_return"]].dropna()

    print(f"Computing metrics for {len(schemes)} schemes...")
    cagr_rows, sharpe_rows, sortino_rows, alpha_beta_rows, mdd_rows, var_rows = [], [], [], [], [], []

    for code in schemes:
        fnav = nav[nav["amfi_code"] == code]
        returns = fnav["daily_return"].dropna()

        cagr_rows.append({
            "amfi_code": code,
            "cagr_1yr_pct": compute_cagr(fnav, 1) * 100,
            "cagr_3yr_pct": compute_cagr(fnav, 3) * 100,
            "cagr_5yr_pct": compute_cagr(fnav, 5, use_full_history=True) * 100,
        })
        sharpe_rows.append({"amfi_code": code, "sharpe_ratio": compute_sharpe(returns)})
        sortino_rows.append({"amfi_code": code, "sortino_ratio": compute_sortino(returns)})

        ab = compute_alpha_beta(fnav[["date", "daily_return"]].dropna(), nifty100)
        ab["amfi_code"] = code
        alpha_beta_rows.append(ab)

        mdd = compute_max_drawdown(fnav)
        mdd["amfi_code"] = code
        mdd_rows.append(mdd)

        vc = compute_var_cvar(returns)
        vc["amfi_code"] = code
        var_rows.append(vc)

    cagr_df = pd.DataFrame(cagr_rows)
    sharpe_df = pd.DataFrame(sharpe_rows)
    sortino_df = pd.DataFrame(sortino_rows)
    alpha_beta_df = pd.DataFrame(alpha_beta_rows)
    mdd_df = pd.DataFrame(mdd_rows)
    var_df = pd.DataFrame(var_rows)

    # --- Fund Scorecard (0-100 composite) ---
    scorecard = fund_master[["amfi_code", "scheme_name", "fund_house", "category"]].copy()
    scorecard = scorecard.merge(cagr_df[["amfi_code", "cagr_3yr_pct"]], on="amfi_code")
    scorecard = scorecard.merge(sharpe_df, on="amfi_code")
    scorecard = scorecard.merge(alpha_beta_df[["amfi_code", "alpha_annual_pct", "beta"]], on="amfi_code")
    scorecard = scorecard.merge(mdd_df[["amfi_code", "max_drawdown_pct"]], on="amfi_code")
    scorecard = scorecard.merge(scheme_perf[["amfi_code", "expense_ratio_pct"]], on="amfi_code")

    def pct_rank_0_100(series, ascending_is_better=True):
        ranks = series.rank(ascending=ascending_is_better, method="average")
        return 100 - (ranks - 1) / (len(series) - 1) * 100

    scorecard["score_3yr_return"] = pct_rank_0_100(scorecard["cagr_3yr_pct"], ascending_is_better=False)
    scorecard["score_sharpe"] = pct_rank_0_100(scorecard["sharpe_ratio"], ascending_is_better=False)
    scorecard["score_alpha"] = pct_rank_0_100(scorecard["alpha_annual_pct"], ascending_is_better=False)
    scorecard["score_expense"] = pct_rank_0_100(scorecard["expense_ratio_pct"], ascending_is_better=True)
    scorecard["score_maxdd"] = pct_rank_0_100(scorecard["max_drawdown_pct"], ascending_is_better=False)
    scorecard["fund_score"] = (
        0.30 * scorecard["score_3yr_return"] + 0.25 * scorecard["score_sharpe"] +
        0.20 * scorecard["score_alpha"] + 0.15 * scorecard["score_expense"] + 0.10 * scorecard["score_maxdd"]
    ).round(2)
    scorecard = scorecard.sort_values("fund_score", ascending=False).reset_index(drop=True)
    scorecard.insert(0, "overall_rank", range(1, len(scorecard) + 1))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scorecard.to_csv(OUT_DIR / "fund_scorecard.csv", index=False)

    alpha_beta_out = alpha_beta_df.merge(fund_master[["amfi_code", "scheme_name"]], on="amfi_code")
    alpha_beta_out.to_csv(OUT_DIR / "alpha_beta.csv", index=False)

    var_out = var_df.merge(fund_master[["amfi_code", "scheme_name", "category"]], on="amfi_code")
    var_out = var_out.sort_values("var_95_pct")
    var_out.to_csv(OUT_DIR / "var_cvar_report.csv", index=False)

    print(f"\nSaved: {OUT_DIR / 'fund_scorecard.csv'} ({len(scorecard)} rows)")
    print(f"Saved: {OUT_DIR / 'alpha_beta.csv'} ({len(alpha_beta_out)} rows)")
    print(f"Saved: {OUT_DIR / 'var_cvar_report.csv'} ({len(var_out)} rows)")

    print("\nTop 5 funds by scorecard:")
    print(scorecard[["overall_rank", "scheme_name", "fund_score", "cagr_3yr_pct", "sharpe_ratio"]].head(5).to_string(index=False))

    print("\nWorst 5 funds by VaR(95%) (highest tail risk):")
    print(var_out[["scheme_name", "var_95_pct", "cvar_95_pct"]].head(5).to_string(index=False))


if __name__ == "__main__":
    main()
