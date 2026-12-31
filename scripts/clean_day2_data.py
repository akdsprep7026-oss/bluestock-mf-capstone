"""Validate and standardize the ten supplied CSVs, preserving source files and flagging imputed NAV observations."""
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
OUT = ROOT / "data/processed"
REPORT = ROOT / "reports/day2_cleaning_report.txt"

OUT.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)

FILES = {
    "01": "01_fund_master.csv",
    "02": "02_nav_history.csv",
    "03": "03_aum_by_fund_house.csv",
    "04": "04_monthly_sip_inflows.csv",
    "05": "05_category_inflows.csv",
    "06": "06_industry_folio_count.csv",
    "07": "07_scheme_performance.csv",
    "08": "08_investor_transactions.csv",
    "09": "09_portfolio_holdings.csv",
    "10": "10_benchmark_indices.csv",
}

DATE_COLUMNS = {
    "01": ["launch_date"],
    "02": ["date"],
    "03": ["date"],
    "04": ["month"],
    "05": ["month"],
    "06": ["month"],
    "08": ["transaction_date"],
    "09": ["portfolio_date"],
    "10": ["date"],
}

def load_source(tag):
    """Load exactly one source dataset for the numeric prefix."""
    matches = sorted(RAW.glob(f"*{FILES[tag]}"))
    if len(matches) != 1:
        raise FileNotFoundError(
            f"Expected exactly one source file for {tag}; found {len(matches)}"
        )
    return pd.read_csv(matches[0], low_memory=False)

def clean_text_columns(df):
    """Trim text values without replacing missing values."""
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = (
            df[col].astype("string")
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )
        df[col] = df[col].replace("", pd.NA)
    return df

def standardise_dates(df, columns, tag):
    """Parse required dates and record invalid values."""
    for col in columns:
        parsed = pd.to_datetime(df[col], format="mixed", errors="coerce")
        if parsed.isna().any():
            examples = df.loc[parsed.isna(), col].head(5).tolist()
            raise ValueError(
                f"Invalid dates in file {tag}, column {col}: {examples}"
            )

        # Monthly datasets retain YYYY-MM; daily dates use YYYY-MM-DD.
        if col == "month":
            df[col] = parsed.dt.strftime("%Y-%m")
        else:
            df[col] = parsed.dt.strftime("%Y-%m-%d")
    return df

def remove_exact_duplicates(df):
    """Remove exact duplicate records and report the count."""
    before = len(df)
    result = df.drop_duplicates().copy()
    return result, before - len(result)

# Load all ten original files.
data = {}
source_counts = {}
duplicate_counts = {}

for tag in FILES:
    df = load_source(tag)
    source_counts[tag] = len(df)
    df = clean_text_columns(df)
    df = standardise_dates(df, DATE_COLUMNS.get(tag, []), tag)
    df, removed = remove_exact_duplicates(df)
    duplicate_counts[tag] = removed
    data[tag] = df

# ---------------------------
# 1. Clean NAV history
# ---------------------------
nav = data["02"].copy()

nav["amfi_code"] = pd.to_numeric(nav["amfi_code"], errors="raise").astype("int64")
nav["nav"] = pd.to_numeric(nav["nav"], errors="coerce")

if nav["nav"].isna().any() or (nav["nav"] <= 0).any():
    raise ValueError("NAV contains missing, non-numeric or non-positive values.")

# A fund/date pair must not have conflicting NAV values.
conflicts = (
    nav.groupby(["amfi_code", "date"])["nav"]
    .nunique()
    .gt(1)
)
if conflicts.any():
    raise ValueError("Conflicting NAV values exist for the same fund/date.")

nav = nav.drop_duplicates(subset=["amfi_code", "date"], keep="last")

# Expand each fund to a calendar-day index and forward-fill missing dates.
nav_parts = []
for code, group in nav.groupby("amfi_code"):
    group = group.sort_values("date")
    dates = pd.date_range(
        start=pd.to_datetime(group["date"]).min(),
        end=pd.to_datetime(group["date"]).max(),
        freq="D"
    )

    observed_nav = pd.Series(
        group["nav"].to_numpy(),
        index=pd.to_datetime(group["date"])
    ).reindex(dates)

    was_missing = observed_nav.isna()
    filled_nav = observed_nav.ffill()

    if filled_nav.isna().any():
        raise ValueError(f"Cannot forward-fill the beginning of NAV history for {code}.")

    nav_parts.append(pd.DataFrame({
        "amfi_code": int(code),
        "date": dates.strftime("%Y-%m-%d"),
        "nav": filled_nav.to_numpy(),
        "is_forward_filled": was_missing.astype("int8").to_numpy()
    }))

nav = pd.concat(nav_parts, ignore_index=True)
nav = nav.sort_values(["amfi_code", "date"]).reset_index(drop=True)
data["02"] = nav

# ---------------------------
# 2. Clean investor transactions
# ---------------------------
txn = data["08"].copy()

txn["transaction_date"] = pd.to_datetime(
    txn["transaction_date"], format="%Y-%m-%d", errors="coerce"
).dt.strftime("%Y-%m-%d")

