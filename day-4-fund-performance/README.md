# Day 4 - Fund Performance Analytics

## Project Overview
Analysis of mutual fund performance using historical NAV data, benchmark indices, and scheme-level performance metrics.

## Analysis Performed
- Mutual fund return analysis
- Benchmark comparison
- Risk and return evaluation
- Alpha and beta calculations
- Fund performance scorecard
- Performance visualization

## Technologies Used
- Python
- Pandas
- NumPy
- Matplotlib
- SciPy
- Jupyter Notebook

## Data Sources
Reuses four CSV datasets from Day 1:
- 01_fund_master.csv
- 02_nav_history.csv
- 07_scheme_performance.csv
- 10_benchmark_indices.csv

No duplicate datasets are stored in this folder.

## Project Structure
- Performance_Analytics.ipynb - Main analysis notebook
- alpha_beta.csv - Alpha and beta metrics
- fund_scorecard.csv - Fund performance scorecard
- benchmark_comparison_chart.png - Benchmark visualization
- Fund_Analytics_CheatSheet.pdf - Analytics reference
- requirements.txt - Python dependencies

## Execution
From the repository root:

1. cd day-4-fund-performance
2. pip install -r requirements.txt
3. jupyter notebook Performance_Analytics.ipynb

Run notebook cells in order.
