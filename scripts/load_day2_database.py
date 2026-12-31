"""Create the SQLite schema, load cleaned datasets using SQLAlchemy and reconcile counts and foreign keys."""
from pathlib import Path
import sqlite3
import pandas as pd
from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
SQL = ROOT / "sql"
DB = ROOT / "data" / "db" / "bluestock_mf.db"
DB.parent.mkdir(parents=True, exist_ok=True)
REPORT = ROOT / "reports" / "day2_database_load_report.txt"

def read_csv(name):
    """Read one cleaned CSV from the processed directory."""
    path = DATA / name
    if not path.exists():
        raise FileNotFoundError(f"Missing cleaned dataset: {path}")
    return pd.read_csv(path, low_memory=False)

print("Reading cleaned datasets...")

funds = read_csv("01_fund_master.csv")
nav = read_csv("02_nav_history.csv")
aum = read_csv("03_aum_by_fund_house.csv")
sip = read_csv("04_monthly_sip_inflows.csv")
category = read_csv("05_category_inflows.csv")
folios = read_csv("06_industry_folio_count.csv")
performance = read_csv("07_scheme_performance.csv")
transactions = read_csv("08_investor_transactions.csv")
holdings = read_csv("09_portfolio_holdings.csv")
benchmarks = read_csv("10_benchmark_indices.csv")

# Create a stable surrogate fund ID for every AMFI code.
funds = funds.sort_values("amfi_code").reset_index(drop=True)
funds.insert(0, "fund_id", range(1, len(funds) + 1))
fund_map = dict(zip(funds["amfi_code"], funds["fund_id"]))

# Collect every daily date used by the fact and supporting datasets.
all_dates = []
for df, column in [
    (nav, "date"),
    (transactions, "transaction_date"),
    (aum, "date"),
    (benchmarks, "date"),
    (holdings, "portfolio_date"),
]:
    parsed = pd.to_datetime(df[column], errors="coerce")
    if parsed.isna().any():
        raise ValueError(f"Invalid dates found in {column}.")
    all_dates.extend(parsed.dt.normalize().tolist())

min_date = min(all_dates)
max_date = max(all_dates)
date_range = pd.date_range(min_date, max_date, freq="D")

dim_date = pd.DataFrame({
    "calendar_date": date_range.strftime("%Y-%m-%d")
})
parsed_dates = pd.to_datetime(dim_date["calendar_date"])

dim_date.insert(
    0, "date_id",
    parsed_dates.dt.strftime("%Y%m%d").astype("int64")
)
dim_date["year"] = parsed_dates.dt.year
dim_date["month"] = parsed_dates.dt.month
dim_date["month_name"] = parsed_dates.dt.month_name()
dim_date["quarter"] = parsed_dates.dt.quarter
dim_date["day_of_month"] = parsed_dates.dt.day
dim_date["day_of_week"] = parsed_dates.dt.day_name()
dim_date["is_weekend"] = (
    parsed_dates.dt.dayofweek >= 5
).astype("int8")

date_map = dict(zip(dim_date["calendar_date"], dim_date["date_id"]))

def require_mapping(series, mapping, label):
    """Verify that each source key maps to a dimension identifier."""
    result = series.map(mapping)
    if result.isna().any():
        missing = series[result.isna()].drop_duplicates().head(10).tolist()
        raise ValueError(f"Unmapped {label} values: {missing}")
    return result.astype("int64")

# ----------------------------
# Prepare the six core tables
# ----------------------------

dim_fund = funds[[
    "fund_id", "amfi_code", "fund_house", "scheme_name",
    "category", "sub_category", "plan", "launch_date",
    "benchmark", "expense_ratio_pct", "exit_load_pct",
    "min_sip_amount", "min_lumpsum_amount", "fund_manager",
    "risk_category", "sebi_category_code"
]].copy()

fact_nav = pd.DataFrame({
    "fund_id": require_mapping(nav["amfi_code"], fund_map, "NAV AMFI code"),
    "date_id": require_mapping(nav["date"], date_map, "NAV date"),
    "nav": pd.to_numeric(nav["nav"], errors="raise"),
    "is_forward_filled": nav["is_forward_filled"].astype("int8")
})

txn = transactions.copy()
fact_transactions = pd.DataFrame({
    "investor_id": txn["investor_id"],
    "fund_id": require_mapping(txn["amfi_code"], fund_map, "transaction AMFI code"),
    "date_id": require_mapping(txn["transaction_date"], date_map, "transaction date"),
    "transaction_type": txn["transaction_type"],
    "amount_inr": pd.to_numeric(txn["amount_inr"], errors="raise"),
    "state": txn["state"],
    "city": txn["city"],
    "city_tier": txn["city_tier"],
    "age_group": txn["age_group"],
    "gender": txn["gender"],
    "annual_income_lakh": txn["annual_income_lakh"],
    "payment_mode": txn["payment_mode"],
    "kyc_status": txn["kyc_status"]
})

