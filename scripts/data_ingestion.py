"""Bluestock Mutual Fund Analytics - Day 1 dataset ingestion and quality check.

Place all 10 supplied CSV files in <project_root>/data/raw/.
The script accepts both clean filenames (e.g. 01_fund_master.csv) and
uploaded filenames with prefixes (e.g. 1788499983024-...-01_fund_master.csv).
Run from any directory: python scripts/data_ingestion.py
"""
from __future__ import annotations

from pathlib import Path
from datetime import datetime
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORT_DIR = PROJECT_ROOT / "reports"

DATASETS = {
    "01_fund_master.csv": "Fund master",
    "02_nav_history.csv": "NAV history",
    "03_aum_by_fund_house.csv": "AUM by fund house",
    "04_monthly_sip_inflows.csv": "Monthly SIP inflows",
    "05_category_inflows.csv": "Category inflows",
    "06_industry_folio_count.csv": "Industry folio count",
    "07_scheme_performance.csv": "Scheme performance",
    "08_investor_transactions.csv": "Investor transactions",
    "09_portfolio_holdings.csv": "Portfolio holdings",
    "10_benchmark_indices.csv": "Benchmark indices",
}


def locate_dataset(expected_name: str) -> Path | None:
    """Find a CSV by canonical name or by a prefixed uploaded filename."""
    matches = sorted(RAW_DIR.glob(f"*{expected_name}"))
    if len(matches) > 1:
        raise ValueError(f"Ambiguous source: {expected_name} ({len(matches)} matches)")
    return matches[0] if matches else None


def main() -> int:
    """Run the command-line workflow and return its exit status."""
    if not RAW_DIR.exists():
        print(f"ERROR: Folder not found: {RAW_DIR}")
        print("Create data/raw and place the 10 supplied CSV files there.")
        return 1

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    loaded: dict[str, pd.DataFrame] = {}
    report: list[str] = [
        "BLUESTOCK MUTUAL FUND ANALYTICS - DAY 1 INGESTION REPORT",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        f"Input folder: {RAW_DIR}",
        "=" * 72,
    ]

    for filename, description in DATASETS.items():
        path = locate_dataset(filename)
        if path is None:
            report.append(f"MISSING: {filename} ({description})")
            print(f"[MISSING] {filename}")
            continue
        try:
            df = pd.read_csv(path)
            loaded[filename] = df
            null_count = int(df.isna().sum().sum())
            duplicate_count = int(df.duplicated().sum())
            report.extend([
                f"\n{filename} - {description}",
                f"Actual file: {path.name}",
                f"Rows: {len(df):,} | Columns: {len(df.columns)}",
                f"Columns: {', '.join(map(str, df.columns))}",
                f"Missing cells: {null_count:,} | Duplicate rows: {duplicate_count:,}",
                "Data types:",
                df.dtypes.astype(str).to_string(),
                "First 3 rows:",
                df.head(3).to_string(index=False),
            ])
            print(f"[OK] {filename}: {len(df):,} rows x {len(df.columns)} columns; "
                  f"{null_count} missing cells; {duplicate_count} duplicate rows")
        except Exception as exc:  # report the issue and continue with other files
            report.append(f"ERROR reading {path.name}: {type(exc).__name__}: {exc}")
            print(f"[ERROR] {path.name}: {exc}")

    # Cross-file checks specifically required for Day 1.
    fund_name = "01_fund_master.csv"
    nav_name = "02_nav_history.csv"
    if fund_name in loaded and nav_name in loaded:
        funds, nav = loaded[fund_name], loaded[nav_name]
        if "amfi_code" in funds.columns and "amfi_code" in nav.columns:
            fund_codes = set(funds["amfi_code"].dropna().astype(str))
            nav_codes = set(nav["amfi_code"].dropna().astype(str))
            missing_nav = sorted(fund_codes - nav_codes)
            extra_nav = sorted(nav_codes - fund_codes)
            report.extend([
                "\nCROSS-FILE VALIDATION: FUND MASTER VS NAV HISTORY",
                f"Unique fund master codes: {len(fund_codes)}",
                f"Unique NAV codes: {len(nav_codes)}",
                f"Fund codes missing from NAV history: {missing_nav or 'None'}",
                f"NAV codes not present in fund master: {extra_nav or 'None'}",
            ])
            if {"amfi_code", "date"}.issubset(nav.columns):
                dup_keys = int(nav.duplicated(["amfi_code", "date"]).sum())
                report.append(f"Duplicate (amfi_code, date) keys in NAV: {dup_keys}")
            if "nav" in nav.columns:
                nonpositive_nav = int((pd.to_numeric(nav["nav"], errors="coerce") <= 0).sum())
                report.append(f"NAV values <= 0: {nonpositive_nav}")

    sip_name = "04_monthly_sip_inflows.csv"
    if sip_name in loaded and "yoy_growth_pct" in loaded[sip_name].columns:
        sip = loaded[sip_name]
        missing_yoy = int(sip["yoy_growth_pct"].isna().sum())
        report.extend([
            "\nSIP YOY NOTE",
            f"Blank yoy_growth_pct cells: {missing_yoy}",
            "These can be expected for the first 12 months because no previous-year month exists for comparison.",
        ])

    missing_files = [name for name in DATASETS if name not in loaded]
    report.extend([
        "\nSUMMARY",
        f"Datasets successfully loaded: {len(loaded)}/10",
        f"Datasets missing or unreadable: {len(missing_files)}",
        "Do not silently fill or delete missing values. Investigate them and document the chosen treatment.",
    ])

    report_path = REPORT_DIR / "day1_data_ingestion_report.txt"
    report_path.write_text("\n".join(report), encoding="utf-8")
    print(f"\nReport saved to: {report_path}")
    if missing_files:
        print("Some datasets are missing. Check the report before proceeding.")
        return 2
    print("All 10 datasets were loaded successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
