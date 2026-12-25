"""
Simple Fund Recommender
Input: risk appetite (Low / Moderate / High)
Output: top 3 funds by Sharpe ratio within the matching risk_grade band.

Run standalone for a demo of all 3 risk appetites:
    python recommender.py

Or import and call directly:
    from recommender import recommend
    recommend("Moderate")
"""

import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

# Maps a simple 3-tier risk appetite onto the dataset's 5-tier risk_grade
# (Low / Moderate / Moderately High / High / Very High)
RISK_MAP = {
    "Low": ["Low"],
    "Moderate": ["Moderate", "Moderately High"],
    "High": ["High", "Very High"],
}


def load_data():
    scheme_perf = pd.read_csv(os.path.join(DATA_DIR, "07_scheme_performance.csv"))
    fund_master = pd.read_csv(os.path.join(DATA_DIR, "01_fund_master.csv"))
    merged = scheme_perf.merge(
        fund_master[["amfi_code", "fund_manager", "min_sip_amount"]], on="amfi_code", how="left"
    )
    return merged


def recommend(risk_appetite: str, top_n: int = 3, data: pd.DataFrame = None) -> pd.DataFrame:
    """
    Return the top_n funds by Sharpe ratio within the risk_grade band matching
    the given risk_appetite ("Low", "Moderate", or "High").
    """
    if risk_appetite not in RISK_MAP:
        raise ValueError(f"risk_appetite must be one of {list(RISK_MAP.keys())}, got '{risk_appetite}'")

    if data is None:
        data = load_data()

    grades = RISK_MAP[risk_appetite]
    pool = data[data["risk_grade"].isin(grades)].copy()

    if pool.empty:
        return pool

    result = pool.sort_values("sharpe_ratio", ascending=False).head(top_n)
    return result[["scheme_name", "fund_house", "category", "risk_grade",
                    "sharpe_ratio", "return_3yr_pct", "expense_ratio_pct", "min_sip_amount"]]


def print_recommendation(risk_appetite: str, data: pd.DataFrame = None):
    result = recommend(risk_appetite, data=data)
    print(f"\n{'='*90}")
    print(f"TOP 3 RECOMMENDED FUNDS — Risk Appetite: {risk_appetite}"
          f"  (risk_grade in {RISK_MAP[risk_appetite]})")
    print(f"{'='*90}")
    if result.empty:
        print("No funds found matching this risk profile.")
    else:
        print(result.to_string(index=False))


if __name__ == "__main__":
    data = load_data()
    for appetite in ["Low", "Moderate", "High"]:
        print_recommendation(appetite, data=data)
