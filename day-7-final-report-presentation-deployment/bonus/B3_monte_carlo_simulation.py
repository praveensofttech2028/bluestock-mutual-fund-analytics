"""
B3 — Monte Carlo Simulation: 5-Year NAV Growth Projection with Uncertainty Bands

For each of 5 selected funds (same top-5-by-AUM selection as B4, for
consistency), fits a Geometric Brownian Motion model to historical daily
returns (drift = mean daily return, volatility = std of daily returns),
then runs 2,000 simulated 5-year (1,260 trading day) NAV paths per fund.
Reports the median path plus 10th/90th percentile uncertainty bands.

Run:
    python bonus/B3_monte_carlo_simulation.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
NAV_PATH = PROJECT_ROOT / "data" / "processed" / "02_nav_history_clean.csv"
FUND_MASTER_PATH = PROJECT_ROOT / "data" / "processed" / "01_fund_master_clean.csv"
SCHEME_PERF_PATH = PROJECT_ROOT / "data" / "processed" / "07_scheme_performance_clean.csv"
OUT_DIR = SCRIPT_DIR

N_SIMULATIONS = 2000
N_YEARS = 5
TRADING_DAYS_PER_YEAR = 252
N_STEPS = N_YEARS * TRADING_DAYS_PER_YEAR

np.random.seed(42)  # reproducible simulation

NAVY = "#0B2C4D"
GOLD = "#D9A441"
BLUE = "#1B6FC2"


def load_data():
    nav = pd.read_csv(NAV_PATH, parse_dates=["date"])
    fund_master = pd.read_csv(FUND_MASTER_PATH)
    scheme_perf = pd.read_csv(SCHEME_PERF_PATH)
    return nav, fund_master, scheme_perf


def select_top5_funds(scheme_perf, fund_master):
    top5 = scheme_perf.sort_values("aum_crore", ascending=False).head(5)["amfi_code"].tolist()
    names = fund_master.set_index("amfi_code")["scheme_name"].to_dict()
    return top5, names


def simulate_gbm(s0, mu, sigma, n_steps, n_sims):
    """Simulate n_sims GBM paths of length n_steps, starting at s0.
    daily log-return ~ N(mu - 0.5*sigma^2, sigma^2)."""
    daily_drift = mu - 0.5 * sigma ** 2
    shocks = np.random.normal(daily_drift, sigma, size=(n_sims, n_steps))
    log_paths = np.cumsum(shocks, axis=1)
    paths = s0 * np.exp(log_paths)
    paths = np.hstack([np.full((n_sims, 1), s0), paths])  # prepend starting value
    return paths


def main():
    nav, fund_master, scheme_perf = load_data()
    top5_codes, names = select_top5_funds(scheme_perf, fund_master)

    print(f"Running {N_SIMULATIONS:,} simulations x {N_YEARS} years ({N_STEPS} trading days) "
          f"for {len(top5_codes)} funds...\n")

    summary_rows = []
    fig, axes = plt.subplots(1, len(top5_codes), figsize=(24, 5), sharey=False)

    for i, code in enumerate(top5_codes):
        fnav = nav[nav["amfi_code"] == code].sort_values("date")
        returns = fnav["nav"].pct_change().dropna()
        mu, sigma = returns.mean(), returns.std()
        s0 = fnav["nav"].iloc[-1]

        paths = simulate_gbm(s0, mu, sigma, N_STEPS, N_SIMULATIONS)

        p10 = np.percentile(paths, 10, axis=0)
        p50 = np.percentile(paths, 50, axis=0)
        p90 = np.percentile(paths, 90, axis=0)
        days = np.arange(N_STEPS + 1)

        ax = axes[i]
        ax.fill_between(days, p10, p90, color=BLUE, alpha=0.25, label="10th-90th percentile")
        ax.plot(days, p50, color=NAVY, linewidth=2, label="Median path")
        ax.axhline(s0, color=GOLD, linestyle="--", linewidth=1, label="Current NAV")
        ax.set_title(names[code][:28], fontsize=10)
        ax.set_xlabel("Trading days")
        if i == 0:
            ax.set_ylabel("Projected NAV (Rs)")
            ax.legend(fontsize=8, loc="upper left")

        median_5yr_return = (p50[-1] / s0 - 1) * 100
        p10_5yr_return = (p10[-1] / s0 - 1) * 100
        p90_5yr_return = (p90[-1] / s0 - 1) * 100

        summary_rows.append({
            "amfi_code": code, "scheme_name": names[code],
            "current_nav": round(s0, 2),
            "daily_drift_mu": round(mu, 6), "daily_vol_sigma": round(sigma, 6),
            "median_nav_5yr": round(p50[-1], 2), "median_return_5yr_pct": round(median_5yr_return, 1),
            "p10_return_5yr_pct": round(p10_5yr_return, 1), "p90_return_5yr_pct": round(p90_5yr_return, 1),
        })
        print(f"{names[code][:40]:40s}  median 5yr return: {median_5yr_return:+6.1f}%   "
              f"(10th-90th pct band: {p10_5yr_return:+.1f}% to {p90_5yr_return:+.1f}%)")

    plt.suptitle(f"Monte Carlo NAV Projection — 5 Years, {N_SIMULATIONS:,} Simulations per Fund (GBM)", fontsize=13, y=1.03)
    plt.tight_layout()
    fig.savefig(OUT_DIR / "B3_monte_carlo_projection.png", dpi=150, bbox_inches="tight")
    print(f"\nChart saved: {OUT_DIR / 'B3_monte_carlo_projection.png'}")

    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(OUT_DIR / "B3_monte_carlo_summary.csv", index=False)
    print(f"Summary saved: {OUT_DIR / 'B3_monte_carlo_summary.csv'}")

    print("\nMethodology note: Geometric Brownian Motion assumes constant drift/volatility "
          "and log-normal returns \u2014 a simplification (real NAV paths show volatility "
          "clustering and regime shifts), but is the standard baseline stochastic model "
          "for this kind of projection and gives a defensible uncertainty range rather "
          "than a single-point forecast.")


if __name__ == "__main__":
    main()
