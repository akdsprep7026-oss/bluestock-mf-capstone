"""Optional data-quality audit of dates, duplicates, transaction enums, NAV gaps and performance values."""
from pathlib import Path
import pandas as pd

def load_file(tag):
    """Read the uniquely identified source CSV by dataset prefix."""
    root = Path(__file__).resolve().parents[1] / "data/raw"
    matches = sorted({*root.glob(f"{tag}_*.csv"), *root.glob(f"*-{tag}_*.csv")})
    if len(matches) != 1:
        raise FileNotFoundError(f"Expected one file for {tag}, found {len(matches)}")
    return pd.read_csv(matches[0], low_memory=False)

def check_dates(df, column, label):
    """Report parsed date coverage and invalid records."""
    parsed = pd.to_datetime(df[column], format="mixed", errors="coerce")
    invalid = parsed.isna().sum()
    print(f"\n{label} date range: {parsed.min()} to {parsed.max()}")
    print(f"Invalid dates: {invalid}")
    if invalid:
        print("Examples:", df.loc[parsed.isna(), column].head(5).tolist())

print("\n" + "=" * 65)
print("1. NAV HISTORY")
nav = load_file("02")

nav["parsed_date"] = pd.to_datetime(nav["date"], format="mixed", errors="coerce")
print("Date range:", nav["parsed_date"].min(), "to", nav["parsed_date"].max())
print("Invalid dates:", nav["parsed_date"].isna().sum())
print("Duplicate full rows:", nav.duplicated().sum())
print("Duplicate AMFI code + date:", nav.duplicated(["amfi_code", "parsed_date"]).sum())
print("NAV values <= 0:", (nav["nav"] <= 0).sum())
print("Unique AMFI codes:", nav["amfi_code"].nunique())
print("Rows per AMFI code:")
print(nav.groupby("amfi_code").size().to_string())

gaps = nav.dropna(subset=["parsed_date"]).sort_values(
    ["amfi_code", "parsed_date"]
).groupby("amfi_code")["parsed_date"].diff().dt.days

print("Most common gaps between NAV dates (days):")
print(gaps.value_counts().head(10).to_string())

print("\n" + "=" * 65)
print("2. INVESTOR TRANSACTIONS")
txn = load_file("08")
print("Duplicate full rows:", txn.duplicated().sum())
print("Transaction amounts <= 0:", (txn["amount_inr"] <= 0).sum())
print("Transaction types:")
print(txn["transaction_type"].value_counts(dropna=False).to_string())
print("KYC status values:")
print(txn["kyc_status"].value_counts(dropna=False).to_string())
check_dates(txn, "transaction_date", "Transactions")

print("\n" + "=" * 65)
print("3. SCHEME PERFORMANCE")
perf = load_file("07")
numeric_columns = [
    "return_1yr_pct", "return_3yr_pct", "return_5yr_pct",
    "benchmark_3yr_pct", "alpha", "beta", "sharpe_ratio",
    "sortino_ratio", "std_dev_ann_pct", "max_drawdown_pct",
    "aum_crore", "expense_ratio_pct"
]

for col in numeric_columns:
    converted = pd.to_numeric(perf[col], errors="coerce")
    print(f"{col}: invalid values = {converted.isna().sum()}, "
          f"min = {converted.min()}, max = {converted.max()}")

outside = perf[
    (perf["expense_ratio_pct"] < 0.1) |
    (perf["expense_ratio_pct"] > 2.5)
]
print("\nExpense ratios outside 0.1%–2.5%:", len(outside))
if len(outside):
    print(outside[["amfi_code", "scheme_name", "expense_ratio_pct"]].to_string(index=False))

print("\n" + "=" * 65)
print("4. MONTHLY SIP INFLOWS")
sip = load_file("04")
print("Missing YoY growth rows:")
print(sip.loc[sip["yoy_growth_pct"].isna(), ["month", "yoy_growth_pct"]].to_string(index=False))

print("\n" + "=" * 65)
print("5. DUPLICATE CHECK FOR ALL 10 SOURCE FILES")
for tag in ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10"]:
    df = load_file(tag)
    print(f"{tag}: {len(df)} rows, {df.duplicated().sum()} duplicate full rows")

print("\nQuality inspection completed.")
