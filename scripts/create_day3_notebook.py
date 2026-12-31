"""Create the performance analytics notebook; execute separately to materialize its analysis outputs."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "04_performance_analytics.ipynb"

NOTEBOOK.parent.mkdir(parents=True, exist_ok=True)

nb = nbf.v4.new_notebook()
cells = []

def md(text):
    """Append a Markdown notebook cell."""
    cells.append(nbf.v4.new_markdown_cell(text.strip()))

def code(text):
    """Append a Python notebook cell."""
    cells.append(nbf.v4.new_code_cell(text.strip()))

md("""
# Bluestock Mutual Fund Analytics
## Day 3 - Fund Performance Analytics

### Objectives
- Compute daily returns for all 40 schemes.
- Calculate CAGR and risk-adjusted performance metrics.
- Estimate Alpha and Beta using OLS regression.
- Calculate maximum drawdown.
- Create a weighted fund scorecard.
- Compare the top five funds with Nifty 50 and Nifty 100.

All calculations use the supplied project datasets.
Forward-filled NAV records are excluded from return calculations.
""")

md("""
## 1. Import libraries and load datasets
""")

code("""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import linregress
from IPython.display import display

ROOT = Path.cwd()

if not (ROOT / "data" / "processed").exists():
    ROOT = ROOT.parent

DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

TRADING_DAYS = 252
RISK_FREE_ANNUAL = 0.065
RISK_FREE_DAILY = (1 + RISK_FREE_ANNUAL) ** (1 / TRADING_DAYS) - 1

nav = pd.read_csv(DATA / "02_nav_history.csv", parse_dates=["date"])
funds = pd.read_csv(DATA / "01_fund_master.csv")
bench = pd.read_csv(DATA / "10_benchmark_indices.csv", parse_dates=["date"])
source_perf = pd.read_csv(DATA / "07_scheme_performance.csv")

nav = nav.loc[nav["is_forward_filled"] == 0].copy()
nav = nav.sort_values(["amfi_code", "date"]).reset_index(drop=True)

bench = bench.sort_values(["index_name", "date"]).reset_index(drop=True)

assert nav["amfi_code"].nunique() == 40
assert not nav.duplicated(["amfi_code", "date"]).any()
assert not bench.duplicated(["index_name", "date"]).any()

assert np.isfinite(nav["nav"]).all() and (nav["nav"] > 0).all()
assert np.isfinite(bench["close_value"]).all() and (bench["close_value"] > 0).all()

assert set(nav["amfi_code"]) == set(funds["amfi_code"])
assert {"NIFTY50", "NIFTY100"}.issubset(set(bench["index_name"]))

print("Observed NAV records:", len(nav))
print("Number of schemes:", nav["amfi_code"].nunique())
print("Annual risk-free rate:", RISK_FREE_ANNUAL)
print("Daily risk-free rate:", RISK_FREE_DAILY)
print("Date range:", nav["date"].min(), "to", nav["date"].max())
""")

md("""
## 2. Calculate daily returns

Daily return = NAV today / previous observed NAV - 1.

The initial observation for each fund has no previous NAV and therefore
has an unavailable daily return.
""")

code("""
nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change(
    fill_method=None
)

returns = nav["daily_return"].dropna()

assert np.isfinite(returns).all()
assert (returns > -1).all()

print("Valid daily returns:", len(returns))
print("Missing initial returns:", nav["daily_return"].isna().sum())
print("Absolute daily returns above 15%:", (returns.abs() > 0.15).sum())

display(returns.describe(
    percentiles=[0.01, 0.25, 0.50, 0.75, 0.99]
))

fig, ax = plt.subplots(figsize=(10, 5))

ax.hist(returns * 100, bins=75, color="#267D91",
        edgecolor="white")

ax.axvline(0, color="black", linestyle="--", linewidth=1)
ax.set_title("Distribution of Daily Fund Returns")
ax.set_xlabel("Daily return (%)")
ax.set_ylabel("Frequency")

fig.tight_layout()
plt.show()

nav.to_csv(DATA / "daily_returns.csv", index=False)
""")

md("""
## 3. Compound Annual Growth Rate (CAGR)

CAGR = (Ending NAV / Starting NAV) ** (252 / n_trading_days) - 1.

The start observation is selected on or immediately before the
requested anniversary date. Count observed trading intervals after that start
through the final NAV date (exclude the initial NAV and any forward-filled rows).
This uses the 252-trading-day convention required by the evaluation rubric.

