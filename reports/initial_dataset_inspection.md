# Initial Inspection of the 10 Supplied CSV Datasets

All 10 uploaded CSV files were successfully opened with Pandas.

| File | Rows | Columns | Missing cells | Duplicate rows |
|---|---:|---:|---:|---:|
| 01_fund_master.csv | 40 | 15 | 0 | 0 |
| 02_nav_history.csv | 46,000 | 3 | 0 | 0 |
| 03_aum_by_fund_house.csv | 90 | 5 | 0 | 0 |
| 04_monthly_sip_inflows.csv | 48 | 6 | 12 | 0 |
| 05_category_inflows.csv | 144 | 3 | 0 | 0 |
| 06_industry_folio_count.csv | 21 | 6 | 0 | 0 |
| 07_scheme_performance.csv | 40 | 19 | 0 | 0 |
| 08_investor_transactions.csv | 32,778 | 13 | 0 | 0 |
| 09_portfolio_holdings.csv | 322 | 8 | 0 | 0 |
| 10_benchmark_indices.csv | 8,050 | 3 | 0 | 0 |

## Important validation findings

- Fund master contains 40 unique AMFI codes; NAV history contains the same 40 codes. No master codes are missing from NAV history and no extra NAV codes were found.
- Each of the 40 schemes has 1,150 NAV observations.
- NAV history covers 2022-01-03 through 2026-05-29.
- NAV values are positive; no duplicate `(amfi_code, date)` keys were found.
- The 12 blank `yoy_growth_pct` values in the SIP dataset are for the first 12 months (2022-01 to 2022-12). This is expected because a previous-year comparison is unavailable for those months. Preserve and document this rather than filling with zero.
- Investor transactions contain SIP, Lumpsum and Redemption records; all transaction amounts are positive.
- Benchmark data contains 7 indices with matching 1,150 daily observations each over the NAV date range.
- The API codes mentioned in the brief are present in the fund master: HDFC Top 100 (125497), SBI (119551), ICICI (120503), Nippon (118632), Axis (119092), and Kotak (120841).

## Note

This is an initial Day 1 inspection, not the full Day 2 cleaning process. Validate unusual values and date semantics before altering the source data. Keep the original CSVs unchanged.
