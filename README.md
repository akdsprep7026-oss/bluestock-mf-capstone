# Bluestock Mutual Fund Analytics Capstone

**Author:** Ayushkumar Upadhyay | Data Analyst Intern, Bluestock Fintech  
**Release:** v1.0 candidate | December 2026

An end-to-end mutual fund analytics project combining reproducible offline ETL, SQLite, Python analytics, investor segmentation, risk measurement and an interactive Power BI Desktop report. All analytical findings refer to the supplied educational datasets; the rankings are not investment advice.

## Scope and results

- 10 supplied datasets, 40 schemes, 10 fund houses, 46,000 observed NAV rows (Jan 2022–May 2026), 32,778 synthetic transactions.
- 64,320 cleaned NAV calendar rows including 18,320 flagged forward fills; observed-only financial analytics (45,960 valid daily returns).
- 11 SQLite tables, 10 analytical SQL queries; 3 executed notebooks; 17 EDA charts; 40 risk/scorecard rows; 34 equity sector concentration rows.
- 4 main Power BI pages and a hidden drill-through detail page. Day 6 configured 11 model tables, 12 relationships and 22 measures.
- Capstone brief industry KPIs: INR 81 lakh crore AUM, 1,908 schemes. Covered ten-AMC dataset: INR 62.74 lakh crore, 1,522 schemes. These are distinct scopes.

## Project layout

| Path | Contents |
|---|---|
| `data/raw/` | Ten untouched source CSVs; filenames may have upload prefixes |
| `data/processed/` | Ten cleaned CSVs and eight analytics CSVs |
| `data/quarantine/` | Optional unverified API candidates (ignored by Git) |
| `scripts/` | ETL, validation, notebook, dashboard and screening scripts |
| `notebooks/` | Executed Performance, EDA and Advanced Analytics notebooks |
| `sql/` | SQLite schema and ten analytical queries |
| `bluestock_mf.db` | SQLite deliverable |
| `dashboard/` | Power BI model, PBIX/PBIP, four-page PDF and PNGs |
| `reports/` | Findings, audit logs, chart PNGs, final report and slides |
| `data_dictionary.md` | Column definitions, units and source mapping |
| `run_pipeline.py` | Master execution entrypoint |

## Setup and run

From the repository root, in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name bluestock --display-name "Python (Bluestock)"
.\.venv\Scripts\python.exe run_pipeline.py --validate-only
.\.venv\Scripts\python.exe run_pipeline.py
```

Or use an existing Python installation with all requirements. `--kernel` accepts another registered kernel. The master script runs the offline source inspection, cleaning, SQLite load, query tests, performance/EDA/risk notebook execution, and dashboard CSV preparation. It stops on failure and writes `reports/pipeline_run.log`. Validate-only reads the existing files and runs SQLite queries without modifying artifacts. It does not prove a fresh pipeline execution.

No API calls occur in the default pipeline. API identity discrepancies are recorded in `reports/api_validation_notes.txt`. The optional `scripts/live_nav_fetch.py` writes candidates to quarantine only; verify official scheme codes and plans before any future integration.

Individual steps: `python scripts/clean_day2_data.py`, `python scripts/load_day2_database.py`, `python scripts/test_day2_queries.py`. Open notebooks with `python -m jupyter lab`; run historical screening with `python scripts/recommender.py Moderate`.

## Power BI dashboard

1. Open `dashboard/bluestock_mf_dashboard.pbix` in Power BI Desktop on Windows. It contains the imported snapshot. No cloud login is needed for local viewing.
2. Inspect Industry Overview, Fund Performance, Investor Analytics and SIP & Market Trends. Select a scheme and use the table's drill-through to NAV Detail. Check filters and hover tooltips.
3. To refresh after cloning elsewhere, use Power Query **Data source settings / Change Source** or edit each CSV source path to the current local `dashboard/data` folder. The saved model uses the original Windows absolute paths. Refresh and confirm row counts.
4. The `mf_dashboard.pbip` project contains editable report/model definitions. `python scripts/prepare_dashboard_data.py` regenerates its CSV inputs; `python run_pipeline.py --rebuild-powerbi-model` also regenerates the TMDL for manual application. Do not rerun `build_powerbi_report.py` over the polished project unless deliberately rebuilding and backing up the visuals.
5. Export the visible four pages via File > Export > PDF as `dashboard/Dashboard.pdf`, then `python scripts/export_dashboard_pages.py`. The hidden drill-through page is not part of that PDF. The supplied Investor Analytics export shows Delhi selected; reset to All and re-export for an unfiltered version if needed. The dashboard's market combo chart uses separate measures; enable and label its secondary Y-axis if it is not already configured.
6. Public cloud deployment is optional and not performed. Do not publish without confirming rights to share the datasets.

## Data sources

| Dataset | Grain / purpose | Source rows |
|---|---|---:|
| Fund master | scheme / plan | 40 |
| NAV history | scheme / trading day | 46,000 |
| AMC AUM | AMC / reporting date | 90 |
| Monthly SIP | month | 48 |
| Category inflow | category / month | 144 |
| Industry folios | available reporting month | 21 |
| Scheme performance | scheme snapshot | 40 |
| Investor transactions | recorded transaction | 32,778 |
| Portfolio holdings | scheme / security / portfolio date | 322 |
| Benchmark indices | index / observed date | 8,050 |

Source: Bluestock capstone starter datasets and brief; original NAV paths are partly simulated and transactions are synthetic. Refer to the data dictionary for column-level provenance. Data is not an independently verified live market series. Five-year NAV-based CAGR is unavailable because history spans less than five years. Source-reported five-year returns are separately retained. Observed returns exclude forward-filled weekends; metrics use 252 trading days and the assignment's 6.5% annual risk-free proxy (rolling 90-day Sharpe uses zero rate as specified).

## Final artifacts and review

- [Final report](reports/Final_Report.pdf) (18 pages)
- [12-slide presentation](reports/Bluestock_MF_Presentation.pptx)
- [Dashboard PDF](dashboard/Dashboard.pdf)
- [Self-review checklist](reports/Day7_Self_Review.md)
- [Release validation output](reports/final_validation.txt)

Before tagging, run the full pipeline locally, confirm it completes, open/report-refresh the PBIX, check all filters and drill-through, and inspect PDF/PNG exports. The ranking, historical risk, and synthetic SIP continuity flags are educational diagnostics and must not be interpreted as personal investment advice or real-world churn estimates.
