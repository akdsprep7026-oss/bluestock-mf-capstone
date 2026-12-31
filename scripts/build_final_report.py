"""Regenerate the 18-page capstone report from the validated analytics and actual Desktop exports."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from PIL import Image
from matplotlib import get_data_path
import pandas as pd
from xml.sax.saxutils import escape

R=Path(__file__).resolve().parents[1]; O=R/'reports/Final_Report.pdf'
F=str(Path(get_data_path()) / 'fonts' / 'ttf') + '/'
for name,loc in [('Body','DejaVuSans.ttf'),('Bold','DejaVuSans-Bold.ttf')]:pdfmetrics.registerFont(TTFont(name,F+loc))
pdfmetrics.registerFontFamily('Body',normal='Body',bold='Bold',italic='Body',boldItalic='Bold')
W,H=A4; M=44; CW=W-2*M
c=canvas.Canvas(str(O),pagesize=A4);c.setTitle('Bluestock Mutual Fund Analytics | Final Capstone Report');c.setAuthor('Ayushkumar Upadhyay')
navy='#162B50'; blue='#2268BD'; teal='#087E8B'; muted='#526477'; light='#EAF2F9'; ink='#182D43'; grey='#D5E1EA'
page=0;y=0
def rect(x,top,w,h,color,stroke=None):
 c.setFillColor(colors.HexColor(color));c.setStrokeColor(colors.HexColor(stroke or color));c.rect(x,H-top-h,w,h,fill=1,stroke=bool(stroke))
def line(x,top,t,sz=10,color=ink,font='Body'):
 c.setFillColor(colors.HexColor(color));c.setFont(font,sz);c.drawString(x,H-top-sz,t)
def p(t,size=10.6,leading=15,space=10,color=ink,font='Body',x=M,width=CW):
 global y
 st=ParagraphStyle('p',fontName=font,fontSize=size,leading=leading,textColor=colors.HexColor(color),spaceAfter=space)
 q=Paragraph(t,st); _,h=q.wrap(width,H);q.drawOn(c,x,H-y-h);y+=h+space
def title(t):p(t,13,18,6,navy,'Bold')
def bullet(t):p('• '+t,10.5,15,7)
def box(label,t):
 global y
 st=ParagraphStyle('bx',fontName='Body',fontSize=10.4,leading=15,textColor=colors.HexColor(ink))
 q=Paragraph(t,st);_,h=q.wrap(CW-28,H)
 rect(M,y,CW,h+42,light);rect(M,y,4,h+42,blue)
 line(M+14,y+7,label,10,blue,'Bold');q.drawOn(c,M+14,H-y-30-h);y+=h+54
def chart(rel,caption,maxh=220):
 global y
 path=R/rel
 with Image.open(path) as im: iw,ih=im.size
 scale=min(CW/iw,maxh/ih);w,h=iw*scale,ih*scale
 c.drawImage(str(path),M+(CW-w)/2,H-y-h,width=w,height=h,mask='auto');y+=h+4
 p(caption,8.25,11,13,muted)
def twopics(a,b,caption,maxh=190):
 global y
 half=(CW-16)/2; heights=[]
 for i,r in enumerate([a,b]):
  with Image.open(R/r) as im:iw,ih=im.size
  s=min(half/iw,maxh/ih);w,h=iw*s,ih*s
  c.drawImage(str(R/r),M+i*(half+16)+(half-w)/2,H-y-h,width=w,height=h,mask='auto');heights.append(h)
 y+=max(heights)+5;p(caption,8.25,11,12,muted)
def table(headers,rows,widths):
 global y
 st=ParagraphStyle('td',fontName='Body',fontSize=9.1,leading=12,textColor=colors.HexColor(ink))
 sh=ParagraphStyle('th',fontName='Bold',fontSize=9.1,leading=12,textColor=colors.white)
 items=[[Paragraph(escape(str(i)),sh) for i in headers]]+[[Paragraph(escape(str(i)),st) for i in row] for row in rows]
 t=Table(items,colWidths=widths,repeatRows=1)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(navy)),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor(light)]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor(grey))]))
 _,h=t.wrap(CW,H);t.drawOn(c,M,H-y-h);y+=h+15
def start(section,heading,kicker=None):
 global page,y
 page+=1
 rect(0,0,W,8,blue);line(M,23,'BLUESTOCK FINTECH  /  MUTUAL FUND ANALYTICS',9,muted,'Bold')
 line(M,56,section.upper(),10,teal,'Bold');y=77
 p(heading,24,30,9,navy,'Bold')
 if kicker:p(kicker,11,16,16,muted)
 else:y+=8
def end(source):
 global y
 if y>H-68:raise RuntimeError(f'Page {page} overflow: y={y}')
 rect(M,H-49,CW,.6,grey)
 st=ParagraphStyle('footer',fontName='Body',fontSize=7.4,leading=10,textColor=colors.HexColor(muted))
 q=Paragraph(source,st);_,h=q.wrap(CW-35,38);q.drawOn(c,M,24-h+10)
 c.setFont('Bold',9);c.setFillColor(colors.HexColor(navy));c.drawRightString(W-M,25,f'{page:02d}')
 c.showPage()
def e(name):return 'reports/eda_charts/'+name+'.png'
def a(name):return 'reports/advanced_charts/'+name+'.png'
# 1
page=1;rect(0,0,W,H,navy);rect(0,0,W,12,teal);rect(44,75,CW,113,'#FFFFFF')
logo=R/'dashboard/bluestock_logo.png'
with Image.open(logo) as im:iw,ih=im.size
s=min(420/iw,80/ih);c.drawImage(str(logo),(W-iw*s)/2,H-91-ih*s,width=iw*s,height=ih*s,mask='auto')
y=235;p('MUTUAL FUND<br/>ANALYTICS',34,42,24,'#FFFFFF','Bold');p('Final capstone report',21,27,22,'#A4D8FA','Bold')
p('From raw datasets to decision-ready analytics, risk diagnostics and an interactive Power BI dashboard.',14,22,32,'#D5E5F4')
rect(M,y,CW,1,'#5488B9');y+=23
p('AYUSHKUMAR UPADHYAY',15,21,6,'#FFFFFF','Bold');p('Data Analyst Intern  |  Bluestock Fintech<br/>31 December 2026  |  Release v1.0.1',11,18,30,'#D5E5F4')
p('Educational datasets • Historical analytics • Not investment advice',9,14,4,'#BED6EB');c.showPage()
# 2
start('01 / Executive summary','A single workflow, from raw data to BI','What the capstone delivered and what the numbers mean.')
table(['Coverage','Validated output'],[['40 schemes / 10 AMCs','46,000 observed NAVs; 45,960 valid return observations'],['32,778 transactions','5,000 unique synthetic investors'],['10 source datasets','11 SQLite tables; 10 tested SQL statements'],['5 executed notebooks','17 EDA charts; 40 scorecard and tail-risk records'],['Power BI','4 report pages + hidden NAV detail; PBIX / PDF / PNG']], [168,CW-168])
title('Key conclusions')
bullet('The supplied SIP series peaks at INR 31,002 crore in December 2025; industry folios reach 26.12 crore.')
bullet('SBI leads the covered AMCs at INR 12.50 lakh crore in the latest snapshot.')
bullet('Mirae Asset Large Cap Regular ranks first in the calculated composite scorecard (85.90/100).')
box('Scope distinction','The capstone brief states INR 81 lakh crore AUM and 1,908 schemes industry-wide. The supplied ten-AMC dataset covers INR 62.74 lakh crore and 1,522 schemes. Do not reconcile one by inventing missing AMC records.')
end('Source: Day 1–6 saved reports, cleaned CSVs, dashboard model, capstone brief.')
#3
start('02 / Data sources','Ten datasets, distinct analytical grains')
table(['Dataset','Grain / business use','Rows'],[
['01 Fund master','Scheme / plan; AMFI key','40'],['02 NAV history','Observed scheme / date','46,000'],['03 AMC AUM','AMC / reporting date','90'],['04 Monthly SIP','Month; contributions and accounts','48'],['05 Category inflow','Month / category; signed net flow','144'],['06 Industry folios','Available reporting month','21'],['07 Scheme performance','Snapshot; reported metrics','40'],['08 Investor transactions','Transaction; synthetic demographics','32,778'],['09 Holdings','Scheme / stock / portfolio date','322'],['10 Benchmarks','Index / trading date','8,050']], [125,CW-185,60])
box('Source provenance','Bluestock supplied CSVs and capstone brief. NAV values are anchored then simulated according to the brief; investor transactions are synthetic. Benchmark values are supplied project series, not independently verified live quotations. The data dictionary documents fields and units.')
end('Source: data/raw/; data_dictionary.md; reports/initial_dataset_inspection.md.')
#4
start('03 / ETL design','Preserve source data; make analytics reproducible')
for i,(lab,txt) in enumerate([('1  Ingest','Locate upload-prefixed CSVs; profile schema, types, row counts and missing values.'),('2  Validate','40 unique master codes map to NAV history. Six external API identities or plans differed; candidates quarantined. No mixing with supplied NAV.'),('3  Clean','Normalize dates, types and transaction categories. Validate NAV and amount > 0; check expense ratio range 0.1–2.5%; no performance anomalies flagged.'),('4  Expand','Calendar NAV: 46,000 observations + 18,320 forward-filled dates = 64,320; retain is_forward_filled. Twelve first-year SIP YoY blanks remain null.'),('5  Load & analyse','SQLite star-style facts and dimensions; use observed returns for financial analysis; export scorecard, risk reports and dashboard inputs.')]):
 title(lab);p(txt)
box('Control that matters','Never treat a carried-forward weekend value as a fresh market observation. Calendar completeness is useful for display, but performance calculations use only observed dates.')
end('Source: scripts/data_ingestion.py, clean_day2_data.py, reports/api_validation_notes.txt and day2_cleaning_report.txt.')
#5
start('04 / Database design','Star-style SQLite schema and checks')
table(['Core table','Grain / key','Rows'],[['dim_fund','fund_id; AMFI code unique','40'],['dim_date','date_id; calendar date unique','1,608'],['fact_nav','fund_id + date_id','64,320'],['fact_transactions','transaction_id; fund and date FKs','32,778'],['fact_performance','one snapshot per fund_id','40'],['fact_aum','date_id + fund_house','90'],['Five auxiliary tables','SIP, category, folios, holdings, benchmarks','8,585']], [140,CW-207,67])
title('Design rationale')
p('Fact tables preserve their own grain. Fund and date dimensions prevent repeated attributes from being embedded in every observation; AUM stays at AMC level, not duplicated across schemes.')
title('Analytical query coverage')
p('Ten tested queries: top funds by AUM; monthly average NAV by scheme; SIP YoY; state transactions; low expenses; top 3-year returns; transaction type totals; monthly volumes; latest AMC AUM; average stock holding weight.')
box('Verification','All recorded SQL tests passed; table counts reconciled to cleaned sources and foreign-key checks returned zero errors.')
end('Source: sql/schema.sql, sql/queries.sql; reports/day2_database_load_report.txt and day2_sql_query_test.txt.')
#6
start('05 / Exploratory analysis','NAV trends and AMC growth','Observed dates and supplied snapshot data, not a live-market forecast.')
chart(e('02_nav_rebased'),'Fig. 1. Observed NAVs rebased for comparison, with highlighted 2023 and 2024 periods.',205)
p('The supplied NIFTY50 rose 16.13% in 2023; its 2024 within-year drawdown was −24.47% (13 March–31 October). Rebased fund paths make differing starting NAVs comparable.')
chart(e('03_aum_grouped'),'Fig. 2. Grouped AUM by fund house and latest available annual snapshot.',219)
p('SBI asset management leads the 2025 covered snapshot at INR 12.50 lakh crore, versus INR 6.30 lakh crore in the latest 2022 snapshot.')
end('Source: 03_eda_analysis.ipynb; eda_charts/02 and 03; day4_eda_report.txt.')
#7
start('05 / Exploratory analysis','SIP inflows and folio growth')
chart(e('04_sip_inflows'),'Fig. 3. Monthly SIP inflows, January 2022–December 2025.',218)
p('December 2025 reaches INR 31,002 crore, the highest monthly inflow among the 48 supplied months. The first 12 YoY observations are blank because the prior-year comparison is unavailable.')
chart(e('14_folio_growth'),'Fig. 4. Available folio-count milestones (crore).',220)
p('Observed folio counts increased from 13.26 crore to 26.12 crore (+97.0%). Only 21 reporting months are supplied, so the line links available points, not a full independently observed monthly series.')
end('Source: 04_monthly_sip_inflows.csv, 06_industry_folio_count.csv; EDA charts 04, 14.')
#8
start('05 / Exploratory analysis','Investor demographics and geography')
twopics(e('08_age_pie'),e('10_gender_pie'),'Fig. 5. Age band and gender among unique investors (not transaction-weighted).',210)
p('Of 5,000 unique investors, ages 26–35 represent 40.7%; male investors represent 66.7%. The 56+ band has the highest median SIP ticket.')
chart(e('12_state_sip'),'Fig. 6. SIP amount by state (crore INR); different from gross all-type transaction volume.',219)
p('Madhya Pradesh leads observed SIP purchases at INR 2.07 crore. T30 represents 66.7% of unique investors. These are properties of simulated investor data, not demographics of India.')
end('Source: 08_investor_transactions.csv; EDA charts 08–13 and day4_eda_report.txt.')
#9
start('05 / Exploratory analysis','Category flows, allocation and correlation')
chart(e('06_category_heatmap'),'Fig. 7. Category net inflows by month in the supplied period.',222)
p('Liquid shows the largest cumulative net inflow: INR 451,275 crore. Compare signed net flows, not ending AUM.')
twopics(e('16_sector_donut'),e('15_return_correlation'),'Fig. 8. Average sector allocation across equity schemes; correlations for ten selected schemes.',200)
p('Banking is the largest average sector allocation (19.18% across 34 equity schemes). The largest off-diagonal return correlation among the ten selected funds is only 0.038; synthetic construction limits economic interpretation.')
end('Source: 05_category_inflows.csv, 09_portfolio_holdings.csv, EDA charts 06–07 and 15–16.')
#10
start('06 / Fund performance','Metrics calculated from observed NAVs')
table(['Metric','Method / interpretation'],[
['Daily return','NAV(t) / NAV(t−1) − 1; no imputed weekend observations'],['CAGR','(NAV end / NAV start)^(252/n trading intervals) − 1; 1Y and 3Y available for 40; 5Y missing for 40'],['Sharpe','Mean daily excess return / daily return sample SD × sqrt(252); annual risk-free proxy 6.5% converted to daily'],['Sortino','Uses negative-return-day SD; assignment-specific downside measure'],['Alpha / Beta','OLS of daily fund returns on NIFTY100; annualized intercept = daily intercept × 252; beta = slope'],['Maximum drawdown','Minimum of NAV / running peak − 1; store peak and trough date'],['Tracking error','SD of aligned fund return minus benchmark return × sqrt(252)']], [130,CW-130])
p('Daily return distribution: mean 0.0631%, standard deviation 1.029%, minimum −5.81%, maximum +6.47%; no absolute move above 15%.')
box('Coverage and comparability','Source-reported performance and computed NAV-based performance are separate fields. The NAV window is 3 January 2022 through 29 May 2026; a genuine 5-year CAGR would require earlier observations.')
end('Source: 04_performance_analytics.ipynb, daily_returns.csv, alpha_beta.csv, day3_performance_report.txt.')
#11
start('06 / Fund performance','Rank-weighted fund scorecard')
p('The composite converts component ranks to scores on a 0–100 scale, then weights 3-year return 30%, Sharpe 25%, alpha 20%, inverse expense ratio 15%, and less-negative maximum drawdown 10%.')
sc=pd.read_csv(R/'data/processed/fund_scorecard.csv').sort_values('overall_rank')
table(['Rank','Scheme (plan)','Score','3Y CAGR'],[[r.overall_rank,r.scheme_name.replace(' Fund','').replace(' - Growth',''),f'{r.fund_score:.2f}',f'{r.cagr_3yr_pct:.2f}%'] for r in sc.head().itertuples()], [48,CW-167,55,64])
chart('reports/benchmark_comparison.png','Fig. 9. Top five scorecard schemes versus NIFTY50 and NIFTY100 over the aligned three-year period, base 100.',235)
p('Tracking error and regressions compare funds against supplied benchmark series. Independently generated returns can yield weak alignment; a high relative rank is not evidence of future outperformance.')
end('Source: fund_scorecard.csv, alpha_beta.csv; reports/benchmark_comparison.png.')
#12
start('07 / Advanced risk','Tail losses, continuity and concentration')
chart(a('01_var_cvar'),'Fig. 10. 95% daily historical VaR and CVaR loss magnitudes for ten highest-VaR schemes; all 40 computed.',210)
p('Largest VaR loss: SBI Small Cap Direct (2.69%); largest CVaR loss: ABSL Small Cap Regular (3.25%). VaR uses the 5th return percentile; CVaR averages observations below the threshold.')
chart('reports/rolling_sharpe_chart.png','Fig. 11. Rolling 90-trading-day zero-rate Sharpe for five selected funds.',190)
p('ICICI Pru Midcap Regular leads this selected group at 2.56 on 29 May 2026. This zero-rate rolling statistic differs from Day 3 excess-return Sharpe.')
end('Source: 05_advanced_analytics.ipynb; var_cvar_report.csv; rolling_sharpe_90d.csv.')
#13
start('07 / Advanced risk','Cohorts, SIP continuity and sector HHI')
twopics(a('03_cohort_invested'),a('04_sip_continuity'),'Fig. 12. Cohort gross purchases and continuity among investors with 6+ SIP transactions.',180)
p('The 2024 first-observed cohort has the largest recorded gross purchases: INR 225.81 crore. Unequal follow-up periods prevent a fair annual comparison.')
p('Among 1,362 classifiable investors with at least six SIPs, 28 (2.06%) have mean gaps of 35 days or less; 1,334 are flagged at-risk. This is an activity rule, not observed churn.')
chart(a('05_sector_hhi'),'Fig. 13. Sector HHI for equity funds; larger values imply concentration.',225)
p('Axis Bluechip Regular has the highest HHI (0.297, approximately 2,968 points). HHI = sum of squared normalized sector shares; screening by risk grade and Sharpe remains a historical demonstration.')
end('Source: investor_cohort_report.csv, sip_continuity_report.csv, sector_hhi_report.csv; recommender.py.')
#14-17
for no,(name,headline,lead,read,caution) in enumerate([
('01_industry_overview','Industry overview','Four headline KPIs, covered AMC AUM trend and latest AMC ranking.','The year and AMC dropdowns filter the dated data and AUM respectively. The brief supplies the industry AUM and scheme count.','At December 2025, covered AUM is INR 62.74 lakh crore and covered scheme count 1,522; headline 81 and 1,908 are broader brief figures.'),
('02_fund_performance','Fund performance','Risk–return scatter, AUM bubble sizing, sortable scorecard and indexed NAV comparison.','Four dropdowns filter by fund house, category, plan and scheme. The hidden NAV Detail page is designed for drill-through.','Scatter and scorecard use calculated 3Y CAGR and annualised volatility. Source-reported measures are retained separately. The chart shows the mean selected fund index when multiple funds are selected.'),
('03_investor_analytics','Investor analytics','State, age and city-tier slicers, transaction split and monthly activity.','Transaction counts are not distinct investor counts; amount totals include redemption amounts as positive recorded magnitudes. State, age group and city tier filter the recorded sample.','The screenshot should be exported with all filters cleared. Synthetic investor records do not represent real customer behavior.'),
('04_sip_market_trends','SIP & market trends','Monthly SIP bars, NIFTY50 line, category matrix and FY2024–25 top five.','The year and month dropdowns filter the monthly visuals. The category ranking covers April 2024–March 2025.','SIP is measured in INR crore, while NIFTY50 is measured in index points. The two series use separate scales.')
],1):
 start('08 / Dashboard',headline,lead)
 chart('dashboard/screenshots/'+name+'.png',f'Fig. {13+no}. Actual dashboard PDF page {no}, rendered at 200 dpi.',310)
 title('How to read the page');p(read)
 box('Interpretation / validation',caution)
 p('Power BI model: 11 import tables, 12 configured relationships and 22 measures. The native visuals support dropdown filtering and hover details; drill-through uses scheme identifiers.',9.5,14,5,muted)
 end(f'Source: dashboard/Dashboard.pdf, dashboard/screenshots/{name}.png.')
#18
start('09 / Limitations & next steps','Release readiness and recommendations')
title('Limitations')
for t in ['Simulated NAV/benchmark behavior and synthetic transactions limit generalization. External API codes did not establish verified identity; no live data were merged.',
'The available NAV history covers less than five years. Do not impute the missing 5Y CAGR; preserve reported source values separately.',
'Historical VaR, CVaR, Sharpe and fund scores are sensitive to window, benchmark and methodology. Small sample tails and weak regression fit require caution. SIP continuity is not verified churn.',
'Power BI import paths resolve to the local checkout; reset them after moving the project. Public publication is optional and not part of the offline release.']:bullet(t)
title('Recommendations')
for t in ['Verify scheme mappings against a trusted scheme directory before adding new NAV data; extend history and reconcile benchmark dates.',
'Track gross purchases, redemptions and net flows separately. Compare cohorts at equal follow-up horizons and investigate flagged gaps rather than labeling investors as churned.',
'Monitor risk-adjusted performance and HHI by category; use the dashboard for descriptive analysis and maintain separate SIP and market units.']:bullet(t)
box('Evaluation and handoff','Eight objective areas and seven rubric deliverable groups are mapped in reports/Day7_Self_Review.md. The release checklist records the required local pipeline and Power BI review. Version v1.0.1 aligns with the detailed rubric. The report, slides and reproducible source are packaged together.')
p('Source references: Bluestock MF Capstone Project brief; repository data dictionary; Day 1–6 validation reports and executed notebooks; dashboard PDF and screenshots. All figures refer to the supplied snapshot.',9,13,3,muted)
end('Source: Capstone evaluation rubric; reports/Day7_Self_Review.md; README.md.')
c.save();print(O,page)
