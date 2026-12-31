# Day 7 – Rubric alignment and submission checklist

Release v1.0.1 supersedes v1.0 while preserving the tagged history.

| Objective / rubric group | Evidence |
|---|---|
| D1 (15%) ETL | scripts/etl_pipeline.py, run_pipeline.py, 01_data_ingestion.ipynb |
| D2 (10%) Database | data/db/bluestock_mf.db locally; schema and queries committed; 02_data_cleaning.ipynb |
| D3 (15%) EDA | 03_eda_analysis.ipynb, 17 charts and ten documented findings |
| D4 (15%) Performance | 04_performance_analytics.ipynb, 40 scorecards, daily returns, CAGR, Sharpe, Sortino, OLS and drawdown |
| D5 (20%) BI | Native Power BI PBIX and editable PBIP; four report pages and hidden drill-through |
| D6 (10%) Advanced | 05_advanced_analytics.ipynb, VaR/CVaR, cohort, continuity, rolling Sharpe, HHI and recommender |
| D7 (15%) Communication | 18-page final report, 12-slide presentation, README, data dictionary |

All eight main objective areas (ETL, database, EDA, performance, BI, investor analytics, benchmark comparison, reporting) appear in the deliverables.

## Corrections in this revision

- Trading-day CAGR (252 / observed intervals) replaces calendar-year annualisation; no fabricated five-year value.
- SQLite database under data/db/ and ignored by Git; schema/loader remain reproducible.
- Numbered notebook sequence including ingestion and cleaning, conventional ETL/metrics entrypoints.
- At least two dropdowns on every editable report page including hidden NAV Detail; computed CAGR/volatility used in native risk/return visuals.
- Dashboard and document exports must be recreated from actual Desktop output.
- Distinct industry vs covered-AMC AUM scope and explicit crore vs lakh crore units.
- Python paths derived with pathlib; Power BI source paths regenerated for a local checkout.

## Release gates (perform before submitting)

- [x] Run the complete pipeline and confirm OFFLINE CHECKS PASSED.
- [ ] Confirm the local DB exists; ensure no .db file is tracked by Git.
- [x] Open the regenerated PBIP; refresh; test all dropdowns, tooltips, drill-through and return navigation.
- [x] Check SIP/Nifty left and right axes, FY25 top five, and clear all slicers.
- [x] Save final PBIX and export the four-page PDF; run finalize_release.py --desktop-reviewed.
- [ ] Inspect 18-page report and 12-slide deck visually; confirm final validator and manifest.
- [ ] Commit, tag v1.0.1, push main and tag. Preserve v1.0.
- [ ] Submit the local database separately if requested and provide the final GitHub repository.

Optional bonus challenges and public dashboard deployment are not claimed. External unverified NAV candidates remain quarantined. The datasets are educational and do not represent verified live markets or personal investment advice.
