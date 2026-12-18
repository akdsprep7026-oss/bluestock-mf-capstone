-- 1. Top 5 mutual funds by AUM
SELECT f.scheme_name, f.fund_house, p.aum_crore
FROM fact_performance p
JOIN dim_fund f ON f.fund_id = p.fund_id
ORDER BY p.aum_crore DESC
LIMIT 5;

-- 2. Monthly average observed NAV for each fund
SELECT f.scheme_name, d.year, d.month,
       AVG(n.nav) AS average_monthly_nav
FROM fact_nav n
JOIN dim_date d ON d.date_id = n.date_id
JOIN dim_fund f ON f.fund_id = n.fund_id
WHERE n.is_forward_filled = 0
GROUP BY f.fund_id, f.scheme_name, d.year, d.month
ORDER BY f.scheme_name, d.year, d.month;

-- 3. Monthly SIP inflow and year-on-year growth
SELECT month, sip_inflow_crore, yoy_growth_pct
FROM aux_monthly_sip_inflows
ORDER BY month;

-- 4. Number and value of transactions by state
SELECT state, COUNT(*) AS transaction_count,
       SUM(amount_inr) AS total_amount_inr
FROM fact_transactions
GROUP BY state
ORDER BY total_amount_inr DESC;

-- 5. Funds with expense ratio below 1%
SELECT scheme_name, fund_house, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1.0
ORDER BY expense_ratio_pct;

-- 6. Top 5 funds by three-year return
SELECT f.scheme_name, f.fund_house, p.return_3yr_pct
FROM fact_performance p
JOIN dim_fund f ON f.fund_id = p.fund_id
ORDER BY p.return_3yr_pct DESC
LIMIT 5;

-- 7. Transaction count and amount by transaction type
SELECT transaction_type, COUNT(*) AS transaction_count,
       SUM(amount_inr) AS total_amount_inr,
       AVG(amount_inr) AS average_amount_inr
FROM fact_transactions
GROUP BY transaction_type
ORDER BY total_amount_inr DESC;

-- 8. Monthly transaction amount trend
SELECT d.year, d.month,
       COUNT(t.transaction_id) AS transaction_count,
       SUM(t.amount_inr) AS monthly_amount_inr
FROM fact_transactions t
JOIN dim_date d ON d.date_id = t.date_id
GROUP BY d.year, d.month
ORDER BY d.year, d.month;

-- 9. AUM by fund house for the latest available date
SELECT a.fund_house, a.aum_crore, a.num_schemes
FROM fact_aum a
WHERE a.date_id = (SELECT MAX(date_id) FROM fact_aum)
ORDER BY a.aum_crore DESC;

-- 10. Top 10 stock holdings by average portfolio weight
SELECT stock_symbol, stock_name, sector,
       AVG(weight_pct) AS average_weight_pct,
       SUM(market_value_cr) AS total_market_value_cr
FROM aux_portfolio_holdings
GROUP BY stock_symbol, stock_name, sector
ORDER BY average_weight_pct DESC
LIMIT 10;