txn["amount_inr"] = pd.to_numeric(txn["amount_inr"], errors="coerce")
if txn["amount_inr"].isna().any() or (txn["amount_inr"] <= 0).any():
    raise ValueError("Transactions contain invalid or non-positive amounts.")

type_map = {
    "sip": "SIP",
    "lumpsum": "Lumpsum",
    "lump sum": "Lumpsum",
    "redemption": "Redemption"
}
txn_type = txn["transaction_type"].astype("string").str.strip().str.lower()
unknown_types = sorted(set(txn_type.dropna()) - set(type_map))
if unknown_types or txn_type.isna().any():
    raise ValueError(f"Unrecognised transaction types: {unknown_types}")
txn["transaction_type"] = txn_type.map(type_map)

kyc_map = {"verified": "Verified", "pending": "Pending"}
kyc = txn["kyc_status"].astype("string").str.strip().str.lower()
unknown_kyc = sorted(set(kyc.dropna()) - set(kyc_map))
if unknown_kyc or kyc.isna().any():
    raise ValueError(f"Unrecognised KYC status values: {unknown_kyc}")
txn["kyc_status"] = kyc.map(kyc_map)

data["08"] = txn

# ---------------------------
# 3. Clean scheme performance
# ---------------------------
perf = data["07"].copy()

performance_numeric = [
    "return_1yr_pct", "return_3yr_pct", "return_5yr_pct",
    "benchmark_3yr_pct", "alpha", "beta", "sharpe_ratio",
    "sortino_ratio", "std_dev_ann_pct", "max_drawdown_pct",
    "aum_crore", "expense_ratio_pct", "morningstar_rating"
]

for col in performance_numeric:
    perf[col] = pd.to_numeric(perf[col], errors="coerce")
    if perf[col].isna().any() or not np.isfinite(perf[col]).all():
        raise ValueError(f"Invalid numeric values found in performance column: {col}")

# Apply transparent validation rules; flag rather than silently delete rows.
flags = [[] for _ in range(len(perf))]

def add_flag(mask, label):
    """Attach a performance anomaly label to matching rows."""
    for i in np.flatnonzero(mask.to_numpy()):
        flags[i].append(label)

for col in ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct",
            "benchmark_3yr_pct"]:
    add_flag((perf[col] < -100) | (perf[col] > 200),
             f"{col}_outside_plausibility_range")

add_flag((perf["expense_ratio_pct"] < 0.1) |
         (perf["expense_ratio_pct"] > 2.5),
         "expense_ratio_outside_0.1_to_2.5")

add_flag(perf["beta"] < 0, "negative_beta")
add_flag(perf["std_dev_ann_pct"] < 0, "negative_standard_deviation")
add_flag((perf["max_drawdown_pct"] > 0) |
         (perf["max_drawdown_pct"] < -100),
         "max_drawdown_outside_valid_range")
add_flag(perf["aum_crore"] <= 0, "non_positive_aum")
add_flag(~perf["morningstar_rating"].between(1, 5),
         "rating_outside_1_to_5")

perf["anomaly_flags"] = [";".join(x) for x in flags]
perf["has_anomaly"] = perf["anomaly_flags"].ne("").astype("int8")
data["07"] = perf

# Confirm all NAV codes exist in the fund master.
fund_codes = set(data["01"]["amfi_code"].astype(int))
nav_codes = set(data["02"]["amfi_code"].astype(int))
if nav_codes - fund_codes:
    raise ValueError(f"NAV contains AMFI codes missing from fund master: {nav_codes - fund_codes}")

# Save all ten cleaned datasets with consistent file names.
report_lines = [
    "BLUESTOCK DAY 2 - DATA CLEANING REPORT",
    "=" * 55,
    "",
    "Original source files were not modified.",
    "Date formats: daily dates = YYYY-MM-DD; monthly dates = YYYY-MM.",
    "Missing SIP YoY growth values were retained as NULL.",
    "NAV missing calendar dates were forward-filled and flagged.",
    "",
]

for tag, filename in FILES.items():
    df = data[tag]
    output_path = OUT / filename
    df.to_csv(output_path, index=False)

    report_lines.append(
        f"{filename}: source rows={source_counts[tag]}, "
        f"cleaned rows={len(df)}, "
        f"exact duplicates removed={duplicate_counts[tag]}"
    )

report_lines += [
    "",
    f"NAV rows after calendar expansion: {len(data['02'])}",
    f"NAV forward-filled rows: {int(data['02']['is_forward_filled'].sum())}",
    f"Transaction rows retained: {len(data['08'])}",
    f"Performance rows with anomaly flags: {int(data['07']['has_anomaly'].sum())}",
    f"Missing SIP YoY growth values retained: {int(data['04']['yoy_growth_pct'].isna().sum())}",
    "",
    "Cleaning completed successfully."
]

REPORT.write_text("\n".join(report_lines), encoding="utf-8")

print("\n".join(report_lines))
print(f"\nCleaned files saved in: {OUT.resolve()}")
print(f"Cleaning report saved at: {REPORT.resolve()}")
