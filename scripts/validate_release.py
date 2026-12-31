"""Validate the saved capstone snapshot without changing datasets or report files."""
from __future__ import annotations

import ast
import json
import sqlite3
from pathlib import Path
from zipfile import ZipFile
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
COUNTS = {
    "01_fund_master.csv": ("dim_fund", 40),
    "02_nav_history.csv": ("fact_nav", 64320),
    "03_aum_by_fund_house.csv": ("fact_aum", 90),
    "04_monthly_sip_inflows.csv": ("aux_monthly_sip_inflows", 48),
    "05_category_inflows.csv": ("aux_category_inflows", 144),
    "06_industry_folio_count.csv": ("aux_industry_folio_count", 21),
    "07_scheme_performance.csv": ("fact_performance", 40),
    "08_investor_transactions.csv": ("fact_transactions", 32778),
    "09_portfolio_holdings.csv": ("aux_portfolio_holdings", 322),
    "10_benchmark_indices.csv": ("aux_benchmark_indices", 8050),
}


def ensure(condition, label: str) -> None:
    """Raise an actionable failure rather than rely on optimizable assertions."""
    if not condition:
        raise ValueError(label)
    print(f"[PASS] {label}")


def check_database() -> None:
    """Check CSV counts, database integrity, referential integrity and every SQL query."""
    with sqlite3.connect((ROOT / "bluestock_mf.db").as_uri() + "?mode=ro", uri=True) as db:
        ensure(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "SQLite integrity")
        ensure(not db.execute("PRAGMA foreign_key_check").fetchall(), "SQLite foreign keys")
        ensure(db.execute("SELECT COUNT(*) FROM dim_date").fetchone()[0] == 1608,
               "Calendar dimension: 1,608 dates")
        for csv_name, (table, expected) in COUNTS.items():
            matches = list((ROOT / "data/raw").glob(f"*{csv_name}"))
            ensure(len(matches) == 1, f"Source located: {csv_name}")
            source_count = len(pd.read_csv(matches[0]))
            cleaned_count = len(pd.read_csv(DATA / csv_name))
            db_count = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            ensure(cleaned_count == db_count == expected and
                   source_count == (46000 if table == "fact_nav" else expected),
                   f"{table}: source {source_count:,}; cleaned and DB {expected:,}")
        statements, buffer = [], ""
        for line in (ROOT / "sql/queries.sql").read_text(encoding="utf-8-sig").splitlines():
            buffer += line + "\n"
            if sqlite3.complete_statement(buffer):
                statements.append(buffer.strip())
                buffer = ""
        ensure(len(statements) == 10 and not buffer.strip(), "Ten complete analytical queries")
        for i, query in enumerate(statements, 1):
            rows = db.execute(query).fetchall()
            ensure(bool(rows), f"SQL query {i}: {len(rows):,} rows")


def check_analytics() -> None:
    """Validate key financial outputs against the documented dataset scope."""
    nav = pd.read_csv(DATA / "02_nav_history.csv")
    ensure(nav.nav.gt(0).all() and not nav.duplicated(["amfi_code", "date"]).any()
           and nav.is_forward_filled.eq(1).sum() == 18320, "NAV validity and imputation count")
    daily = pd.read_csv(DATA / "daily_returns.csv")
    ensure(daily.daily_return.notna().sum() == 45960 and daily.amfi_code.nunique() == 40,
           "45,960 valid daily returns for 40 schemes")
    score = pd.read_csv(DATA / "fund_scorecard.csv")
    ensure(len(score) == score.amfi_code.nunique() == 40 and
           score.fund_score.between(0, 100).all() and
           score[["cagr_1yr_pct", "cagr_3yr_pct"]].notna().all().all() and
           score.cagr_5yr_pct.isna().all(), "Scorecard and CAGR coverage")
    for filename, count in [("alpha_beta.csv", 40), ("var_cvar_report.csv", 40),
                            ("sector_hhi_report.csv", 34), ("sip_continuity_report.csv", 1362)]:
        ensure(len(pd.read_csv(DATA / filename)) == count, f"{filename}: {count} rows")
    for name in ["Performance_Analytics", "EDA_Analysis", "Advanced_Analytics"]:
        nb = json.loads((ROOT / "notebooks" / f"{name}.ipynb").read_text(encoding="utf-8-sig"))
        cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
        ensure(bool(cells) and all(c.get("execution_count") is not None and
               not any(o["output_type"] == "error" for o in c.get("outputs", [])) for c in cells),
               f"{name}: saved executed cells, no error outputs")
    ensure(len(list((ROOT / "reports/eda_charts").glob("*.png"))) >= 15, "At least 15 EDA charts")
    ensure((ROOT / "reports/benchmark_comparison.png").is_file()
           and (ROOT / "reports/rolling_sharpe_chart.png").is_file(), "Benchmark and rolling Sharpe charts")


def check_documents() -> None:
    """Check saved document structure; Power BI Desktop interaction remains a manual test."""
    ensure(len(list((ROOT / "dashboard/data").glob("*.csv"))) == 11, "11 dashboard import CSVs")
    for name, expected in [("dashboard/Dashboard.pdf", (4, 4)), ("reports/Final_Report.pdf", (15, 20))]:
        with pymupdf.open(ROOT / name) as doc:
            ensure(expected[0] <= len(doc) <= expected[1], f"{name}: {len(doc)} pages")
    ensure(len(list((ROOT / "dashboard/screenshots").glob("*.png"))) == 4, "Four dashboard PNGs")
    with ZipFile(ROOT / "dashboard/bluestock_mf_dashboard.pbix") as archive:
        ensure(archive.testzip() is None, "PBIX package integrity (not live rendering)")
    with ZipFile(ROOT / "reports/Bluestock_MF_Presentation.pptx") as archive:
        slides = [n for n in archive.namelist() if n.startswith("ppt/slides/slide")
                  and n.endswith(".xml") and "/" not in n.removeprefix("ppt/slides/")]
        ensure(archive.testzip() is None and len(slides) == 12, "PPTX package: 12 slides")
    for path in [ROOT / "run_pipeline.py", *sorted((ROOT / "scripts").glob("*.py"))]:
        ast.parse(path.read_text(encoding="utf-8-sig"))
    ensure(True, "All Python modules parse successfully")
    ensure((ROOT / "README.md").is_file() and (ROOT / "data_dictionary.md").is_file(),
           "README and data dictionary present")


def main() -> None:
    """Run the static, database and data validation suite."""
    check_database()
    check_analytics()
    check_documents()
    print("\nRELEASE CHECKS PASSED. Power BI live interactions and fresh end-to-end execution are separate checks.")


if __name__ == "__main__":
    main()