A five-year NAV-based CAGR is unavailable because the supplied data
begins in January 2022 and ends in May 2026.

The supplied performance file's reported five-year return is retained
separately for reference, not presented as a calculated CAGR.
""")

code("""
def calculate_cagr(group, years):
    group = group.sort_values("date")

    end_date = group["date"].iloc[-1]
    end_nav = group["nav"].iloc[-1]

    target_date = end_date - pd.DateOffset(years=years)

    candidates = group.loc[group["date"] <= target_date]

    if candidates.empty:
        return np.nan

    start = candidates.iloc[-1]
    start_date = start["date"]
    start_nav = start["nav"]

    n_trading_days = int(group["date"].gt(start_date).sum())

    if n_trading_days <= 0:
        return np.nan

    return (end_nav / start_nav) ** (TRADING_DAYS / n_trading_days) - 1


cagr_records = []

for amfi, group in nav.groupby("amfi_code"):
    cagr_records.append({
        "amfi_code": amfi,
        "cagr_1yr_pct": calculate_cagr(group, 1) * 100,
        "cagr_3yr_pct": calculate_cagr(group, 3) * 100,
        "cagr_5yr_pct": calculate_cagr(group, 5) * 100
    })

cagr = pd.DataFrame(cagr_records)

cagr = cagr.merge(
    source_perf[["amfi_code", "return_5yr_pct"]].rename(
        columns={
            "return_5yr_pct": "reported_5yr_return_pct"
        }
    ),
    on="amfi_code",
    validate="one_to_one"
)

cagr = cagr.merge(
    funds[["amfi_code", "scheme_name"]],
    on="amfi_code",
    validate="one_to_one"
)

print("Available 1-year CAGRs:", cagr["cagr_1yr_pct"].notna().sum())
print("Available 3-year CAGRs:", cagr["cagr_3yr_pct"].notna().sum())
print("Available 5-year CAGRs:", cagr["cagr_5yr_pct"].notna().sum())

display(cagr.sort_values("cagr_3yr_pct", ascending=False).round(4))
""")

md("""
## 4. Sharpe and Sortino Ratios

Sharpe ratio:
(mean daily return - daily risk-free rate) / daily return standard deviation
multiplied by sqrt(252).

Sortino ratio:
Uses the same numerator but the standard deviation of negative
daily returns only, as specified in the assignment.

Risk-free annual rate: 6.5%.
""")

code("""
risk_records = []

for amfi, group in nav.groupby("amfi_code"):

    r = group["daily_return"].dropna()

    mean_return = r.mean()
    volatility = r.std(ddof=1)

    downside = r[r < 0]
    downside_std = downside.std(ddof=1)

    sharpe = (
        (mean_return - RISK_FREE_DAILY)
        / volatility * np.sqrt(TRADING_DAYS)
        if volatility > 0 else np.nan
    )

    sortino = (
        (mean_return - RISK_FREE_DAILY)
        / downside_std * np.sqrt(TRADING_DAYS)
        if len(downside) > 1 and downside_std > 0 else np.nan
    )

    risk_records.append({
        "amfi_code": amfi,
        "mean_daily_return_pct": mean_return * 100,
        "annualised_volatility_pct": volatility * np.sqrt(TRADING_DAYS) * 100,
        "sharpe_ratio": sharpe,
        "sortino_ratio": sortino,
        "negative_return_days": len(downside)
    })

risk = pd.DataFrame(risk_records)

risk["sharpe_rank"] = risk["sharpe_ratio"].rank(
    ascending=False, method="min"
).astype(int)

risk["sortino_rank"] = risk["sortino_ratio"].rank(
    ascending=False, method="min"
).astype(int)

display(
    risk.merge(funds[["amfi_code", "scheme_name"]], on="amfi_code")
        .sort_values("sharpe_rank")
        .round(4)
)
""")

md("""
## 5. Alpha and Beta using OLS regression

Regression model:

Fund daily return = Alpha (daily intercept) + Beta x NIFTY100 daily return.

Annualised Alpha = daily intercept x 252.

Fund and benchmark prices are aligned by date before calculating
returns to ensure both returns represent matching observation periods.

