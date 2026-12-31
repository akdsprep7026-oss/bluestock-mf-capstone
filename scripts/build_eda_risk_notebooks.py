"""Create and execute Bluestock Day 4/5 notebooks from Day 2/3 deliverables.
Run from project root: python scripts/build_eda_risk_notebooks.py
"""
from pathlib import Path
import argparse, json, os, sys
import nbformat as nbf
from nbclient import NotebookClient

parser = argparse.ArgumentParser()
parser.add_argument("--project-root", type=Path, default=Path.cwd())
parser.add_argument("--kernel", default="bluestock")
parser.add_argument("--static-test", action="store_true", help=argparse.SUPPRESS)
args = parser.parse_args()
ROOT = args.project_root.resolve()
DATA = ROOT / "data" / "processed"
for filename in ["01_fund_master.csv", "02_nav_history.csv", "03_aum_by_fund_house.csv",
                 "04_monthly_sip_inflows.csv", "05_category_inflows.csv",
                 "06_industry_folio_count.csv", "07_scheme_performance.csv",
                 "08_investor_transactions.csv", "09_portfolio_holdings.csv",
                 "10_benchmark_indices.csv", "fund_scorecard.csv"]:
    if not (DATA / filename).is_file():
        raise FileNotFoundError(f"Missing required existing file: {DATA / filename}")
for folder in ["notebooks", "scripts", "reports/eda_charts", "reports/advanced_charts"]:
    (ROOT / folder).mkdir(parents=True, exist_ok=True)
if args.static_test:
    os.environ["BLUESTOCK_STATIC_TEST"] = "1"

COMMON = r'''
from pathlib import Path
import os, json, sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
from IPython.display import display

ROOT = Path.cwd()
if not (ROOT / "data/processed").exists():
    ROOT = ROOT.parent
DATA = ROOT / "data/processed"
REPORTS = ROOT / "reports"
sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams.update({"figure.dpi": 105, "axes.titleweight":"bold",
                     "axes.spines.top":False, "axes.spines.right":False})
P = "#087E8B"
def load(name):
    return pd.read_csv(DATA / name)
def dates(frame, col):
    result = pd.to_datetime(frame[col], errors="raise")
    if result.isna().any():
        raise ValueError(f"Missing dates: {col}")
    return result
funds = load("01_fund_master.csv")
nav = load("02_nav_history.csv")
nav["date"] = dates(nav, "date")
nav = nav[nav["is_forward_filled"].eq(0)].sort_values(["amfi_code","date"]).copy()
assert nav["nav"].gt(0).all() and np.isfinite(nav["nav"]).all()
assert not nav.duplicated(["amfi_code","date"]).any()
assert nav.amfi_code.nunique() == 40
prices = nav.pivot(index="date", columns="amfi_code", values="nav").sort_index()
assert not prices.isna().any().any(), "Observed NAV calendars differ; check alignment"
returns = prices.pct_change(fill_method=None).dropna()
assert returns.shape == (1149,40)
assert np.isfinite(returns).all().all()
fund_names = funds.set_index("amfi_code")["scheme_name"].to_dict()
score = load("fund_scorecard.csv").sort_values("overall_rank")
assert score.amfi_code.is_unique and set(score.amfi_code) == set(prices.columns)
tx = load("08_investor_transactions.csv")
tx["transaction_date"] = dates(tx,"transaction_date")
assert tx.amount_inr.gt(0).all() and set(tx.transaction_type) <= {"SIP","Lumpsum","Redemption"}
tx = tx.sort_values(["investor_id","transaction_date"],kind="stable")
sip_tx = tx[tx.transaction_type.eq("SIP")].copy()
hold = load("09_portfolio_holdings.csv")
hold["portfolio_date"] = dates(hold,"portfolio_date")
equity_codes = set(funds.loc[funds.category.eq("Equity"),"amfi_code"])
hold = hold[hold.amfi_code.isin(equity_codes)].copy()
# Latest available snapshot within each fund; do not mix holding dates.
hold = hold[hold.portfolio_date.eq(hold.groupby("amfi_code").portfolio_date.transform("max"))]
assert hold.weight_pct.ge(0).all() and hold.groupby("amfi_code").weight_pct.sum().gt(0).all()
sector = hold.groupby(["amfi_code","sector"],as_index=False).weight_pct.sum()
sector["weight_fraction"] = sector.weight_pct / sector.groupby("amfi_code").weight_pct.transform("sum")
assert np.allclose(sector.groupby("amfi_code").weight_fraction.sum(),1)
def save(fig, name):
    path = CHARTS / name
    fig.tight_layout()
    fig.savefig(path, dpi=170, bbox_inches="tight",facecolor="white")
    plt.show()
    plt.close(fig)
    assert path.stat().st_size > 0
    return path
print(f"Funds: {prices.shape[1]}; observed NAV rows: {len(nav):,}; returns: {returns.size:,}")
'''

