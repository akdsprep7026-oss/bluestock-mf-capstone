# Bluestock Mutual Fund Analytics — Data Dictionary

## 1. Project overview

This document describes the 10 source CSV datasets, their columns, observed data types, business meanings, cleaning rules and corresponding SQLite tables.

**Database:** `data/db/bluestock_mf.db` (generated locally; excluded from Git)  
**Database engine:** SQLite  
**Processing language:** Python  
**Data processing:** Pandas  
**Database loading:** SQLAlchemy `create_engine()` and Pandas `to_sql()`

The original source files are retained in `data/raw/`. Cleaned files are stored in `data/processed/`.

## 2. Data type conventions

| Observed CSV type | Meaning | SQLite type |
|---|---|---|
| int64 | Whole number | INTEGER |
| float64 | Decimal number | REAL |
| str / string | Text or date represented as text | TEXT |
| YYYY-MM-DD | Standardised daily date | TEXT |
| YYYY-MM | Standardised monthly period | TEXT |
| NULL | Missing or unavailable value | NULL |

Percentages are stored in the units supplied by the source (for example, 1.25 means 1.25%), unless otherwise specified.

## 3. Source datasets and column definitions

### 3.1 Fund Master — `01_fund_master.csv`

**Source rows:** 40  
**Database table:** `dim_fund`

| Column | Observed type | Business definition |
|---|---|---|
| amfi_code | INTEGER | AMFI scheme identification code; unique identifier for the mutual fund scheme. |
| fund_house | TEXT | Asset management company or mutual fund house managing the scheme. |
| scheme_name | TEXT | Full name of the mutual fund scheme. |
| category | TEXT | Broad investment category, such as Equity or Debt. |
| sub_category | TEXT | More specific fund classification, such as Large Cap, Mid Cap or ELSS. |
| plan | TEXT | Investment plan, such as Direct or Regular. |
| launch_date | TEXT (date) | Date on which the fund scheme was launched. |
| benchmark | TEXT | Benchmark index associated with the scheme. |
| expense_ratio_pct | REAL | Annual expense ratio expressed as a percentage. |
| exit_load_pct | REAL | Applicable exit load percentage. |
| min_sip_amount | INTEGER | Minimum amount required to start a SIP, in INR. |
| min_lumpsum_amount | INTEGER | Minimum lump-sum investment amount, in INR. |
| fund_manager | TEXT | Name of the fund manager. |
| risk_category | TEXT | Reported risk classification of the scheme. |
| sebi_category_code | TEXT | SEBI category identification code, where supplied. |

**Cleaning notes:** Text values were trimmed, launch dates standardised, and exact duplicate rows checked. No duplicate rows were found.

### 3.2 NAV History — `02_nav_history.csv`

**Source rows:** 46,000  
**Cleaned rows:** 64,320  
**Database table:** `fact_nav`

| Column | Observed type | Business definition |
|---|---|---|
| amfi_code | INTEGER | AMFI scheme code identifying the mutual fund. |
| date | TEXT (date) | Date associated with the NAV observation. |
| nav | REAL | Net Asset Value per mutual fund unit. |
| is_forward_filled | INTEGER (derived) | 1 if the NAV was carried forward to a missing calendar date; otherwise 0. |

**Cleaning notes:**
- Dates standardised to YYYY-MM-DD.
- Records sorted by AMFI code and date.
- Duplicate AMFI code/date combinations checked.
- NAV values validated to be greater than zero.
- Missing calendar dates between the first and last observation for each fund were forward-filled.
- 18,320 calendar-date rows were generated and marked with `is_forward_filled = 1`.
- Original observed records were marked `is_forward_filled = 0`.

**Important:** Forward-filled values are carried-forward values, not newly published NAV observations.

### 3.3 AUM by Fund House — `03_aum_by_fund_house.csv`

**Source rows:** 90  
**Database table:** `fact_aum`