NIFTY100 is used for every scheme as required by the assignment,
even where the fund has a different designated benchmark.
""")

code("""
benchmark_100 = (
    bench.loc[bench["index_name"] == "NIFTY100",
              ["date", "close_value"]]
    .rename(columns={"close_value": "benchmark_nav"})
)

alpha_records = []

for amfi, group in nav.groupby("amfi_code"):

    matched = (
        group[["date", "nav"]]
        .merge(benchmark_100, on="date", how="inner",
               validate="one_to_one")
        .sort_values("date")
    )

    matched["fund_return"] = matched["nav"].pct_change(fill_method=None)
    matched["benchmark_return"] = matched["benchmark_nav"].pct_change(
        fill_method=None
    )

    matched = matched.dropna(
        subset=["fund_return", "benchmark_return"]
    )

    regression = linregress(
        matched["benchmark_return"],
        matched["fund_return"]
    )

    alpha_records.append({
        "amfi_code": amfi,
        "benchmark": "NIFTY100",
        "alpha_daily": regression.intercept,
        "alpha_annualised_pct": regression.intercept * TRADING_DAYS * 100,
        "beta": regression.slope,
        "r_squared": regression.rvalue ** 2,
        "p_value": regression.pvalue,
        "observations": len(matched)
    })

alpha_beta = pd.DataFrame(alpha_records)

alpha_beta = alpha_beta.merge(
    funds[["amfi_code", "scheme_name"]],
    on="amfi_code",
    validate="one_to_one"
)

alpha_beta.to_csv(DATA / "alpha_beta.csv", index=False)

display(
    alpha_beta.sort_values("alpha_annualised_pct", ascending=False)
              .round(6)
)
""")

md("""
## 6. Maximum Drawdown

Drawdown = Current NAV / Highest previous NAV - 1.

Maximum drawdown is the most negative drawdown during the available
history. The peak and trough dates identify the worst observed decline.
""")

code("""
drawdown_records = []

for amfi, group in nav.groupby("amfi_code"):

    g = group.sort_values("date").reset_index(drop=True)

    g["running_max"] = g["nav"].cummax()
    g["drawdown"] = g["nav"] / g["running_max"] - 1

    trough_index = g["drawdown"].idxmin()
    peak_index = g.loc[:trough_index, "nav"].idxmax()

    drawdown_records.append({
        "amfi_code": amfi,
        "max_drawdown_pct": g.loc[trough_index, "drawdown"] * 100,
        "drawdown_peak_date": g.loc[peak_index, "date"],
        "drawdown_trough_date": g.loc[trough_index, "date"],
        "drawdown_duration_days": (
            g.loc[trough_index, "date"]
            - g.loc[peak_index, "date"]
        ).days
    })

drawdowns = pd.DataFrame(drawdown_records)

display(
    drawdowns.merge(
        funds[["amfi_code", "scheme_name"]], on="amfi_code"
    ).sort_values("max_drawdown_pct").round(4)
)

print("Worst drawdown across all schemes:")

display(
    drawdowns.merge(
        funds[["amfi_code", "scheme_name"]], on="amfi_code"
    ).nsmallest(1, "max_drawdown_pct")
)
""")

md("""
## 7. Weighted Fund Scorecard (0-100)

Weights:
- Three-year CAGR: 30%
- Sharpe ratio: 25%
- Annualised Alpha: 20%
- Expense ratio: 15% (lower is better)
- Maximum drawdown: 10% (smaller loss is better)

Each metric is ranked and converted to a 0-100 component score.
The worst rank receives 0 and the best rank receives 100, except
that tied values receive their average rank.

The composite is descriptive and specific to the assignment.
It is not an investment recommendation.
""")

code("""
scorecard = funds[
    ["amfi_code", "scheme_name", "fund_house",
     "category", "plan", "expense_ratio_pct"]
].copy()

scorecard = scorecard.merge(
    cagr.drop(columns=["scheme_name"]),
    on="amfi_code", validate="one_to_one"
)

scorecard = scorecard.merge(
    risk, on="amfi_code", validate="one_to_one"
)

scorecard = scorecard.merge(
    alpha_beta.drop(columns=["scheme_name"]),
    on="amfi_code", validate="one_to_one"
)

scorecard = scorecard.merge(
    drawdowns, on="amfi_code", validate="one_to_one"
)

def rank_to_score(series, higher_is_better=True):
    if series.isna().any():
        raise ValueError("Missing scorecard component values")

    ranks = series.rank(
        method="average",
        ascending=higher_is_better
    )

    return (ranks - 1) / (len(series) - 1) * 100


