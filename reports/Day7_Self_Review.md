# Day 7 — Release self-review

**Author:** Ayushkumar Upadhyay | Bluestock Fintech Data Analyst Intern  
**Release candidate:** v1.0, 31 December 2026

## Eight objectives

| Objective | Status | Evidence / qualification |
|---|---|---|
| O1. Automated ETL | Complete with source limitation | Ten supplied CSVs, source audit, cleaning script, master pipeline. API candidates quarantined because scheme identity or plan mismatches; no verified live integration. |
| O2. SQL database design | Complete | 11 tables, schema, SQLAlchemy loader, row-count reconciliation, FK/integrity checks and 10 tested queries. |
| O3. Exploratory data analysis | Complete | EDA notebook, 17 PNG charts, 10 documented findings. |
| O4. Fund performance and metrics | Complete within available history | 40 scorecards, 45,960 valid daily returns, 1Y/3Y CAGR, Sharpe, Sortino, alpha/beta and drawdown; no computed 5Y CAGR because NAV history is shorter than 5 years. |
| O5. Interactive BI dashboard | Delivered; desktop acceptance check pending | PBIX/PBIP, 4 main pages, hidden NAV detail, four PDF/PNG exports. Retest dropdowns, tooltip, drill-through and data refresh; verify separate combo-chart Y-axis. Investor PNG shows Delhi selected. |
| O6. Investor analysis | Complete | 32,778 synthetic transactions; demographics, geography, cohorts, SIP gaps and historical screening. |
| O7. Benchmark comparison | Complete | Top-five normalized comparison vs NIFTY50/NIFTY100, OLS against NIFTY100, tracking error; supplied series may be simulated. |
| O8. Document and present | Complete; final Git release pending | Final report (18 pages), 12-slide PowerPoint, updated README, data dictionary, scripts and release validation. |

## Seven deliverable groups (capstone rubric)

| Group | Weight | Evidence |
|---|---:|---|
| D1 ETL | 15% | scripts/data_ingestion.py, scripts/clean_day2_data.py, ten cleaned CSVs |
| D2 Database | 10% | bluestock_mf.db, sql/schema.sql, sql/queries.sql, data_dictionary.md |
| D3 EDA | 15% | notebooks/EDA_Analysis.ipynb and reports/eda_charts/ |
| D4 Fund performance | 15% | notebooks/Performance_Analytics.ipynb, fund_scorecard.csv, alpha_beta.csv, benchmark_comparison.png |
| D5 Dashboard | 20% | dashboard/bluestock_mf_dashboard.pbix, Dashboard.pdf, screenshots/ |
| D6 Advanced analytics | 10% | Advanced_Analytics.ipynb, var_cvar_report.csv, recommender.py, rolling_sharpe_chart.png |
| D7 Final report and slides | 15% | reports/Final_Report.pdf, reports/Bluestock_MF_Presentation.pptx, README.md, run_pipeline.py, this checklist |

## Release verification

- [x] All seven deliverable groups are present in the uploaded project plus Day 7 overlay.
- [x] All ten raw and cleaned CSV counts reconciled to the saved database; NAV expansion documented.
- [x] SQLite integrity, foreign-key checks and ten SQL queries tested.
- [x] Executed notebooks contain no saved error outputs; saved analytics outputs validated.
- [x] Isolated rerun passed ingestion, fund master validation, cleaning, saved-DB SQL queries, dashboard CSV preparation and four PNG exports. Executed the stored code cells of all three notebooks in static mode (no Plotly/Jupyter kernel); all 18 processed CSVs match the submitted snapshot numerically.
- [x] Python scripts parse and have module/function documentation; progress and diagnostic reports retained, redundant messages reduced.
- [x] Report PDF page count 18; PPTX slide count 12; four exported dashboard pages present; PBIX ZIP integrity checked.
- [ ] Run the full master pipeline using the Windows environment with all dependencies and registered kernel. Independent Linux checks used the available dependencies; full SQLAlchemy/Jupyter/Plotly run could not be repeated there.
- [ ] Open PBIX in Power BI Desktop, test all seven dropdowns (four on Fund Performance including scheme, three on Investor Analytics), drill-through, back navigation and tooltips. Confirm secondary axis on SIP/Nifty combo chart; reset State=All if an unfiltered PDF is preferred. Re-export after any changes.
- [ ] Confirm report, deck and dashboard still correspond to final data after any refresh.
- [ ] Commit final changes, create tag v1.0, push main and tag; verify clean tree and remote tag.
- [ ] Optional public dashboard deployment: not performed. Verify permissions before publishing data publicly.

This is an educational analysis of the supplied project snapshot. No personal fund recommendation, live-market verification, or real-world churn estimate is claimed.