| Column | Observed type | Business definition |
|---|---|---|
| date | TEXT (date) | Reporting date for the fund-house AUM figure. |
| fund_house | TEXT | Name of the mutual fund house. |
| aum_lakh_crore | REAL | Assets under management expressed in lakh crore. |
| aum_crore | INTEGER | Assets under management expressed in crore. |
| num_schemes | INTEGER | Number of schemes reported for the fund house. |

**Cleaning notes:** Dates standardised and exact duplicate records checked.

### 3.4 Monthly SIP Inflows — `04_monthly_sip_inflows.csv`

**Source rows:** 48  
**Database table:** `aux_monthly_sip_inflows`

| Column | Observed type | Business definition |
|---|---|---|
| month | TEXT (YYYY-MM) | Reporting month. |
| sip_inflow_crore | INTEGER | Total SIP inflow during the month, in crore. |
| active_sip_accounts_crore | REAL | Active SIP accounts, expressed in crore. |
| new_sip_accounts_lakh | REAL | Newly registered SIP accounts, expressed in lakh. |
| sip_aum_lakh_crore | REAL | SIP-related AUM, expressed in lakh crore. |
| yoy_growth_pct | REAL | Reported year-on-year SIP growth percentage. |

**Cleaning notes:** The first 12 monthly YoY growth values are missing. They were retained as NULL because the preceding-year baseline is not available in this dataset. Missing values were not replaced with zero.

### 3.5 Category Inflows — `05_category_inflows.csv`

**Source rows:** 144  
**Database table:** `aux_category_inflows`

| Column | Observed type | Business definition |
|---|---|---|
| month | TEXT (YYYY-MM) | Reporting month. |
| category | TEXT | Mutual fund investment category. |
| net_inflow_crore | REAL | Net money inflow for that category during the month, in crore. |

**Cleaning notes:** Monthly periods standardised and duplicate records checked.

### 3.6 Industry Folio Count — `06_industry_folio_count.csv`

**Source rows:** 21  
**Database table:** `aux_industry_folio_count`

| Column | Observed type | Business definition |
|---|---|---|
| month | TEXT (YYYY-MM) | Reporting month. |
| total_folios_crore | REAL | Total industry folios, expressed in crore. |
| equity_folios_crore | REAL | Equity folios, expressed in crore. |
| debt_folios_crore | REAL | Debt folios, expressed in crore. |
| hybrid_folios_crore | REAL | Hybrid folios, expressed in crore. |
| others_folios_crore | REAL | Other-category folios, expressed in crore. |

**Cleaning notes:** Monthly periods standardised and duplicate records checked.

### 3.7 Scheme Performance — `07_scheme_performance.csv`

**Source rows:** 40  
**Database table:** `fact_performance`

| Column | Observed type | Business definition |
|---|---|---|
| amfi_code | INTEGER | AMFI scheme identification code. |
| scheme_name | TEXT | Full mutual fund scheme name. |
| fund_house | TEXT | Mutual fund house managing the scheme. |
| category | TEXT | Broad investment category. |
| plan | TEXT | Scheme investment plan. |
| return_1yr_pct | REAL | Reported one-year return percentage. |
| return_3yr_pct | REAL | Reported three-year return percentage. |
| return_5yr_pct | REAL | Reported five-year return percentage. |
| benchmark_3yr_pct | REAL | Benchmark return over three years, in percent. |
| alpha | REAL | Reported measure of return above or below the benchmark-adjusted expectation. |
| beta | REAL | Reported measure of sensitivity to market movements. |
| sharpe_ratio | REAL | Risk-adjusted return measure using total volatility. |
| sortino_ratio | REAL | Risk-adjusted return measure using downside volatility. |
| std_dev_ann_pct | REAL | Annualised standard deviation, expressed as a percentage. |
| max_drawdown_pct | REAL | Reported maximum peak-to-trough decline, in percent. |
| aum_crore | INTEGER | Scheme assets under management, in crore. |
| expense_ratio_pct | REAL | Scheme expense ratio, in percent. |
| morningstar_rating | INTEGER | Morningstar rating value supplied in the dataset. |
| risk_grade | TEXT | Reported risk grade for the scheme. |
| anomaly_flags | TEXT (derived) | Semicolon-separated list of validation issues flagged during cleaning. |
| has_anomaly | INTEGER (derived) | 1 if one or more anomaly flags exist; otherwise 0. |