scorecard["return_score"] = rank_to_score(
    scorecard["cagr_3yr_pct"]
)

scorecard["sharpe_score"] = rank_to_score(
    scorecard["sharpe_ratio"]
)

scorecard["alpha_score"] = rank_to_score(
    scorecard["alpha_annualised_pct"]
)

scorecard["expense_score"] = rank_to_score(
    scorecard["expense_ratio_pct"],
    higher_is_better=False
)

# Drawdowns are negative. A value closer to zero is better.
scorecard["drawdown_score"] = rank_to_score(
    scorecard["max_drawdown_pct"],
    higher_is_better=True
)

scorecard["fund_score"] = (
    0.30 * scorecard["return_score"]
    + 0.25 * scorecard["sharpe_score"]
    + 0.20 * scorecard["alpha_score"]
    + 0.15 * scorecard["expense_score"]
    + 0.10 * scorecard["drawdown_score"]
)

assert scorecard["fund_score"].between(0, 100).all()
assert len(scorecard) == 40

scorecard = scorecard.sort_values(
    ["fund_score", "amfi_code"],
    ascending=[False, True]
).reset_index(drop=True)

scorecard.insert(0, "overall_rank", range(1, len(scorecard) + 1))

display(scorecard[[
    "overall_rank", "amfi_code", "scheme_name",
    "cagr_3yr_pct", "sharpe_ratio", "alpha_annualised_pct",
    "expense_ratio_pct", "max_drawdown_pct", "fund_score"
]].round(4))
""")

md("""
## 8. Benchmark comparison and tracking error

The top five funds are selected using the composite scorecard.

All series are rebased to 100 on the first shared observation
on or after the three-year start date.

Tracking error is calculated using the standard deviation of
fund returns minus benchmark returns, annualised by sqrt(252).
""")

code("""
top5 = scorecard.head(5).copy()

end_date = min(
    nav["date"].max(),
    bench.loc[bench["index_name"] == "NIFTY50", "date"].max(),
    bench.loc[bench["index_name"] == "NIFTY100", "date"].max()
)

start_date = end_date - pd.DateOffset(years=3)

fund_prices = nav.pivot(
    index="date", columns="amfi_code", values="nav"
)

benchmark_prices = bench.pivot(
    index="date", columns="index_name", values="close_value"
)[["NIFTY50", "NIFTY100"]]

comparison = fund_prices[list(top5["amfi_code"])].join(
    benchmark_prices, how="inner"
)

comparison = comparison.loc[
    (comparison.index >= start_date)
    & (comparison.index <= end_date)
].dropna().sort_index()

if len(comparison) < 2:
    raise ValueError("Insufficient benchmark comparison data")

normalised = comparison.div(comparison.iloc[0]).mul(100)

fig, ax = plt.subplots(figsize=(15, 8))

for _, row in top5.iterrows():

    amfi = row["amfi_code"]
    name = row["scheme_name"]

    ax.plot(
        normalised.index,
        normalised[amfi],
        linewidth=1.8,
        label=f'{name} ({amfi})'
    )

ax.plot(
    normalised.index, normalised["NIFTY50"],
    color="#333333", linestyle="--",
    linewidth=2.3, label="Nifty 50"
)

ax.plot(
    normalised.index, normalised["NIFTY100"],
    color="#777777", linestyle=":",
    linewidth=2.3, label="Nifty 100"
)

ax.axhline(100, linewidth=0.6, color="#AAAAAA")
ax.set_title("Top 5 Funds vs Nifty 50 and Nifty 100", fontsize=17)
ax.set_ylabel("Indexed value (starting value = 100)")
ax.set_xlabel("Date")
ax.grid(alpha=0.2)

ax.legend(
    loc="upper center", bbox_to_anchor=(0.5, -0.14),
    ncol=2, fontsize=9, frameon=False
)

fig.tight_layout()

chart_path = REPORTS / "benchmark_comparison.png"
fig.savefig(chart_path, dpi=200, bbox_inches="tight")

plt.show()

print("Chart period:", comparison.index.min(), "to",
      comparison.index.max())
print("Chart saved:", chart_path)

# Tracking error for all 40 funds over the comparison period.
tracking_records = []

