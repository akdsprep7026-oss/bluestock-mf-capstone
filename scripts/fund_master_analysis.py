"""Validate AMFI-code coverage and profile fund master classifications; write an audit report."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

def find_file(suffix):
    """Locate the source file matching the supplied suffix."""
    matches = list(RAW.glob(f"*{suffix}"))

    if len(matches) != 1:
        raise FileNotFoundError(
            f"Expected one file ending with {suffix}, "
            f"but found {len(matches)}"
        )

    print("Located:", matches[0].name)
    return matches[0]

fund_file = find_file("01_fund_master.csv")
nav_file = find_file("02_nav_history.csv")

funds = pd.read_csv(fund_file)
nav = pd.read_csv(nav_file)

def normalize_code(series):
    """Normalize AMFI codes before comparing identifiers."""
    return (
        series.astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
    )

funds["amfi_code"] = normalize_code(funds["amfi_code"])
nav["amfi_code"] = normalize_code(nav["amfi_code"])

report = []

def add(text=""):
    """Append an entry to the generated output."""
    report.append(str(text))
    print(text)

add("\n" + "=" * 65)
add("BLUESTOCK FUND MASTER ANALYSIS")
add("=" * 65)

add(f"\nTotal fund records: {len(funds)}")

for column, title in [
    ("fund_house", "FUND HOUSES"),
    ("category", "CATEGORIES"),
    ("sub_category", "SUB-CATEGORIES"),
    ("risk_category", "RISK CATEGORIES")
]:
    values = sorted(funds[column].dropna().unique())

    add(f"\n{title} ({len(values)}):")

    for value in values:
        add(f" - {value}")

master_codes = set(funds["amfi_code"].dropna())
nav_codes = set(nav["amfi_code"].dropna())

missing = master_codes - nav_codes
extra = nav_codes - master_codes

add("\n" + "=" * 65)
add("AMFI CODE VALIDATION")
add("=" * 65)

add(f"Unique fund master codes: {len(master_codes)}")
add(f"Unique NAV history codes: {len(nav_codes)}")
add(f"Codes missing from NAV history: {len(missing)}")
add(f"Unmapped NAV codes: {len(extra)}")

if missing:
    add(f"Missing codes: {sorted(missing)}")

if extra:
    add(f"Extra codes: {sorted(extra)}")

add("\nSELECTED SIX FUNDS:")

keywords = [
    "HDFC Top 100",
    "SBI Bluechip",
    "ICICI Pru Bluechip",
    "Nippon India Large Cap",
    "Axis Bluechip",
    "Kotak Bluechip"
]

for keyword in keywords:
    result = funds[
        funds["scheme_name"].str.contains(
            keyword, case=False, na=False
        )
    ]

    add(f"\n{keyword}:")

    for _, row in result.iterrows():
        add(
            f"{row['amfi_code']} | "
            f"{row['scheme_name']} | "
            f"{row['plan']}"
        )

add("\n" + "=" * 65)
add("VALIDATION COMPLETED")
add("=" * 65)

report_dir = ROOT / "reports"
report_dir.mkdir(exist_ok=True)

report_file = report_dir / "fund_master_validation.txt"
report_file.write_text("\n".join(report), encoding="utf-8")

print(f"\nReport saved: {report_file}")
