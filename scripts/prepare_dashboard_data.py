"""Prepare Power BI import tables, indexed NAV/benchmark series, calendar and calculated scorecard fields."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed"
OUT = ROOT / "dashboard" / "data"
OUT.mkdir(parents=True, exist_ok=True)

def read(name):
    """Load a named processed CSV."""
    return pd.read_csv(SRC / name)

def save(name, df):
    """Write a dashboard-ready CSV and display the row count."""
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"[OK] {name}: {len(df):,} rows")

def date_col(df, col):
    """Standardize a daily date column as ISO text."""
    df[col] = pd.to_datetime(
        df[col], errors="raise"
    ).dt.strftime("%Y-%m-%d")
    return df

def month_date(df):
    """Create a month-end date key for a monthly dataset."""
    df["date"] = (
        pd.to_datetime(df["month"] + "-01")
        .dt.to_period("M")
        .dt.end_time
        .dt.strftime("%Y-%m-%d")
    )
    return df

# Fund dimension
fund = read("01_fund_master.csv")
assert fund.amfi_code.is_unique
save("DimFund", fund)

# Benchmark and NAV comparison
bench = date_col(
    read("10_benchmark_indices.csv"), "date"
)

nifty = bench.loc[
    bench.index_name.eq("NIFTY50"),
    ["date", "close_value"]
].sort_values("date")

assert nifty.date.is_unique

nifty["nifty50_indexed"] = (
    100 * nifty.close_value / nifty.close_value.iloc[0]
)

nav = date_col(read("02_nav_history.csv"), "date")

nav = nav[
    nav.is_forward_filled.eq(0)
].sort_values(["amfi_code", "date"]).copy()

assert not nav.duplicated(["amfi_code", "date"]).any()

nav["nav_indexed"] = (
    100 * nav.nav /
    nav.groupby("amfi_code").nav.transform("first")
)

nav = nav.merge(
    nifty[["date", "nifty50_indexed"]],
    on="date",
    how="left",
    validate="many_to_one"
)

assert nav.nifty50_indexed.notna().all()

save("FactNAV", nav)
save("FactBenchmark", bench)

# AUM
aum = date_col(
    read("03_aum_by_fund_house.csv"), "date"
)
save("FactAUM", aum)

# SIP and monthly Nifty 50
sip = month_date(read("04_monthly_sip_inflows.csv"))

monthly = nifty.assign(
    month=nifty.date.str[:7]
).groupby("month", as_index=False).tail(1)

sip = sip.merge(
    monthly[["month", "close_value"]].rename(
        columns={"close_value": "nifty50_month_end"}
    ),
    on="month",
    how="left",
    validate="one_to_one"
)

assert sip.nifty50_month_end.notna().all()

save("FactSIP", sip)

# Category inflows and folios
cat = month_date(read("05_category_inflows.csv"))
save("FactCategory", cat)

folio = month_date(read("06_industry_folio_count.csv"))
save("FactFolios", folio)

# Performance and calculated scorecard
perf = read("07_scheme_performance.csv")
score = read("fund_scorecard.csv")

score = score.rename(
    columns={
        c: "calc_" + c
        for c in score.columns
        if c != "amfi_code"
    }
)

perf = perf.merge(
    score, on="amfi_code", validate="one_to_one"
)

assert len(perf) == len(fund)

save("FactPerformance", perf)

# Investor transactions
tx = date_col(
    read("08_investor_transactions.csv"),
    "transaction_date"
)
tx["date"] = tx.transaction_date
save("FactTransactions", tx)

# Portfolio holdings
hold = date_col(
    read("09_portfolio_holdings.csv"),
    "portfolio_date"
)
hold["date"] = hold.portfolio_date
save("FactHoldings", hold)

# Calendar dimension
dates = pd.concat([
    d["date"]
    for d in (nav, bench, aum, sip, cat, folio, tx, hold)
])

calendar = pd.DataFrame({
    "date": pd.date_range(
        dates.min(), dates.max(), freq="D"
    )
})

calendar["year"] = calendar.date.dt.year
calendar["month"] = calendar.date.dt.strftime("%Y-%m")
calendar["month_number"] = calendar.date.dt.month
calendar["date"] = calendar.date.dt.strftime("%Y-%m-%d")

save("DimDate", calendar)

# Validation
latest = aum[aum.date.eq(aum.date.max())]

print("\nLatest supplied AMC AUM (lakh crore):",
      round(latest.aum_lakh_crore.sum(), 2))

print("Latest supplied AMC schemes:",
      latest.num_schemes.sum())

print("Latest SIP (crore):",
      sip.sort_values("date").iloc[-1].sip_inflow_crore)

print("Latest folios (crore):",
      folio.sort_values("date").iloc[-1].total_folios_crore)

print("\nDashboard data ready:", OUT)
