
-- ============================================================
-- N100 FINANCIAL INTELLIGENCE PLATFORM
-- Exploratory SQL Queries
-- Database: db/nifty100.db
-- Monetary values: INR Crore
-- ============================================================


-- 1. Total number of companies
SELECT COUNT(DISTINCT id) AS total_companies
FROM companies;


-- 2. List companies with their sectors
SELECT
    c.id AS company_id,
    c.company_name,
    s.broad_sector,
    s.sub_sector
FROM companies c
LEFT JOIN sectors s
    ON c.id = s.company_id
ORDER BY s.broad_sector, c.company_name;


-- 3. Number of companies in each sector
SELECT
    broad_sector,
    COUNT(DISTINCT company_id) AS company_count
FROM sectors
GROUP BY broad_sector
ORDER BY company_count DESC;


-- 4. Top 10 companies by latest net profit
WITH latest_profit AS (
    SELECT
        company_id,
        year,
        net_profit,
        ROW_NUMBER() OVER (
            PARTITION BY company_id
            ORDER BY year DESC
        ) AS rn
    FROM profitandloss
)
SELECT
    c.company_name,
    p.year,
    p.net_profit
FROM latest_profit p
JOIN companies c ON c.id = p.company_id
WHERE p.rn = 1
ORDER BY p.net_profit DESC
LIMIT 10;


-- 5. Top 10 companies by latest revenue
WITH latest_sales AS (
    SELECT
        company_id,
        year,
        sales,
        ROW_NUMBER() OVER (
            PARTITION BY company_id
            ORDER BY year DESC
        ) AS rn
    FROM profitandloss
)
SELECT
    c.company_name,
    p.year,
    p.sales
FROM latest_sales p
JOIN companies c ON c.id = p.company_id
WHERE p.rn = 1
ORDER BY p.sales DESC
LIMIT 10;


-- 6. Companies with highest return on equity
SELECT
    c.company_name,
    fr.year,
    fr.return_on_equity_pct
FROM financial_ratios fr
JOIN companies c ON c.id = fr.company_id
WHERE fr.return_on_equity_pct IS NOT NULL
ORDER BY fr.return_on_equity_pct DESC
LIMIT 10;


-- 7. Companies with low debt-to-equity ratios
WITH latest_ratios AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY company_id
            ORDER BY year DESC
        ) AS rn
    FROM financial_ratios
)
SELECT
    c.company_name,
    fr.year,
    fr.debt_to_equity
FROM latest_ratios fr
JOIN companies c ON c.id = fr.company_id
WHERE fr.rn = 1
  AND fr.debt_to_equity IS NOT NULL
ORDER BY fr.debt_to_equity ASC
LIMIT 10;


-- 8. Companies generating positive free cash flow
WITH latest_ratios AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY company_id
            ORDER BY year DESC
        ) AS rn
    FROM financial_ratios
)
SELECT
    c.company_name,
    fr.free_cash_flow_cr
FROM latest_ratios fr
JOIN companies c ON c.id = fr.company_id
WHERE fr.rn = 1
  AND fr.free_cash_flow_cr > 0
ORDER BY fr.free_cash_flow_cr DESC
LIMIT 10;


-- 9. Companies with the highest sales CAGR
SELECT
    c.company_name,
    k.sales_cagr_5y_pct,
    k.sales_cagr_5y_status
FROM cagr_kpis k
JOIN companies c ON c.id = k.company_id
WHERE k.sales_cagr_5y_pct IS NOT NULL
ORDER BY k.sales_cagr_5y_pct DESC
LIMIT 10;


-- 10. Companies with the highest health scores
SELECT
    c.company_name,
    h.peer_group_name,
    h.health_score,
    h.health_band,
    h.metric_coverage
FROM company_health_scores h
JOIN companies c ON c.id = h.company_id
ORDER BY h.health_score DESC
LIMIT 10;


-- 11. Sector-wise average company health
SELECT
    broad_sector,
    company_count,
    scored_companies,
    ROUND(average_health_score, 2) AS avg_health_score,
    ROUND(median_health_score, 2) AS median_health_score
FROM sector_health_summary
ORDER BY average_health_score DESC;


-- 12. Peer comparison: companies above peer median
SELECT
    peer_group_name,
    company_id,
    metric,
    metric_value,
    peer_median,
    quality_percentile
FROM peer_percentiles
WHERE quality_percentile >= 75
ORDER BY peer_group_name, metric, quality_percentile DESC;


-- 13. Companies with high interest coverage
WITH latest_ratios AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY company_id
            ORDER BY year DESC
        ) AS rn
    FROM financial_ratios
)
SELECT
    c.company_name,
    fr.interest_coverage
FROM latest_ratios fr
JOIN companies c ON c.id = fr.company_id
WHERE fr.rn = 1
  AND fr.interest_coverage IS NOT NULL
ORDER BY fr.interest_coverage DESC
LIMIT 10;


-- 14. Annual industry-wide net profit
SELECT
    year,
    ROUND(SUM(net_profit), 2) AS total_net_profit
FROM profitandloss
GROUP BY year
ORDER BY year;


-- 15. Latest market capitalization leaders
WITH latest_market_cap AS (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY company_id
            ORDER BY year DESC
        ) AS rn
    FROM market_cap
)
SELECT
    c.company_name,
    m.year,
    m.market_cap_crore
FROM latest_market_cap m
JOIN companies c ON c.id = m.company_id
WHERE m.rn = 1
ORDER BY m.market_cap_crore DESC
LIMIT 10;