**Cleaning notes:**
- Numeric performance columns converted and checked for invalid or non-finite values.
- Expense ratios checked against the required 0.1%–2.5% range.
- Additional validation rules applied for returns, beta, volatility, drawdown, AUM and rating.
- Anomalies are flagged rather than silently deleting records.
- No anomaly flags were generated in the current dataset.

### 3.8 Investor Transactions — `08_investor_transactions.csv`

**Source rows:** 32,778  
**Database table:** `fact_transactions`

| Column | Observed type | Business definition |
|---|---|---|
| investor_id | TEXT | Identifier associated with the investor. |
| transaction_date | TEXT (date) | Date on which the transaction occurred. |
| amfi_code | INTEGER | AMFI scheme code associated with the transaction. |
| transaction_type | TEXT | Transaction classification: SIP, Lumpsum or Redemption. |
| amount_inr | INTEGER | Transaction amount in Indian Rupees. |
| state | TEXT | Indian state associated with the transaction. |
| city | TEXT | City associated with the transaction. |
| city_tier | TEXT | City classification or tier. |
| age_group | TEXT | Investor age-group classification. |
| gender | TEXT | Gender category as supplied in the dataset. |
| annual_income_lakh | REAL | Investor annual income, expressed in lakh. |
| payment_mode | TEXT | Mode of payment used for the transaction. |
| kyc_status | TEXT | KYC status, standardised to Verified or Pending. |

**Cleaning notes:**
- Transaction dates standardised to YYYY-MM-DD.
- Transaction amount validated to be greater than zero.
- Transaction types standardised to SIP, Lumpsum and Redemption.
- KYC values checked against Verified and Pending.
- All 32,778 transaction records were retained.

### 3.9 Portfolio Holdings — `09_portfolio_holdings.csv`

**Source rows:** 322  
**Database table:** `aux_portfolio_holdings`

| Column | Observed type | Business definition |
|---|---|---|
| amfi_code | INTEGER | AMFI scheme code whose portfolio contains the holding. |
| stock_symbol | TEXT | Listed stock or security symbol. |
| stock_name | TEXT | Name of the stock or security. |
| sector | TEXT | Industry sector of the holding. |
| weight_pct | REAL | Holding weight in the portfolio, expressed as a percentage. |
| market_value_cr | REAL | Market value of the holding, in crore. |
| current_price_inr | REAL | Reported current price per share or unit, in INR. |
| portfolio_date | TEXT (date) | Date associated with the portfolio holding information. |

**Cleaning notes:** Dates standardised, text trimmed and exact duplicate rows checked.

### 3.10 Benchmark Indices — `10_benchmark_indices.csv`

**Source rows:** 8,050  
**Database table:** `aux_benchmark_indices`

| Column | Observed type | Business definition |
|---|---|---|
| date | TEXT (date) | Date of the benchmark index observation. |
| index_name | TEXT | Name of the benchmark market index. |
| close_value | REAL | Closing value of the index on the specified date. |

**Cleaning notes:** Dates standardised and exact duplicate records checked.

## 4. SQLite database design

The database contains 11 tables: six core star-schema tables and five supporting tables.

### 4.1 Core dimension tables

| Table | Primary key | Description |
|---|---|---|
| dim_fund | fund_id | Stores mutual fund scheme master information. |
| dim_date | date_id | Stores calendar attributes for daily date analysis. |

### 4.2 Core fact tables