perf = performance.copy()
fact_performance = pd.DataFrame({
    "fund_id": require_mapping(perf["amfi_code"], fund_map, "performance AMFI code"),
    "return_1yr_pct": perf["return_1yr_pct"],
    "return_3yr_pct": perf["return_3yr_pct"],
    "return_5yr_pct": perf["return_5yr_pct"],
    "benchmark_3yr_pct": perf["benchmark_3yr_pct"],
    "alpha": perf["alpha"],
    "beta": perf["beta"],
    "sharpe_ratio": perf["sharpe_ratio"],
    "sortino_ratio": perf["sortino_ratio"],
    "std_dev_ann_pct": perf["std_dev_ann_pct"],
    "max_drawdown_pct": perf["max_drawdown_pct"],
    "aum_crore": perf["aum_crore"],
    "expense_ratio_pct": perf["expense_ratio_pct"],
    "morningstar_rating": perf["morningstar_rating"],
    "risk_grade": perf["risk_grade"],
    "anomaly_flags": perf["anomaly_flags"],
    "has_anomaly": perf["has_anomaly"].astype("int8")
})

fact_aum = pd.DataFrame({
    "date_id": require_mapping(aum["date"], date_map, "AUM date"),
    "fund_house": aum["fund_house"],
    "aum_lakh_crore": aum["aum_lakh_crore"],
    "aum_crore": aum["aum_crore"],
    "num_schemes": aum["num_schemes"]
})

# ----------------------------
# Prepare the five supporting tables
# ----------------------------

aux_sip = sip[[
    "month", "sip_inflow_crore", "active_sip_accounts_crore",
    "new_sip_accounts_lakh", "sip_aum_lakh_crore", "yoy_growth_pct"
]].copy()

aux_category = category[[
    "month", "category", "net_inflow_crore"
]].copy()

aux_folios = folios[[
    "month", "total_folios_crore", "equity_folios_crore",
    "debt_folios_crore", "hybrid_folios_crore",
    "others_folios_crore"
]].copy()

aux_holdings = pd.DataFrame({
    "fund_id": require_mapping(holdings["amfi_code"], fund_map, "holding AMFI code"),
    "stock_symbol": holdings["stock_symbol"],
    "stock_name": holdings["stock_name"],
    "sector": holdings["sector"],
    "weight_pct": holdings["weight_pct"],
    "market_value_cr": holdings["market_value_cr"],
    "current_price_inr": holdings["current_price_inr"],
    "portfolio_date": holdings["portfolio_date"]
})

aux_benchmarks = benchmarks[[
    "date", "index_name", "close_value"
]].copy()

# Define the exact order: dimensions first, then dependent facts.
tables = {
    "dim_fund": dim_fund,
    "dim_date": dim_date,
    "fact_nav": fact_nav,
    "fact_transactions": fact_transactions,
    "fact_performance": fact_performance,
    "fact_aum": fact_aum,
    "aux_monthly_sip_inflows": aux_sip,
    "aux_category_inflows": aux_category,
    "aux_industry_folio_count": aux_folios,
    "aux_portfolio_holdings": aux_holdings,
    "aux_benchmark_indices": aux_benchmarks
}

# Start with a fresh database and apply the SQL schema.
schema_path = SQL / "schema.sql"
if not schema_path.exists():
    raise FileNotFoundError("sql/schema.sql was not found.")

if DB.exists():
    DB.unlink()

with sqlite3.connect(DB) as connection:
    connection.execute("PRAGMA foreign_keys = ON")
    schema_text = schema_path.read_text(encoding="utf-8-sig")
    connection.executescript(schema_text)

# SQLAlchemy engine: enable foreign keys on every connection.
url = URL.create("sqlite", database=str(DB.resolve()))
engine = create_engine(url)

@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    """Enable SQLite foreign-key enforcement on each SQLAlchemy connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

# Load each DataFrame into its pre-created SQL table.
print("\nLoading datasets into SQLite...")

for table_name, df in tables.items():
    df.to_sql(
        table_name,
        con=engine,
        if_exists="append",
        index=False,
        chunksize=5000
    )
    print(f"{table_name}: {len(df):,} rows loaded")

# Verify database record counts and foreign keys.
report = [
    "BLUESTOCK DAY 2 - DATABASE LOAD REPORT",
    "=" * 55,
    f"Database: {DB.relative_to(ROOT).as_posix()}",
    ""
]

all_counts_match = True

with engine.connect() as connection:
    for table_name, df in tables.items():
        actual = connection.exec_driver_sql(
            f'SELECT COUNT(*) FROM "{table_name}"'
        ).scalar_one()

        expected = len(df)
        status = "PASS" if actual == expected else "FAIL"
        if actual != expected:
            all_counts_match = False

        line = f"{table_name}: expected={expected}, actual={actual} [{status}]"
        report.append(line)
        print(line)

    foreign_key_errors = connection.exec_driver_sql(
        "PRAGMA foreign_key_check"
    ).fetchall()

    table_list = connection.exec_driver_sql("""
        SELECT name FROM sqlite_master
        WHERE type='table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """).fetchall()

report += [
    "",
    f"Tables created: {len(table_list)}",
    f"Foreign key errors: {len(foreign_key_errors)}",
    "Row count verification: " + ("PASS" if all_counts_match else "FAIL"),
    "Foreign key verification: " + ("PASS" if not foreign_key_errors else "FAIL")
]

if foreign_key_errors:
    report.append(f"Foreign key error details: {foreign_key_errors[:10]}")

REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text("\n".join(report), encoding="utf-8")

engine.dispose()

print("\n" + "\n".join(report))
print(f"\nDatabase saved at: {DB.resolve()}")
print(f"Report saved at: {REPORT.resolve()}")

if not all_counts_match or foreign_key_errors:
    raise RuntimeError("Database verification failed. Review the report.")
