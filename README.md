# Bluestock Mutual Fund Analytics Capstone

**Ayushkumar Upadhyay | Data Analyst Intern, Bluestock Fintech | Rubric-aligned release v1.0.1**

An end-to-end educational mutual fund analytics project: automated offline ETL, SQLite, performance and risk analysis, investor segmentation and interactive Power BI reporting. All figures refer to the supplied datasets, not independently verified market data or personal investment advice.

## Dataset scope

- 10 source files, 40 schemes, 10 AMCs, 46,000 observed NAV records (January 2022–May 2026), 32,778 synthetic transactions.
- 64,320 calendar NAV rows, including 18,320 explicitly flagged forward fills. Only observed NAVs are used for return and risk calculations (45,960 valid daily returns).
- 11 SQLite tables, 10 analytical SQL queries, 5 executed notebooks, 17 EDA charts.
- 4 visible dashboard pages and a hidden NAV drill-through page. Every page has at least two native dropdown filters in the aligned editable project.
- Brief industry totals: INR 81 lakh crore AUM and 1,908 schemes. Supplied ten-AMC coverage: INR 62.74 lakh crore and 1,522 schemes. These scopes must not be confused.

## Project structure and evaluation mapping

| ID | Weight | Deliverable |
|---|---:|---|
| D1 | 15% | `scripts/etl_pipeline.py`, `scripts/data_ingestion.py`, `notebooks/01_data_ingestion.ipynb` |
| D2 | 10% | `data/db/bluestock_mf.db` (local), `sql/schema.sql`, `sql/queries.sql`, `notebooks/02_data_cleaning.ipynb` |
| D3 | 15% | `notebooks/03_eda_analysis.ipynb`, `reports/eda_charts/` |
| D4 | 15% | `scripts/compute_metrics.py`, `notebooks/04_performance_analytics.ipynb`, `data/processed/fund_scorecard.csv`, `alpha_beta.csv`, `daily_returns.csv` |
| D5 | 20% | `dashboard/bluestock_mf.pbix`, `Dashboard.pdf`, `screenshots/`, `mf_dashboard.pbip` |
| D6 | 10% | `notebooks/05_advanced_analytics.ipynb`, `var_cvar_report.csv`, `scripts/recommender.py`, risk and cohort outputs |
| D7 | 15% | `reports/Final_Report.pdf`, `reports/Presentation.pptx`, this README and `reports/Day7_Self_Review.md` |

The SQLite database and journal files are deliberately ignored by Git. The database is recreated from the supplied CSVs and SQL schema; submit the local database separately if requested.

```text
data/
  raw/          Original supplied CSVs
  processed/    Cleaned datasets and generated analytics
  db/           Local SQLite database (gitignored)
notebooks/      Five numbered executed notebooks
scripts/        ETL, metric computation, model preparation and validation
sql/            Schema and analytical queries
dashboard/      PBIX, editable PBIP, model, data and four exports
reports/        Final report, slides, findings and validation
run_pipeline.py Master offline workflow
```

## Reproduce locally