for amfi in scorecard["amfi_code"]:

    aligned = fund_prices[[amfi]].join(
        benchmark_prices, how="inner"
    )

    aligned = aligned.loc[
        (aligned.index >= start_date)
        & (aligned.index <= end_date)
    ].dropna().sort_index()

    daily = aligned.pct_change(fill_method=None).dropna()

    tracking_records.append({
        "amfi_code": amfi,
        "tracking_error_nifty50_pct":
            (daily[amfi] - daily["NIFTY50"]).std(ddof=1)
            * np.sqrt(TRADING_DAYS) * 100,
        "tracking_error_nifty100_pct":
            (daily[amfi] - daily["NIFTY100"]).std(ddof=1)
            * np.sqrt(TRADING_DAYS) * 100
    })

tracking = pd.DataFrame(tracking_records)

scorecard = scorecard.merge(
    tracking, on="amfi_code", validate="one_to_one"
)

display(scorecard.head(5)[[
    "overall_rank", "scheme_name", "fund_score",
    "tracking_error_nifty50_pct",
    "tracking_error_nifty100_pct"
]].round(4))
""")

md("""
## 9. Export and validate results
""")

code("""
scorecard.to_csv(DATA / "fund_scorecard.csv", index=False)

required_metrics = [
    "cagr_1yr_pct", "cagr_3yr_pct",
    "sharpe_ratio", "sortino_ratio",
    "alpha_annualised_pct", "beta",
    "max_drawdown_pct", "fund_score",
    "tracking_error_nifty50_pct",
    "tracking_error_nifty100_pct"
]

assert np.isfinite(scorecard[required_metrics].to_numpy()).all()
assert scorecard["amfi_code"].is_unique
assert len(scorecard) == 40
assert len(alpha_beta) == 40
assert len(returns) == 45960
assert scorecard["max_drawdown_pct"].between(-100, 0).all()
assert (REPORTS / "benchmark_comparison.png").exists()

summary = [
    "BLUESTOCK DAY 3 - PERFORMANCE ANALYTICS REPORT",
    "=" * 60,
    f"Funds analysed: {len(scorecard)}",
    f"Observed NAV rows: {len(nav)}",
    f"Valid daily returns: {len(returns)}",
    f"Daily returns above 15% absolute: {(returns.abs() > 0.15).sum()}",
    f"Available 1-year CAGR: {scorecard['cagr_1yr_pct'].notna().sum()}",
    f"Available 3-year CAGR: {scorecard['cagr_3yr_pct'].notna().sum()}",
    f"Available 5-year CAGR: {scorecard['cagr_5yr_pct'].notna().sum()}",
    f"Alpha/Beta records: {len(alpha_beta)}",
    f"Scorecard records: {len(scorecard)}",
    f"Highest fund score: {scorecard['fund_score'].max():.2f}",
    f"Lowest fund score: {scorecard['fund_score'].min():.2f}",
    "",
    "TOP FIVE FUNDS",
    scorecard.head(5)[[
        "overall_rank", "scheme_name", "fund_score"
    ]].round(2).to_string(index=False),
    "",
    "CAGR annualisation: 252 / observed trading intervals.",
    "Five-year CAGR unavailable: insufficient historical NAV coverage.",
    "Reported five-year return retained separately from the source.",
    "Forward-filled NAV records excluded from return calculations.",
    "Risk-free annual rate: 6.5%, as specified in assignment.",
    "",
    "All final validation checks: PASS"
]

report_path = REPORTS / "day3_performance_report.txt"
report_path.write_text("\\n".join(summary), encoding="utf-8")

print("\\n".join(summary))
print("\\nAll Day 3 analytics files exported successfully.")
""")

md("""
## 10. Limitations and interpretation

- Five-year NAV-based CAGR cannot be calculated from the available history.
- The analysis uses supplied historical project data, not verified live NAVs.
- NIFTY100 is used for all Alpha/Beta regressions as instructed, although
  it may not be the most appropriate benchmark for every fund category.
- The scorecard combines funds across categories and does not incorporate
  individual investor objectives.
- The rankings describe the supplied historical dataset and do not predict
  future performance.
""")

nb.cells = cells

nb.metadata = {
    "kernelspec": {
        "display_name": "Python (Bluestock)",
        "language": "python",
        "name": "bluestock"
    },
    "language_info": {
        "name": "python"
    }
}

nbf.write(nb, str(NOTEBOOK))

print("Notebook created:", NOTEBOOK)