EDA = [
("md", """# Day 4 | Exploratory Data Analysis
Analyze supplied NAV, industry and investor data. Observed NAV only; source-reported data are not current market data. Each chart has a PNG export; Plotly charts have interactive notebook versions and visually equivalent Matplotlib PNGs. AUM uses the last available reporting date in each year, not a sum of snapshots. Demographics use unique investors; amounts use SIP transactions."""),
("code", COMMON + r'''
CHARTS = REPORTS / "eda_charts"
CHARTS.mkdir(exist_ok=True)
STATIC_TEST = os.getenv("BLUESTOCK_STATIC_TEST") == "1"
if not STATIC_TEST:
    import plotly.express as px
    import plotly.graph_objects as go
    # Self-contained notebook output (no Kaleido/Chrome required).
    import plotly.io as pio
    pio.renderers.default = "notebook"
def plotly_show(fig):
    fig.show()
bench = load("10_benchmark_indices.csv")
bench["date"] = dates(bench,"date")
nifty = bench[bench.index_name.eq("NIFTY50")].set_index("date").close_value.sort_index()
y2023 = nifty.loc["2023"]
y2024 = nifty.loc["2024"]
year23 = (y2023.iloc[-1]/nifty.loc[:"2022"].iloc[-1]-1)*100
dd24 = y2024 / y2024.cummax() - 1
trough24 = dd24.idxmin()
peak24 = y2024.loc[:trough24].idxmax()
print(f"NIFTY50 2023 return: {year23:.2f}%; 2024 within-year drawdown: {dd24.min()*100:.2f}%")
'''),
("md", "## 1. NAV trends | actual NAV and rebased values\n2023 is shaded as a full-year comparison window; the highlighted 2024 correction is the measured NIFTY50 peak-to-trough period from the supplied data. A benchmark correction does not mean every scheme declined."),
("code", r'''
def shade(ax):
    ax.axvspan(pd.Timestamp("2023-01-01"),pd.Timestamp("2023-12-31"),color="#73BF92",alpha=.15,label="2023 window")
    ax.axvspan(peak24,trough24,color="#E38484",alpha=.20,label="2024 Nifty 50 drawdown")
    ax.legend(loc="upper left", fontsize=8)
fig,ax=plt.subplots(figsize=(13,6))
for c in prices: ax.plot(prices.index,prices[c],lw=.8,alpha=.72)
shade(ax)
ax.set(title="Daily observed NAV | 40 schemes",ylabel="NAV (INR per unit)",xlabel="Date")
save(fig,"01_nav_trends.png")
if not STATIC_TEST:
    fig=go.Figure()
    for c in prices:
        fig.add_trace(go.Scatter(x=prices.index,y=prices[c],name=f"{fund_names[c]} ({c})",mode="lines"))
    fig.add_vrect(x0="2023-01-01",x1="2023-12-31",fillcolor="green",opacity=.12,line_width=0)
    fig.add_vrect(x0=peak24.strftime("%Y-%m-%d"),x1=trough24.strftime("%Y-%m-%d"),fillcolor="red",opacity=.12,line_width=0)
    fig.update_layout(title="Observed NAV | all 40 schemes (2023 green, 2024 correction red)",
                      yaxis_title="NAV (INR per unit)",height=680,hovermode="closest")
    plotly_show(fig)
indexed=prices.div(prices.iloc[0]).mul(100)
fig,ax=plt.subplots(figsize=(13,6))
for c in indexed: ax.plot(indexed.index,indexed[c],lw=.8,alpha=.8)
shade(ax); ax.axhline(100,color="grey",lw=.8)
ax.set(title="Rebased NAV | all 40 schemes (start = 100)",ylabel="Index value",xlabel="Date")
save(fig,"02_nav_rebased.png")
if not STATIC_TEST:
    fig=go.Figure()
    for c in indexed:
        fig.add_trace(go.Scatter(x=indexed.index,y=indexed[c],name=fund_names[c],mode="lines"))
    fig.update_layout(title="Rebased NAV | all 40 schemes",yaxis_title="Base = 100",height=640)
    plotly_show(fig)
'''),
("md","## 2. AUM by fund house\nStocks of assets are measured using latest available snapshot each calendar year. Units: lakh crore INR."),
("code",r'''
aum=load("03_aum_by_fund_house.csv")
aum["date"]=dates(aum,"date")
aum["year"]=aum.date.dt.year
annual=aum.sort_values("date").drop_duplicates(["fund_house","year"],keep="last")
assert len(annual)==40
order=annual[annual.year.eq(2025)].sort_values("aum_lakh_crore",ascending=False).fund_house.tolist()
fig,ax=plt.subplots(figsize=(13,6.8))
sns.barplot(data=annual,x="fund_house",y="aum_lakh_crore",hue="year",order=order,ax=ax)
ax.tick_params(axis="x",rotation=35)
for lab in ax.get_xticklabels(): lab.set_ha("right")
sbi=annual[(annual.fund_house=="SBI Mutual Fund")&(annual.year==2025)].iloc[0]
ax.annotate(f"SBI: {sbi.aum_lakh_crore:.2f} lakh Cr (2025)",xy=(0.3,sbi.aum_lakh_crore),
            xytext=(1.2,sbi.aum_lakh_crore+0.4),arrowprops={"arrowstyle":"->"},
            bbox={"facecolor":"white","edgecolor":"none","alpha":.9})
ax.set_ylim(0,annual.aum_lakh_crore.max()*1.20)
ax.set(title="Fund-house AUM | latest available snapshot per year",xlabel="",ylabel="AUM (INR lakh crore)")
save(fig,"03_aum_grouped.png")
display(annual.pivot(index="fund_house",columns="year",values="aum_lakh_crore").round(2))
'''),
("md","## 3. SIP inflow time series and year-on-year growth"),
("code",r'''
monthly=load("04_monthly_sip_inflows.csv")
monthly["month"]=dates(monthly,"month")
monthly=monthly.sort_values("month")
peak_sip=monthly.loc[monthly.sip_inflow_crore.idxmax()]
fig,ax=plt.subplots(figsize=(11,5))
ax.plot(monthly.month,monthly.sip_inflow_crore,color=P,lw=2.5,marker="o",ms=3)
ax.annotate(f"Peak: {peak_sip.sip_inflow_crore:,.0f} Cr\n{peak_sip.month:%b %Y}",
            xy=(peak_sip.month,peak_sip.sip_inflow_crore),xytext=(-125,-45),
            textcoords="offset points",arrowprops={"arrowstyle":"->"},
            bbox={"facecolor":"white","edgecolor":"none","alpha":.9})
ax.set(title="Monthly SIP inflows | Jan 2022â€“Dec 2025",ylabel="INR crore",xlabel="Month")
save(fig,"04_sip_inflows.png")
if not STATIC_TEST:
    fig=px.line(monthly,x="month",y="sip_inflow_crore",markers=True,title="Monthly SIP inflows (INR crore)")
    fig.add_annotation(x=peak_sip.month,y=peak_sip.sip_inflow_crore,
                       text=f"Peak {peak_sip.sip_inflow_crore:,.0f} Cr ({peak_sip.month:%b %Y})",
                       showarrow=True,ax=-110,ay=45)
    plotly_show(fig)
fig,ax=plt.subplots(figsize=(11,4.5))
ax.plot(monthly.month,monthly.yoy_growth_pct,color="#7655A4",marker="o",ms=3)
ax.axhline(0,color="grey",lw=.8); ax.set(title="Reported monthly SIP YoY growth",ylabel="Growth (%)",xlabel="Month")
save(fig,"05_sip_yoy.png")
'''),
("md","## 4. Category net inflow heatmap\nUse the supplied 12-month coverage only. Negative values are outflows; missing periods are not zeros."),
("code",r'''
cat=load("05_category_inflows.csv")
heat=cat.pivot(index="category",columns="month",values="net_inflow_crore").sort_index(axis=1)
fig,ax=plt.subplots(figsize=(13,7))
sns.heatmap(heat,cmap="RdBu_r",center=0,linewidths=.3,cbar_kws={"label":"Net inflow (INR crore)"},ax=ax)
ax.set(title="Monthly net inflows by category",xlabel="Month",ylabel="Category")
save(fig,"06_category_heatmap.png")
fig,ax=plt.subplots(figsize=(10,6))
totcat=cat.groupby("category").net_inflow_crore.sum().sort_values()
ax.barh(totcat.index,totcat.values,color=[P if x>=0 else "#BC4F4F" for x in totcat])
ax.axvline(0,color="grey",lw=.8); ax.set(title="Net inflow by category | supplied period",xlabel="INR crore")
save(fig,"07_category_total.png")
'''),
("md","## 5. Investor demographics\nUnique investors, not transaction counts, for demographic distributions. SIP amounts reflect individual SIP transactions. The dataset has stable demographic attributes per investor."),
("code",r'''
cols=["age_group","gender","city_tier","state"]
assert not tx.groupby("investor_id")[cols].nunique().gt(1).any().any()
people=tx.drop_duplicates("investor_id",keep="first")
age_order=["18-25","26-35","36-45","46-55","56+"]
age=people.age_group.value_counts().reindex(age_order)
def pie(values,title,name):
    fig,ax=plt.subplots(figsize=(7,5.5))
    ax.pie(values.values,labels=values.index,autopct="%1.1f%%",startangle=90,
           wedgeprops={"edgecolor":"white"})
    ax.set_title(title)
    save(fig,name)
pie(age,"Age distribution | unique investors","08_age_pie.png")
fig,ax=plt.subplots(figsize=(10,5.5))
sns.boxplot(data=sip_tx,x="age_group",y="amount_inr",order=age_order,color="#75B6BD",ax=ax)
ax.set(title="SIP transaction amount by age group",xlabel="Age group",ylabel="Amount (INR)")
save(fig,"09_sip_age_boxplot.png")
gender=people.gender.value_counts()
pie(gender,"Gender distribution | unique investors","10_gender_pie.png")
age_median=sip_tx.groupby("age_group").amount_inr.median().reindex(age_order)
fig,ax=plt.subplots(figsize=(10,5))
sns.barplot(x=age_median.index,y=age_median.values,color=P,ax=ax)
ax.set(title="Median SIP transaction amount by age",ylabel="INR",xlabel="Age group")
save(fig,"11_median_sip_age.png")
'''),
("md","## 6. Geographic distribution"),
("code",r'''
state_sip=sip_tx.groupby("state").amount_inr.sum().sort_values()
fig,ax=plt.subplots(figsize=(10,6.5))
ax.barh(state_sip.index,state_sip.values/1e7,color=P)
ax.set(title="Total SIP transaction amount by state",xlabel="INR crore",ylabel="")
save(fig,"12_state_sip.png")
tier=people.city_tier.value_counts()
pie(tier,"T30 vs B30 | unique investors","13_city_tier_pie.png")
'''),
("md","## 7. Folio growth milestones\nOnly recorded months are shown; line segments connect observations and do not create additional data."),
("code",r'''
folios=load("06_industry_folio_count.csv")
folios["month"]=dates(folios,"month"); folios=folios.sort_values("month")
fig,ax=plt.subplots(figsize=(11,5.5))
ax.plot(folios.month,folios.total_folios_crore,color=P,marker="o",lw=2)
milestones=[folios.iloc[0]]
for threshold in [15,20,25]:
    reached=folios[folios.total_folios_crore.ge(threshold)]
    if not reached.empty: milestones.append(reached.iloc[0])
milestones.append(folios.iloc[-1])
for j,row in enumerate(milestones):
    ax.annotate(f"{row.total_folios_crore:.2f} Cr",
        (row.month,row.total_folios_crore),xytext=(0,12 if j%2==0 else -18),
        textcoords="offset points",ha="center",fontsize=8)
ax.set(title="Industry folios | supplied observations",ylabel="Folios (crore)",xlabel="Month")
save(fig,"14_folio_growth.png")
'''),
("md","## 8. Daily return correlation | 10 selected funds\nWe select the top 10 composite-scored schemes deterministically. Pearson correlation uses paired observed returns (not NAV levels or weekend carry-forwards)."),
("code",r'''
sel=score.head(10).amfi_code.tolist()
corr=returns[sel].corr()
corr.index=corr.index.astype(str); corr.columns=corr.columns.astype(str)
fig,ax=plt.subplots(figsize=(9,7.5))
sns.heatmap(corr,annot=True,fmt=".2f",vmin=-1,vmax=1,center=0,cmap="vlag",square=True,ax=ax)
ax.set(title="Daily return Pearson correlation | top 10 scorecard schemes")
save(fig,"15_return_correlation.png")
display(score.head(10)[["overall_rank","amfi_code","scheme_name"]])
'''),
("md","## 9. Sector allocation across equity funds\nEqual-weight average of each fund's sector-normalised holding weights, not AUM-weighted industry exposure. If a sector is absent from a fund's supplied holdings its portfolio weight is zero for this calculation."),
("code",r'''
sec_wide=sector.pivot(index="amfi_code",columns="sector",values="weight_fraction").fillna(0)
alloc=sec_wide.mean().sort_values(ascending=False)*100
assert np.isclose(alloc.sum(),100)
fig,ax=plt.subplots(figsize=(10,7))
wedges,_=ax.pie(alloc.values,startangle=90,wedgeprops={"width":.43,"edgecolor":"white"},labels=None)
ax.legend(wedges,[f"{k}: {v:.1f}%" for k,v in alloc.items()],loc="center left",bbox_to_anchor=(1,.5),fontsize=9)
ax.set_title(f"Equal-weight equity sector allocation | {len(sec_wide)} funds")
save(fig,"16_sector_donut.png")
'''),
("md","## 10. Additional transaction analysis"),
("code",r'''
monthly_tx=tx.assign(month=tx.transaction_date.dt.to_period("M").astype(str)).groupby(["month","transaction_type"]).amount_inr.sum().unstack(fill_value=0)/1e7
fig,ax=plt.subplots(figsize=(12,5.5))
monthly_tx.plot(kind="line",marker="o",ms=3,ax=ax)
ax.set(title="Monthly gross transaction amounts by type",ylabel="INR crore",xlabel="Month")
ax.tick_params(axis="x",rotation=35)
save(fig,"17_monthly_transaction_trends.png")
'''),
("md","## Key findings (generated from the dataset)"),
("code",r'''
corr_pairs=corr.where(np.triu(np.ones(corr.shape,dtype=bool),k=1)).stack()
best_pair=corr_pairs.idxmax()
findings=[
f"The supplied NIFTY50 gained {year23:.2f}% in 2023 and recorded a {dd24.min()*100:.2f}% within-2024 drawdown ({peak24:%d %b}â€“{trough24:%d %b %Y}); individual NAV patterns differ (Charts 01â€“02).",
f"SBI leads the 2025 AUM snapshot at INR {sbi.aum_lakh_crore:.2f} lakh crore, versus {annual[(annual.fund_house=='SBI Mutual Fund')&(annual.year==2022)].aum_lakh_crore.iloc[0]:.2f} in the latest 2022 snapshot (Chart 03).",
f"SIP inflow peaks at INR {peak_sip.sip_inflow_crore:,.0f} crore in {peak_sip.month:%B %Y}, the highest in the supplied 48 months (Chart 04).",
f"{totcat.idxmax()} has the largest cumulative net inflow in the supplied category period, INR {totcat.max():,.0f} crore (Charts 06â€“07).",
f"The {age.idxmax()} age band is largest among {len(people):,} unique investors ({age.max()/len(people)*100:.1f}%); {age_median.idxmax()} has the highest median SIP ticket (Charts 08â€“09, 11).",
f"{gender.idxmax()} accounts for {gender.max()/len(people)*100:.1f}% of unique investors in the dataset (Chart 10).",
f"{state_sip.idxmax()} has the largest total observed SIP amount, INR {state_sip.max()/1e7:.2f} crore; {tier.idxmax()} represents {tier.max()/len(people)*100:.1f}% of unique investors (Charts 12â€“13).",
f"Observed industry folios rise from {folios.total_folios_crore.iloc[0]:.2f} to {folios.total_folios_crore.iloc[-1]:.2f} crore, an increase of {(folios.total_folios_crore.iloc[-1]/folios.total_folios_crore.iloc[0]-1)*100:.1f}% (Chart 14).",
f"The largest off-diagonal correlation among the selected ten schemes is {corr_pairs.max():.3f} for AMFI codes {best_pair[0]} and {best_pair[1]}; correlation does not imply causation (Chart 15).",
f"{alloc.idxmax()} is the largest average sector allocation at {alloc.max():.2f}% across the {len(sec_wide)} equity schemes with holdings (Chart 16)."
]
expected=[f"{i:02d}_" for i in range(1,18)]
assert all(any(CHARTS.glob(prefix+"*.png")) for prefix in expected)
assert len(findings)==10
print("INSIGHTS_JSON:"+json.dumps(findings))
print("EDA checks PASS | 17 PNG charts | 10 findings")
''')
]

