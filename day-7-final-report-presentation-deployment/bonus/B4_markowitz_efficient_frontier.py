"""
B4 — Markowitz Efficient Frontier for 5 selected funds.

Selects the top 5 funds by AUM, computes their expected return / covariance
from historical daily returns, then simulates random portfolio weightings
to trace the efficient frontier and identify the max-Sharpe and
min-volatility portfolios.

Run:
    python bonus/B4_markowitz_efficient_frontier.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUT_DIR = SCRIPT_DIR

TRADING_DAYS = 252
RF_ANNUAL = 0.065
N_PORTFOLIOS = 8000


def main():
    nav = pd.read_csv(PROCESSED_DIR / "02_nav_history_clean.csv", parse_dates=["date"])
    scheme_perf = pd.read_csv(PROCESSED_DIR / "07_scheme_performance_clean.csv")
    fund_master = pd.read_csv(PROCESSED_DIR / "01_fund_master_clean.csv")

    top5_codes = scheme_perf.sort_values("aum_crore", ascending=False).head(5)["amfi_code"].tolist()
    name_map = fund_master.set_index("amfi_code")["scheme_name"].to_dict()
    labels = [name_map[c][:25] for c in top5_codes]

    nav_pivot = nav[nav["amfi_code"].isin(top5_codes)].pivot(index="date", columns="amfi_code", values="nav")
    nav_pivot = nav_pivot[top5_codes]  # preserve order
    returns = nav_pivot.pct_change().dropna()

    mean_returns_annual = returns.mean() * TRADING_DAYS
    cov_annual = returns.cov() * TRADING_DAYS

    print("Selected 5 funds (top 5 by AUM):")
    for c, l in zip(top5_codes, labels):
        print(f"  {l}: expected annual return = {mean_returns_annual[c]*100:.2f}%")

    # ---- Simulate random portfolios ----
    np.random.seed(42)
    n_assets = len(top5_codes)
    results = np.zeros((3, N_PORTFOLIOS))
    weights_record = []

    for i in range(N_PORTFOLIOS):
        w = np.random.random(n_assets)
        w /= w.sum()
        weights_record.append(w)

        port_return = np.dot(w, mean_returns_annual)
        port_vol = np.sqrt(np.dot(w.T, np.dot(cov_annual, w)))
        sharpe = (port_return - RF_ANNUAL) / port_vol

        results[0, i] = port_return
        results[1, i] = port_vol
        results[2, i] = sharpe

    max_sharpe_idx = results[2].argmax()
    min_vol_idx = results[1].argmin()

    max_sharpe_weights = weights_record[max_sharpe_idx]
    min_vol_weights = weights_record[min_vol_idx]

    print(f"\nMax-Sharpe portfolio (Sharpe={results[2, max_sharpe_idx]:.3f}, "
          f"return={results[0, max_sharpe_idx]*100:.2f}%, vol={results[1, max_sharpe_idx]*100:.2f}%):")
    for l, w in zip(labels, max_sharpe_weights):
        print(f"  {l}: {w*100:.1f}%")

    print(f"\nMin-Volatility portfolio (return={results[0, min_vol_idx]*100:.2f}%, "
          f"vol={results[1, min_vol_idx]*100:.2f}%):")
    for l, w in zip(labels, min_vol_weights):
        print(f"  {l}: {w*100:.1f}%")

    # ---- Plot ----
    fig, ax = plt.subplots(figsize=(10, 7))
    sc = ax.scatter(results[1] * 100, results[0] * 100, c=results[2], cmap="viridis", s=6, alpha=0.5)
    plt.colorbar(sc, label="Sharpe Ratio")
    ax.scatter(results[1, max_sharpe_idx] * 100, results[0, max_sharpe_idx] * 100,
               marker="*", color="red", s=400, label="Max Sharpe", edgecolor="black")
    ax.scatter(results[1, min_vol_idx] * 100, results[0, min_vol_idx] * 100,
               marker="*", color="blue", s=400, label="Min Volatility", edgecolor="black")
    ax.set_title(f"Markowitz Efficient Frontier — {N_PORTFOLIOS:,} Simulated Portfolios (5 Funds)")
    ax.set_xlabel("Annualized Volatility (%)")
    ax.set_ylabel("Annualized Expected Return (%)")
    ax.legend()
    plt.tight_layout()
    out_path = OUT_DIR / "B4_efficient_frontier.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    print(f"\nChart saved: {out_path}")

    # ---- Save weights table ----
    result_df = pd.DataFrame({
        "scheme_name": labels,
        "amfi_code": top5_codes,
        "max_sharpe_weight_pct": (max_sharpe_weights * 100).round(2),
        "min_vol_weight_pct": (min_vol_weights * 100).round(2),
    })
    result_df.to_csv(OUT_DIR / "B4_portfolio_weights.csv", index=False)
    print(f"Weights saved: {OUT_DIR / 'B4_portfolio_weights.csv'}")


if __name__ == "__main__":
    main()
