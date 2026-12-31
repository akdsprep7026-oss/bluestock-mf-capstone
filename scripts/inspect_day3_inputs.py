"""Optional diagnostic: profile observed daily returns, benchmark coverage and package availability."""
from pathlib import Path
import pandas as pd
import importlib.util

DATA = Path(__file__).resolve().parents[1] / "data/processed"

nav = pd.read_csv(DATA / "02_nav_history.csv")
bench = pd.read_csv(DATA / "10_benchmark_indices.csv")

nav["date"] = pd.to_datetime(nav["date"], errors="coerce")
bench["date"] = pd.to_datetime(bench["date"], errors="coerce")

nav["nav"] = pd.to_numeric(nav["nav"], errors="coerce")
bench["close_value"] = pd.to_numeric(bench["close_value"], errors="coerce")

print("=" * 65)
print("1. NAV HISTORY")
print("=" * 65)
print("Rows:", len(nav))
print("Unique schemes:", nav["amfi_code"].nunique())
print("Date range:", nav["date"].min(), "to", nav["date"].max())
print("Forward-filled rows:", int(nav["is_forward_filled"].sum()))
print("Observed rows:", int((nav["is_forward_filled"] == 0).sum()))
print("Duplicate scheme/date pairs:", nav.duplicated(["amfi_code", "date"]).sum())

observed = nav.loc[nav["is_forward_filled"] == 0].copy()
observed = observed.sort_values(["amfi_code", "date"])
observed["daily_return"] = (
    observed.groupby("amfi_code")["nav"].pct_change(fill_method=None)
)

print("\nDaily return distribution (observed NAV only):")
print(observed["daily_return"].describe(
    percentiles=[0.001, 0.01, 0.25, 0.50, 0.75, 0.99, 0.999]
).to_string())

large_moves = observed[
    observed["daily_return"].abs() > 0.15
][["amfi_code", "date", "daily_return"]]

print("\nDaily returns with absolute value above 15%:", len(large_moves))
if len(large_moves):
    print(large_moves.head(15).to_string(index=False))

print("\n" + "=" * 65)
print("2. BENCHMARK INDICES")
print("=" * 65)
print("Rows:", len(bench))
print("Date range:", bench["date"].min(), "to", bench["date"].max())
print("\nIndex names and row counts:")
print(bench.groupby("index_name").agg(
    rows=("close_value", "size"),
    first_date=("date", "min"),
    last_date=("date", "max"),
    missing_close=("close_value", lambda x: x.isna().sum())
).to_string())

print("\nNifty-related names:")
print([x for x in bench["index_name"].dropna().unique()
       if "nifty" in str(x).lower()])

print("\n" + "=" * 65)
print("3. SCHEME DATE COVERAGE")
print("=" * 65)
print(observed.groupby("amfi_code")["date"].agg(
    first_date="min",
    last_date="max",
    observations="count"
).to_string())

print("\n" + "=" * 65)
print("4. REQUIRED PYTHON PACKAGES")
print("=" * 65)
for package in ["pandas", "numpy", "scipy", "matplotlib",
                "sqlalchemy", "nbformat", "nbclient", "ipykernel"]:
    print(f"{package}:",
          "AVAILABLE" if importlib.util.find_spec(package) else "MISSING")

print("\nDay 3 input inspection completed.")