RECOMMENDER = r'''"""Historical assignment screener; not personal investment advice."""
from pathlib import Path
import argparse
import pandas as pd

def recommend(risk_appetite, project_root=None):
    """Rank up to three exact-grade funds by historical Sharpe ratio."""
    root = Path(project_root) if project_root else Path(__file__).resolve().parents[1]
    risk = risk_appetite.strip().title()
    if risk not in {"Low", "Moderate", "High"}:
        raise ValueError("Risk appetite must be Low, Moderate or High.")
    score = pd.read_csv(root / "data/processed/fund_scorecard.csv")
    perf = pd.read_csv(root / "data/processed/07_scheme_performance.csv")
    df = score.merge(perf[["amfi_code", "risk_grade"]], on="amfi_code", validate="one_to_one")
    # Exact grade matches; Moderately High and Very High are not silently included.
    return (df[df.risk_grade.eq(risk)]
            .sort_values(["sharpe_ratio","amfi_code"],ascending=[False,True])
            .head(3)[["amfi_code","scheme_name","risk_grade","sharpe_ratio"]]
            .reset_index(drop=True))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Historical fund ranking exercise")
    parser.add_argument("risk", nargs="?", choices=["Low","Moderate","High"])
    args = parser.parse_args()
    risk = args.risk or input("Enter risk appetite (Low / Moderate / High): ")
    print("Historical assignment screening only; not a personal investment recommendation.")
    print(recommend(risk).round(4).to_string(index=False))
'''
(ROOT/"scripts/recommender.py").write_text(RECOMMENDER,encoding="utf-8")

