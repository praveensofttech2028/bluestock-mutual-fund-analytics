"""
Day 1: Fetch Live NAV from mfapi.in
Fetches NAV history for HDFC Top 100 Direct (per assignment) plus 5 key schemes,
parses the JSON response, and saves each as a raw CSV in data/raw/live_nav/.

NOTE: This script requires internet access to run (mfapi.in is a live public API).
See reports/live_nav_data_quality_note.md for an important finding about scheme
code mismatches discovered while validating this against the live API.

Run from the project root:
    python live_nav_fetch.py
"""

import requests
import pandas as pd
import os
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "data", "raw", "live_nav")
os.makedirs(OUT_DIR, exist_ok=True)

# Scheme codes as given in the assignment brief
SCHEMES = {
    125497: "HDFC_Top_100_Direct",   # per assignment; live API resolves this to a different fund - see data quality note
    119551: "SBI_Bluechip",           # per assignment; live API resolves this to a different fund - see data quality note
    120503: "ICICI_Bluechip",         # per assignment; live API resolves this to a different fund - see data quality note
    118632: "Nippon_Large_Cap",
    119092: "Axis_Bluechip",
    120841: "Kotak_Bluechip",
}

BASE_URL = "https://api.mfapi.in/mf/{code}"


def fetch_scheme_nav(scheme_code: int) -> dict:
    """Fetch full NAV history for one scheme code from mfapi.in."""
    url = BASE_URL.format(code=scheme_code)
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    return resp.json()


def main():
    summary_rows = []

    for code, label in SCHEMES.items():
        print(f"Fetching scheme {code} ({label})...")
        try:
            payload = fetch_scheme_nav(code)
        except Exception as e:
            print(f"  FAILED: {e}")
            continue

        meta = payload.get("meta", {})
        data = payload.get("data", [])

        df = pd.DataFrame(data)
        if not df.empty:
            df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
            df["nav"] = df["nav"].astype(float)
            df = df.sort_values("date").reset_index(drop=True)

        out_path = os.path.join(OUT_DIR, f"{code}_{label}.csv")
        df.to_csv(out_path, index=False)

        actual_name = meta.get("scheme_name", "UNKNOWN")
        actual_house = meta.get("fund_house", "UNKNOWN")
        print(f"  Live API scheme_name: {actual_name} ({actual_house})")
        print(f"  Rows fetched: {len(df)}  ->  saved to {out_path}")

        summary_rows.append({
            "scheme_code": code,
            "assignment_label": label.replace("_", " "),
            "live_api_scheme_name": actual_name,
            "live_api_fund_house": actual_house,
            "matches_assignment_label": label.replace("_", " ").lower() in actual_name.lower(),
            "rows_fetched": len(df),
        })

        time.sleep(0.5)  # be polite to the free public API

    summary_df = pd.DataFrame(summary_rows)
    summary_path = os.path.join(OUT_DIR, "_fetch_summary.csv")
    summary_df.to_csv(summary_path, index=False)
    print(f"\nFetch summary saved to {summary_path}")
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    main()
