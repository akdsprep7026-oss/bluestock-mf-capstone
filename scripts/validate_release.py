"""Validate the saved capstone snapshot without changing datasets or report files."""
from __future__ import annotations

import argparse
import ast
import hashlib
import numpy as np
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
    with sqlite3.connect((ROOT / "data/db/bluestock_mf.db").as_uri() + "?mode=ro", uri=True) as db:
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
    observed = nav.loc[nav.is_forward_filled.eq(0)].copy()
    observed["date"] = pd.to_datetime(observed["date"])
    sc = score.set_index("amfi_code")
    tail = pd.read_csv(DATA / "var_cvar_report.csv").set_index("amfi_code")
    regressions = pd.read_csv(DATA / "alpha_beta.csv").set_index("amfi_code")
    benchmark = pd.read_csv(DATA / "10_benchmark_indices.csv", parse_dates=["date"])
    benchmark = benchmark[benchmark.index_name.eq("NIFTY100")][["date", "close_value"]]
    risk_free = (1.065 ** (1 / 252)) - 1
    for code, g in observed.groupby("amfi_code"):
        g = g.sort_values("date")
        for years in (1, 3):
            start = g[g.date.le(g.date.iloc[-1] - pd.DateOffset(years=years))].iloc[-1]
            n = g.date.gt(start.date).sum()
            expected = 100 * ((g.nav.iloc[-1] / start.nav) ** (252 / n) - 1)
            if not np.isclose(sc.loc[code, f"cagr_{years}yr_pct"], expected, atol=1e-7):
                raise ValueError(f"CAGR trading-day check failed: {code}, {years}Y")
        r = g.nav.pct_change(fill_method=None).dropna()
        sharpe = (r.mean() - risk_free) / r.std(ddof=1) * np.sqrt(252)
        q = r.quantile(.05)
        cvar = r[r <= q].mean()
        matched = g.merge(benchmark, on="date", validate="one_to_one").sort_values("date")
        pairs = matched[["nav","close_value"]].pct_change(fill_method=None).dropna()
        beta, alpha = np.polyfit(pairs.close_value, pairs.nav, 1)
        if not (np.isclose(sc.loc[code, "sharpe_ratio"], sharpe) and
                np.isclose(tail.loc[code, "var_95_loss_pct"], -q * 100) and
                np.isclose(tail.loc[code, "cvar_95_loss_pct"], -cvar * 100) and
                np.isclose(regressions.loc[code, "beta"], beta) and
                np.isclose(regressions.loc[code, "alpha_annualised_pct"], alpha * 252 * 100)):
            raise ValueError(f"Financial metric reconciliation failed: {code}")
    ensure(True, "Independent trading-day CAGR, Sharpe, alpha/beta, VaR and CVaR for all 40 schemes")
    for filename, count in [("alpha_beta.csv", 40), ("var_cvar_report.csv", 40),
                            ("sector_hhi_report.csv", 34), ("sip_continuity_report.csv", 1362)]:
        ensure(len(pd.read_csv(DATA / filename)) == count, f"{filename}: {count} rows")
    for name in ["01_data_ingestion", "02_data_cleaning", "03_eda_analysis", "04_performance_analytics", "05_advanced_analytics"]:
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
    with ZipFile(ROOT / "dashboard/bluestock_mf.pbix") as archive:
        ensure(archive.testzip() is None, "PBIX package integrity (not live rendering)")
        prefix = "Report/definition/pages/"
        names = [n for n in archive.namelist() if n.startswith(prefix) and n.endswith("/page.json")]
        ensure(len(names) == 5, "Four report pages plus hidden detail page")
        for name in names:
            page = json.loads(archive.read(name).decode("utf-8-sig"))
            page_prefix = name.rsplit("/", 1)[0] + "/visuals/"
            visuals = [json.loads(archive.read(n).decode("utf-8-sig")) for n in archive.namelist()
                       if n.startswith(page_prefix) and n.endswith("/visual.json")]
            slicers = sum(v.get("visual", {}).get("visualType") == "slicer" for v in visuals)
            ensure(slicers >= 2, f"{page['displayName']}: {slicers} slicers in final PBIX")
    with ZipFile(ROOT / "reports/Presentation.pptx") as archive:
        slides = [n for n in archive.namelist() if n.startswith("ppt/slides/slide")
                  and n.endswith(".xml") and "/" not in n.removeprefix("ppt/slides/")]
        ensure(archive.testzip() is None and len(slides) == 12, "PPTX package: 12 slides")
    for path in [ROOT / "run_pipeline.py", *sorted((ROOT / "scripts").glob("*.py"))]:
        ast.parse(path.read_text(encoding="utf-8-sig"))
    ensure(True, "All Python modules parse successfully")
    ensure((ROOT / "README.md").is_file() and (ROOT / "data_dictionary.md").is_file(),
           "README and data dictionary present")


def check_export_manifest():
    """Verify that final report/deck and dashboard assets have not changed since finalisation."""
    manifest = json.loads((ROOT / "reports/release_manifest.json").read_text(encoding="utf-8"))
    for name, checksum in manifest["sha256"].items():
        ensure(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == checksum,
               f"Release file verified: {name}")

def main() -> None:
    """Run the static, database and data validation suite."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline-only", action="store_true")
    args = parser.parse_args()
    check_database()
    check_analytics()
    if args.offline_only:
        print("\nOFFLINE CHECKS PASSED. Finish Desktop exports before the final release check.")
    else:
        check_documents()
        check_export_manifest()
        print("\nRELEASE CHECKS PASSED. Live interactions must also be tested by the repository owner.")


if __name__ == "__main__":
    main()
