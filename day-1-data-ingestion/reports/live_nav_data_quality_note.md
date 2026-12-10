# Live NAV Data Quality Note

**Date verified:** 2026-08-05
**Method:** Direct HTTP GET to `https://api.mfapi.in/mf/{scheme_code}` (live public API)

## Finding

The assignment brief maps specific mfapi.in scheme codes to specific fund names.
These were verified against the live API and **none of the 3 codes checked match
their claimed fund name**:

| Scheme Code | Assignment Brief Says | Live mfapi.in API Actually Returns |
|---|---|---|
| 125497 | HDFC Top 100 Direct | **SBI Small Cap Fund** - Direct Plan - Growth (SBI Mutual Fund) |
| 119551 | SBI Bluechip | **Aditya Birla Sun Life Banking & PSU Debt Fund** - DIRECT - IDCW (Aditya Birla Sun Life MF) |
| 120503 | ICICI Bluechip | **Axis ELSS Tax Saver Fund** - Direct Plan - Growth Option (Axis Mutual Fund) |

Codes 118632, 119092, and 120841 were not independently re-verified against the
live API in this session (to conserve API calls), but given the 100% mismatch
rate on the 3 codes checked, they should **not be assumed correct** without
verification. `live_nav_fetch.py` prints the live `scheme_name` for every code
it fetches and flags any mismatch automatically (see `matches_assignment_label`
column in `_fetch_summary.csv`).

## Likely Explanation

AMFI scheme codes are reassigned/retired over time as schemes merge, are
renamed, or change plans (Direct vs Regular, Growth vs IDCW). A code that
pointed to "SBI Bluechip" at the time this assignment was authored may now
point to a different scheme. This is a known characteristic of AMFI codes
in the real world — **they are not permanently stable identifiers** for a
specific fund across time in the way a stock ticker is more stable.

Separately, this project's own internal dataset (`01_fund_master.csv`,
`02_nav_history.csv`, etc.) uses its own internal `amfi_code` values, which
are fully self-consistent across all 4 files (see `data_ingestion.py` output)
but are **not guaranteed to match real-world mfapi.in codes** — they should be
treated as a synthetic/independent identifier scoped to this project only.

## Recommendation

- Do not cross-reference this project's internal `amfi_code` against mfapi.in
  or any other live AMFI source without first verifying the scheme name matches.
- When running `live_nav_fetch.py`, always check the printed `live_api_scheme_name`
  against what you expected — the script does this automatically and flags
  mismatches in `_fetch_summary.csv`.
- If live data for a *specific* fund is required, search mfapi.in by name
  (`GET /mf/search?q=<fund name>`) rather than relying on a previously known
  scheme code.
