
# N100 Financial Intelligence Platform
# Analyst User Guide

## 1. Introduction

The N100 Financial Intelligence Platform is designed to help financial analysts evaluate Nifty 100 companies using financial statements, calculated KPIs, growth metrics, screening criteria, peer comparisons, and sector-level analysis.

The platform provides:
- Company financial analysis
- Financial ratio evaluation
- Historical growth analysis
- Configurable company screening
- Peer benchmarking
- Company health scores
- Sector analysis
- Cashflow intelligence
- Automated PDF and Excel reports

## 2. Starting the Platform

### Start the API

Activate the virtual environment and execute:

```powershell
python -m uvicorn src.api.main:app --reload
```

API base URL:

http://127.0.0.1:8000

Swagger documentation:

http://127.0.0.1:8000/docs

### Start the Dashboard

Open another terminal and execute:

```powershell
python -m streamlit run src/dashboard/app.py
```

Open the local Streamlit URL displayed in the terminal.

## 3. Dashboard Usage

The platform contains eight dashboard pages.

| Dashboard | Purpose |
|---|---|
| Home | Overall platform overview |
| Company Profile | Individual company financial analysis |
| Screener | Filter companies using financial criteria |
| Peer Comparison | Compare companies against peers |
| Trends | Analyze historical financial performance |
| Sector Analysis | Evaluate sector-level performance |
| Capital Allocation | Examine cashflow and capital allocation |
| Reports | Access generated reports |

## 4. Company Financial Analysis

Use the Company Profile page to examine an individual company.

Important financial indicators include:

- Revenue and sales growth
- Net profit
- Operating profit margin
- Return on Equity (ROE)
- Return on Capital Employed (ROCE)
- Debt-to-Equity
- Interest Coverage Ratio
- Earnings Per Share (EPS)
- Free Cash Flow (FCF)

Review historical financial statements to identify changes in profitability, leverage, liquidity, and operating efficiency.

## 5. Understanding Financial KPIs

| KPI | Meaning |
|---|---|
| ROE | Profit generated relative to shareholders' equity |
| ROA | Profit generated relative to total assets |
| ROCE | Return generated on capital employed |
| OPM | Operating profit as a percentage of revenue |
| NPM | Net profit as a percentage of revenue |
| Debt-to-Equity | Financial leverage relative to equity |
| Interest Coverage | Ability to meet interest expenses |
| Asset Turnover | Revenue generated per unit of assets |
| FCF | Cash remaining after capital expenditure |
| CAGR | Compounded annual growth rate |

Always examine the historical trend and business context instead of relying on one KPI.

## 6. Financial Screener

The Screener page helps analysts identify companies matching selected financial conditions.

Available screening criteria include:

- Minimum ROE
- Maximum Debt-to-Equity
- Minimum Free Cash Flow
- Minimum Revenue CAGR
- Minimum PAT CAGR
- Minimum Operating Profit Margin
- Minimum Interest Coverage
- Minimum Net Profit
- Minimum EPS CAGR
- Minimum Asset Turnover
- Minimum Sales

### Available presets

- quality_compounder
- value_pick
- growth_accelerator
- dividend_champion
- debt_free_blue_chip
- turnaround_watch

Presets provide predefined screening conditions. Analysts can also combine supported filters to create custom screens.

A screening result is a research shortlist, not an automatic investment recommendation.

## 7. Peer Comparison

Peer benchmarking helps evaluate a company against other businesses in its peer group.

The platform calculates percentile comparisons for financial metrics, including:

- ROE
- ROCE
- Net Profit Margin
- Operating Profit Margin
- Debt-to-Equity
- Interest Coverage
- Asset Turnover
- Free Cash Flow
- Revenue CAGR
- PAT CAGR

Percentile rankings provide relative context within a peer group.

## 8. Company Health Score

The company health scoring engine evaluates financial performance using available financial metrics.

The score ranges from 0 to 100.

Health classifications:

- Excellent
- Good
- Average
- Weak
- Poor

Check metric coverage before comparing scores. Missing financial information should not be interpreted as poor financial performance.

## 9. Sector Analysis

Use the Sector Analysis page to examine:

- Sector-level financial health
- Average company health scores
- Company distribution by health category
- Differences in financial performance across sectors

Sector comparisons provide context for evaluating companies operating in different industries.

## 10. Cashflow Intelligence

Cashflow analysis focuses on:

- Operating cashflow
- Capital expenditure
- Free Cash Flow
- Cashflow quality
- Capital allocation
- Historical cashflow trends

Review cashflow alongside reported profits to assess earnings quality.

Missing or duplicate source records should be reviewed before drawing conclusions.

## 11. API Reference

API base URL:

http://127.0.0.1:8000

API version prefix:

/api/v1

Interactive API documentation:

http://127.0.0.1:8000/docs

### Main endpoints

| Endpoint | Purpose |
|---|---|
| GET / | API information |
| GET /api/v1/health | API and database health |
| GET /api/v1/companies | List companies |
| GET /api/v1/companies/{ticker} | Company profile |
| GET /api/v1/companies/{ticker}/profit-loss | Profit and loss history |
| GET /api/v1/companies/{ticker}/balance-sheet | Balance sheet history |
| GET /api/v1/companies/{ticker}/cash-flow | Cashflow history |
| GET /api/v1/companies/{ticker}/ratios | Financial ratios |
| GET /api/v1/screener/presets | Available screener presets |
| GET /api/v1/screener/preset/{preset_name} | Run a predefined screen |
| GET /api/v1/sectors | List sectors |
| GET /api/v1/peers | List peer groups |
| GET /api/v1/market-cap | Market capitalization data |
| GET /api/v1/portfolio/statistics | Portfolio statistics |
| GET /api/v1/documents | Annual report references |
| GET /api/v1/sectors/{sector_name} | Sector details |
| GET /api/v1/peers/{peer_group} | Companies in a peer group |
| GET /api/v1/peers/company/{ticker} | Peer comparison for a company |
| GET /api/v1/market-cap/{ticker} | Company market-cap details |
| GET /api/v1/documents/{document_id} | Specific annual report reference |

### Health Check Example

Request:

```http
GET /api/v1/health
```

A successful response contains:

- API status
- Database path
- Database table counts
- API uptime
- Application version

### Error Responses

Common HTTP status codes:

| Code | Meaning |
|---|---|
| 200 | Request successful |
| 400 | Invalid request or filter |
| 404 | Requested resource not found |
| 503 | Required service or data unavailable |

## 12. Reports

The platform supports downloadable financial reports.

Available report types include:

- Individual company PDF reports
- Sector analysis PDF reports
- Nifty 100 portfolio summary
- Financial intelligence Excel workbook
- Cashflow intelligence reports

Review report dates and underlying data coverage before using the results.

## 13. Data Quality Guidelines

Analysts should consider the following before interpreting financial metrics:

1. Check for missing financial values.
2. Review duplicate or conflicting records.
3. Examine balance sheet reconciliation results.
4. Verify unusual financial ratios.
5. Consider historical data coverage.
6. Check peer-group comparability.
7. Treat incomplete data cautiously.

Financial metrics can be distorted by exceptional items, accounting differences, corporate actions, and changes in business structure.

## 14. Important Disclaimer

This platform is intended for financial research, screening, and analytical support.

Its outputs are not guaranteed investment recommendations. Analysts should independently verify source data, company disclosures, financial statements, and market information before making investment decisions.

---

**Project:** N100 Financial Intelligence Platform

**API Version:** 1.0.0

**Technology:** Python, FastAPI, Streamlit, SQLite, Pandas, NumPy