ADV = [
("md","""# Day 5 | Advanced Analytics and Risk Metrics
This notebook extends Day 3's observed-return series. Historical VaR/CVaR are daily, non-parametric tail statistics, not guarantees. Rolling Sharpe follows the requested no-risk-free-subtraction formula; it is distinct from Day 3's excess-return Sharpe. Investor cohorts refer to first **observed** transaction year; HHI is computed from sector weights. Recommendation is a historical screening demonstration, not personalised investment advice."""),
("code", COMMON + r'''
CHARTS=REPORTS/"advanced_charts"
CHARTS.mkdir(exist_ok=True)
TRADING_DAYS=252
'''),
("md","## 1. Historical 95% VaR and CVaR\nVaR threshold = empirical 5th percentile return; CVaR = mean of all returns at or below the threshold. Signed return fields and positive loss-convention fields are both shown."),
("code",r'''
risk=[]
for code in returns:
    r=returns[code]
    q=r.quantile(.05)
    tail=r[r<=q]
    risk.append({"amfi_code":code,"scheme_name":fund_names[code],
                 "observations":len(r),"tail_observations":len(tail),
                 "var_95_return_pct":q*100,"cvar_95_return_pct":tail.mean()*100,
                 "var_95_loss_pct":-q*100,"cvar_95_loss_pct":-tail.mean()*100})
var=pd.DataFrame(risk).sort_values("var_95_loss_pct",ascending=False)
assert len(var)==40 and (var.cvar_95_return_pct<=var.var_95_return_pct+1e-10).all()
var.to_csv(DATA/"var_cvar_report.csv",index=False)
display(var.round(4))
fig,ax=plt.subplots(figsize=(12,7))
topvar=var.head(10).set_index("amfi_code")[["var_95_loss_pct","cvar_95_loss_pct"]]
topvar.plot.barh(ax=ax,color=["#087E8B","#C96F45"])
ax.invert_yaxis();ax.set(title="Worst 10 daily historical tail-loss estimates",xlabel="Loss (%)",ylabel="AMFI code")
save(fig,"01_var_cvar.png")
'''),
("md","## 2. Rolling 90-observation Sharpe (zero-rate convention)\nFormula = mean return over previous 90 observed trading days / sample std over those days Ã— sqrt(252). First 89 windows unavailable. Five funds selected by Day 3 composite rank."),
("code",r'''
key=score.head(5).amfi_code.tolist()
r90=returns[key].rolling(90,min_periods=90)
roll=r90.mean().div(r90.std(ddof=1).replace(0,np.nan))*np.sqrt(TRADING_DAYS)
assert roll.notna().sum().eq(len(returns)-89).all()
fig,ax=plt.subplots(figsize=(13,6))
for c in key: ax.plot(roll.index,roll[c],label=f"{c} â€“ {fund_names[c]}",lw=1.6)
ax.axhline(0,color="grey",lw=.8)
ax.set(title="Rolling 90-trading-day Sharpe | zero-rate convention",ylabel="Annualised ratio",xlabel="Date")
ax.legend(loc="upper center",bbox_to_anchor=(.5,-.15),ncol=2,fontsize=8)
save(fig,"rolling_sharpe_chart.png")
# Requested file also at the reports root.
import shutil
shutil.copy2(CHARTS/"rolling_sharpe_chart.png",REPORTS/"rolling_sharpe_chart.png")
roll.to_csv(DATA/"rolling_sharpe_90d.csv",index_label="date")
'''),
("md","## 3. Investor cohort analysis\nDefine cohort from first observed transaction of any type. Gross invested = SIP + Lumpsum (exclude Redemption); fund preference = most common purchase by transaction count, ties resolved by AMFI code. Average SIP amount is per SIP transaction; cohorts are not equally aged."),
("code",r'''
cohort_year=tx.groupby("investor_id").transaction_date.min().dt.year
t=tx.assign(cohort_year=tx.investor_id.map(cohort_year))
purchases=t[t.transaction_type.isin(["SIP","Lumpsum"])]
sips=t[t.transaction_type.eq("SIP")]
pref=(purchases.groupby(["cohort_year","amfi_code"]).size().rename("purchase_count")
      .reset_index().sort_values(["cohort_year","purchase_count","amfi_code"],
                                ascending=[True,False,True]).drop_duplicates("cohort_year"))
cohort=pd.DataFrame({"investors":t.groupby("cohort_year").investor_id.nunique(),
                     "avg_sip_amount_inr":sips.groupby("cohort_year").amount_inr.mean(),
                     "total_invested_inr":purchases.groupby("cohort_year").amount_inr.sum(),
                     "redemptions_inr":t[t.transaction_type.eq("Redemption")].groupby("cohort_year").amount_inr.sum()}).reset_index()
cohort=cohort.merge(pref,on="cohort_year",how="left",validate="one_to_one")
cohort["top_fund_preference"]=cohort.amfi_code.map(fund_names)
cohort["net_invested_inr"]=cohort.total_invested_inr-cohort.redemptions_inr.fillna(0)
assert cohort.investors.sum()==tx.investor_id.nunique()
assert np.isclose(cohort.total_invested_inr.sum(),purchases.amount_inr.sum())
cohort.to_csv(DATA/"investor_cohort_report.csv",index=False)
display(cohort.round(2))
fig,ax=plt.subplots(figsize=(8,5))
sns.barplot(data=cohort,x="cohort_year",y=cohort.total_invested_inr/1e7,color=P,ax=ax)
ax.set(title="Observed gross investments by first-transaction cohort",xlabel="Cohort year",ylabel="INR crore")
save(fig,"03_cohort_invested.png")
'''),
("md","## 4. SIP continuity\nEligible investors have 6+ SIP transactions. Deduplicate same-day dates for spacing, then compute the mean gap in calendar days. Mark average gap >35 days as at-risk; an investor with fewer than two distinct dates is unclassifiable. This is a heuristic, not verified churn."),
("code",r'''
sip_count=sip_tx.groupby("investor_id").size()
eligible=sip_count[sip_count.ge(6)]
unique_dates=sip_tx[["investor_id","transaction_date"]].drop_duplicates().sort_values(["investor_id","transaction_date"])
unique_dates["gap_days"]=unique_dates.groupby("investor_id").transaction_date.diff().dt.days
gap=unique_dates.groupby("investor_id").gap_days.mean()
continuity=pd.DataFrame({"sip_transaction_count":eligible,"avg_gap_days":gap.reindex(eligible.index)}).reset_index()
continuity["continuity_status"]=np.where(continuity.avg_gap_days.isna(),"Unclassifiable",
                              np.where(continuity.avg_gap_days.gt(35),"At-risk","Continuous"))
classifiable=continuity[continuity.continuity_status.ne("Unclassifiable")]
assert not classifiable.empty
continuity_rate=100*classifiable.continuity_status.eq("Continuous").mean()
at_risk=classifiable.continuity_status.eq("At-risk").sum()
continuity.to_csv(DATA/"sip_continuity_report.csv",index=False)
display(continuity.continuity_status.value_counts().rename("investors"))
print(f"Eligible: {len(continuity)}; classifiable: {len(classifiable)}; continuity rate: {continuity_rate:.2f}%")
fig,ax=plt.subplots(figsize=(9,5))
sns.histplot(data=classifiable,x="avg_gap_days",bins=30,color=P,ax=ax)
ax.axvline(35,color="#C44E52",linestyle="--",label="35-day risk threshold")
ax.legend();ax.set(title="Mean gap between distinct SIP dates",xlabel="Calendar days",ylabel="Investors")
save(fig,"04_sip_continuity.png")
'''),
("md","## 5. Historical fund screener\nAccept exact source performance risk_grade values Low, Moderate or High. Other labels (Moderately High, Very High) are excluded unless a separate mapping is explicitly authorised. Rank by Day 3 excess-return Sharpe, descending; return at most three funds. Do not interpret this as suitability advice."),
("code",r'''
sys.path.insert(0,str(ROOT/"scripts"))
from recommender import recommend
for risk_level in ["Low","Moderate","High"]:
    print(risk_level)
    result=recommend(risk_level,ROOT)
    assert result.risk_grade.eq(risk_level).all() and len(result)==3
    display(result.round(4))
'''),
("md","## 6. Sector concentration (HHI)\nAggregate holding weights by sector per equity fund, normalise to total portfolio weight 1, then sum squared sector fractions. HHI is in [0,1]; multiply by 10,000 for HHI points. Higher values mean greater sector concentration (not security concentration)."),
("code",r'''
hhi=(sector.assign(squared=sector.weight_fraction**2)
      .groupby("amfi_code").agg(sector_hhi=("squared","sum"),
          sectors=("sector","nunique"),
          largest_sector_weight=("weight_fraction","max")).reset_index())
hhi["hhi_points"]=hhi.sector_hhi*10000
hhi["scheme_name"]=hhi.amfi_code.map(fund_names)
hhi=hhi.sort_values("sector_hhi",ascending=False)
assert hhi.sector_hhi.between(0,1+1e-10).all()
assert set(hhi.amfi_code)==equity_codes
hhi.to_csv(DATA/"sector_hhi_report.csv",index=False)
display(hhi.round(4))
fig,ax=plt.subplots(figsize=(10,9))
plot=hhi.sort_values("sector_hhi")
ax.barh(plot.amfi_code.astype(str),plot.sector_hhi,color=P)
ax.set(title="Sector allocation concentration | equity funds",xlabel="Sector HHI (0-1)",ylabel="AMFI code")
save(fig,"05_sector_hhi.png")
'''),
("md","## Five advanced findings (generated from calculations)"),
("code",r'''
worst=var.iloc[0]; tail=var.sort_values("cvar_95_loss_pct",ascending=False).iloc[0]
largest=cohort.loc[cohort.total_invested_inr.idxmax()]
latest=roll.iloc[-1].idxmax()
concentrated=hhi.iloc[0]
findings=[
f"{worst.scheme_name} ({worst.amfi_code}) has the largest daily 95% historical VaR loss estimate ({worst.var_95_loss_pct:.2f}%); {tail.scheme_name} has the largest CVaR loss estimate ({tail.cvar_95_loss_pct:.2f}%) (Chart 01).",
f"At {roll.index[-1]:%d %b %Y}, {fund_names[latest]} has the highest rolling 90-trading-day zero-rate Sharpe ({roll.iloc[-1][latest]:.2f}) among the five selected funds (rolling Sharpe chart).",
f"The {int(largest.cohort_year)} first-observed-transaction cohort has the largest recorded gross investment, INR {largest.total_invested_inr/1e7:.2f} crore; different cohort follow-up lengths prevent a fair per-year comparison (Chart 03).",
f"Among {len(classifiable):,} classifiable investors with 6+ SIP transactions, {continuity_rate:.2f}% have average gaps of 35 days or less; {at_risk:,} exceed the threshold (Chart 04).",
f"{concentrated.scheme_name} ({concentrated.amfi_code}) has the highest sector HHI among {len(hhi)} equity schemes, {concentrated.sector_hhi:.3f} ({concentrated.hhi_points:.0f} points) (Chart 05)."
]
assert len(findings)==5
assert (REPORTS/"rolling_sharpe_chart.png").exists()
print("INSIGHTS_JSON:"+json.dumps(findings))
print(f"Advanced checks PASS | {len(var)} VaR/CVaR rows | {len(hhi)} equity HHIs | {len(continuity)} SIP-eligible investors")
''')
]