Run from the repository root on Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m ipykernel install --user --name bluestock --display-name "Python (Bluestock)"
.\.venv\Scripts\python.exe run_pipeline.py
```

Alternatively use an existing Python with the listed requirements and a registered Jupyter kernel. The master workflow ingests, validates, cleans, creates the SQLite database, runs SQL, executes the five notebooks and prepares dashboard CSVs. It stops on failure and writes `reports/pipeline_run.log`. To run only ETL, use `python scripts/etl_pipeline.py`. To regenerate performance metrics only, use `python scripts/compute_metrics.py --kernel bluestock`. To screen funds by risk grade, use `python scripts/recommender.py Moderate`.

The default pipeline does not request internet data and does not overwrite saved Power BI or presentation artifacts. `scripts/live_nav_fetch.py` is optional and quarantines external candidates until scheme identity and plan are verified. This is not a scheduled live feed.

## Methodology

- NAV calendar gaps are forward-filled within each fund and explicitly flagged. Financial calculations exclude these imputed dates.
- CAGR = (ending NAV / start NAV) ** (252 / observed trading intervals) - 1. The start NAV is the last observation at or before the requested anniversary; the denominator counts intervals after that start. There is insufficient history for five-year CAGR; the separately reported source return is not a calculated CAGR.
- Daily Sharpe uses the daily equivalent of the assignment's 6.5% annual risk-free proxy; annualisation is sqrt(252). Sortino uses negative-day standard deviation; rolling 90-day Sharpe uses the zero-rate formula specified by Day 5.
- Alpha and beta use OLS on aligned NIFTY100 daily returns; alpha is annualised by 252. Historical 95% VaR is the 5th percentile; CVaR is its tail mean. Loss magnitudes are shown with the opposite sign.
- The scorecard applies assignment weights 30/25/20/15/10 to return, Sharpe, alpha, inverse expense and drawdown ranks. Scope and units are documented in `data_dictionary.md`.

## Power BI Desktop (Windows)

1. Open `dashboard/bluestock_mf.pbix` for the final imported data. To edit the source-controlled project, open `dashboard/mf_dashboard.pbip`.
2. On a new machine, close Power BI, run `python scripts/align_powerbi_project.py` to resolve the eleven CSV paths against this checkout and ensure the aligned native visual definitions. Open the PBIP and refresh. If using the PBIX directly, change sources via Power Query to the local `dashboard/data` folder.
3. Review Industry Overview (year and AMC), Fund Performance (AMC/category/plan/scheme), Investor Analytics (state/age/tier), SIP & Market Trends (year/month), and NAV Detail (year/month; drill-through by AMFI code). Brief industry totals are fixed; the AMC slicer filters covered AUM only. FY25 ranking is fixed to April 2024–March 2025.
4. Confirm computed CAGR/volatility in the risk-return visual, actual Top 5 FY25 categories, labelled secondary Nifty axis, dropdown behavior, tooltips and drill-through. Clear slicers; save PBIX as `dashboard/bluestock_mf.pbix`. Export the four visible pages to `dashboard/Dashboard.pdf`.
5. Run `python scripts/finalize_release.py --desktop-reviewed` **only after the Desktop review**. It checks the PBIX page/filter definitions and PDF, exports PNGs, regenerates the 18-page report, refreshes the 12-slide deck and writes validation hashes. Inspect all exports. Run `python run_pipeline.py --validate-only` for final validation.

The source model uses local paths because Power BI imports CSV files from the filesystem; the Python configurator derives them from the repository root. No personal machine path is required in the code. Do not run the draft `build_powerbi_report.py` over a polished project; it rebuilds the visuals. Public cloud publication and bonus challenges are optional and excluded from this baseline.

## Data sources

| Dataset | Grain / purpose | Rows |
|---|---|---:|
| Fund master | scheme / plan | 40 |
| NAV history | observed scheme / date | 46,000 |
| AMC AUM | AMC / reporting date | 90 |
| Monthly SIP | month | 48 |
| Category flow | category / month | 144 |
| Industry folios | available reporting month | 21 |
| Performance | scheme snapshot, reported metrics | 40 |
| Investor transactions | transaction, synthetic demographics | 32,778 |
| Portfolio holdings | scheme / security / date | 322 |
| Benchmarks | index / observed date | 8,050 |

Source: Bluestock starter datasets and capstone brief. Original NAV/benchmark paths may be simulated; transactions are synthetic. See the data dictionary and daily validation reports for definitions and provenance.

## Final review

- [Final report](reports/Final_Report.pdf) (18 pages)
- [Presentation](reports/Presentation.pptx) (12 slides)
- [Dashboard PDF](dashboard/Dashboard.pdf) (4 pages)
- [Self-review checklist](reports/Day7_Self_Review.md)
- [Release validation](reports/final_validation.txt)

Historical rankings, risk metrics and SIP continuity flags are educational diagnostics. Five-year history, independently verified live market values and real investor churn are outside the available evidence.