| Table | Primary key | Foreign keys | Description |
|---|---|---|---|
| fact_nav | fund_id + date_id | fund_id, date_id | Daily NAV observations and forward-fill indicator. |
| fact_transactions | transaction_id | fund_id, date_id | Investor transaction details and amounts. |
| fact_performance | performance_id | fund_id | Scheme return and risk-performance measures. |
| fact_aum | aum_id | date_id | Fund-house AUM by reporting date. |

### 4.3 Supporting tables

| Table | Primary key | Description |
|---|---|---|
| aux_monthly_sip_inflows | month | Monthly SIP inflow metrics. |
| aux_category_inflows | month + category | Monthly category-wise net inflows. |
| aux_industry_folio_count | month | Monthly industry folio counts. |
| aux_portfolio_holdings | holding_id | Individual portfolio stock holdings. |
| aux_benchmark_indices | date + index_name | Daily benchmark index closing values. |

### 4.4 Derived database identifiers

| Column | Data type | Definition |
|---|---|---|
| fund_id | INTEGER | Generated surrogate key for a fund; mapped from AMFI codes. |
| date_id | INTEGER | Calendar key in YYYYMMDD integer format. |
| transaction_id | INTEGER | Auto-generated transaction row identifier. |
| performance_id | INTEGER | Auto-generated performance row identifier. |
| aum_id | INTEGER | Auto-generated AUM row identifier. |
| holding_id | INTEGER | Auto-generated portfolio holding row identifier. |

## 5. Primary and foreign key relationships

- `dim_fund.fund_id` is referenced by `fact_nav`, `fact_transactions`, `fact_performance` and `aux_portfolio_holdings`.
- `dim_date.date_id` is referenced by `fact_nav`, `fact_transactions` and `fact_aum`.
- `fact_nav` uses a composite primary key of `fund_id` and `date_id`.
- `dim_fund.amfi_code` is unique.
- `dim_date.calendar_date` is unique.
- `fact_aum` has a unique combination of `date_id` and `fund_house`.

## 6. Cleaning and validation summary

| Dataset | Source rows | Cleaned rows | Key validation result |
|---|---:|---:|---|
| Fund master | 40 | 40 | No exact duplicates. |
| NAV history | 46,000 | 64,320 | Positive NAV; missing calendar dates forward-filled and flagged. |
| AUM by fund house | 90 | 90 | Dates standardised; no exact duplicates. |
| Monthly SIP inflows | 48 | 48 | 12 unavailable YoY growth values retained as NULL. |
| Category inflows | 144 | 144 | Dates standardised; no exact duplicates. |
| Industry folio count | 21 | 21 | Dates standardised; no exact duplicates. |
| Scheme performance | 40 | 40 | Numeric values checked; zero anomaly flags. |
| Investor transactions | 32,778 | 32,778 | Positive amounts, standardised types and valid KYC categories. |
| Portfolio holdings | 322 | 322 | Dates standardised; no exact duplicates. |
| Benchmark indices | 8,050 | 8,050 | Dates standardised; no exact duplicates. |

## 7. Database verification

The database load process verified:

- All 10 cleaned source datasets loaded.
- All 11 database tables created.
- Database row counts matched the loaded DataFrames.
- Foreign key check returned zero errors.
- All 10 analytical SQL queries executed successfully.

See:
- `reports/day2_cleaning_report.txt`
- `reports/day2_database_load_report.txt`
- `reports/day2_sql_query_test.txt`

## 8. Important data limitations

1. Forward-filled NAV values are calendar-day carry-forward values and should not be presented as newly published NAV observations.
2. The first 12 SIP YoY growth values are unavailable in the supplied data and remain NULL.
3. Scheme performance is stored as the supplied snapshot. The source does not provide a performance observation date.
4. AUM by fund house and scheme-level AUM are different measures and come from separate source datasets.
5. The database uses the supplied CSV data. Live API NAV downloads were not substituted because scheme-code validation revealed inconsistencies.

---
**Document:** Bluestock Mutual Fund Analytics — Data Dictionary  
**Project stage:** Day 2 — Data Cleaning and SQL Database Design