def build(name, cells, expected_insights, report_name):
    """Execute a notebook, collect findings, and save the notebook and report."""
    nb = nbf.v4.new_notebook()
    nb.cells = [nbf.v4.new_markdown_cell(t.strip()) if kind=="md"
                else nbf.v4.new_code_cell(t.strip()) for kind,t in cells]
    nb.metadata.kernelspec={"display_name":"Python (Bluestock)","language":"python","name":args.kernel}
    nb.metadata.language_info={"name":"python"}
    dest=ROOT/"notebooks"/name
    nbf.write(nb,str(dest))
    print(f"Executing {name}...",flush=True)
    client=NotebookClient(nb,timeout=900,kernel_name=args.kernel,
                          resources={"metadata":{"path":str(ROOT)}})
    client.execute()
    found=None; lines=[]
    for cell in nb.cells:
        for output in cell.get("outputs",[]):
            if output.get("output_type")=="stream":
                for line in output.get("text","").splitlines():
                    if line.startswith("INSIGHTS_JSON:"):
                        found=json.loads(line.split(":",1)[1])
                    elif "checks PASS" in line:
                        lines.append(line)
    if found is None or len(found)!=expected_insights:
        raise RuntimeError(f"Missing expected findings for {name}")
    for i,insight in enumerate(found,1):
        nb.cells.append(nbf.v4.new_markdown_cell(f"**Finding {i}.** {insight}"))
    nbf.validate(nb)
    nbf.write(nb,str(dest))
    (ROOT/"reports"/report_name).write_text("\n".join(
        [name,*lines,"",*[f"{i}. {x}" for i,x in enumerate(found,1)]]
    ),encoding="utf-8")
    print("\n".join(lines),flush=True)
    for i,insight in enumerate(found,1): print(f"{i}. {insight}")

build("03_eda_analysis.ipynb",EDA,10,"day4_eda_report.txt")
build("05_advanced_analytics.ipynb",ADV,5,"day5_advanced_report.txt")
print("DAY 4 + DAY 5 COMPLETE. Review the two reports and charts before committing.")

