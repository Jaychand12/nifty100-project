# N100 Financial Intelligence Platform

A Python-based financial data engineering and analytics platform designed to transform raw financial statements into structured, validated, and actionable financial intelligence for Nifty 100 companies.

The platform combines ETL pipelines, financial KPI calculations, screening, peer benchmarking, sector analysis, cashflow intelligence, interactive dashboards, and automated reporting.

![Project Architecture](docs/project-architecture.png)

---

## Project Overview

The N100 Financial Intelligence Platform provides an integrated workflow for processing financial datasets and analyzing company fundamentals.

It aims to simplify financial research by combining data quality validation, financial analytics, and reporting into one application.

### Objectives

- Build a reproducible financial ETL pipeline.
- Clean, validate, and audit financial datasets.
- Preserve traceability of duplicate and conflicting records.
- Store structured financial data in SQLite.
- Calculate financial ratios, growth metrics, and health indicators.
- Support company screening and peer benchmarking.
- Analyze sector performance and capital allocation.
- Generate downloadable financial intelligence reports.

---

## Key Features

### 1. Financial Data Engineering

- ETL pipeline for financial datasets.
- Data normalization and validation.
- Duplicate and conflicting-record identification.
- Financial statement reconciliation.
- SQLite-based analytical storage.
- Data quality audit and review workflows.

### 2. Financial Analytics

- Profitability ratios.
- Liquidity and leverage indicators.
- Efficiency ratios.
- CAGR and historical growth analysis.
- Cashflow quality assessment.
- Capital allocation analysis.
- Company health scoring.
- Sector health summaries.

### 3. Financial Screener

- Configurable financial screening criteria.
- Quality and growth-based company selection.
- Debt-conscious screening.
- Cashflow-based screening.
- Operational efficiency screening.
- Balanced financial screening presets.

### 4. Peer and Sector Analysis

- Peer-group benchmarking.
- Percentile comparisons.
- Company versus peer metrics.
- Sector-level health analysis.
- Interactive financial visualizations.

### 5. Cashflow Intelligence

- Operating cashflow analysis.
- Free cashflow assessment.
- Capital expenditure analysis.
- Cashflow quality classification.
- Distress indicators.
- Capital allocation patterns.
- Historical allocation changes.

### 6. Automated Reporting

- Company financial PDF reports.
- Sector analysis PDF reports.
- Nifty 100 portfolio summary.
- Cashflow intelligence Excel workbook.
- Annual report references.
- Downloadable dashboard outputs.

---

## Interactive Dashboard

Built using Streamlit, the platform provides eight dashboard pages.

| Page | Description |
|---|---|
| Home | Platform overview and financial insights |
| Company Profile | Company-level financial KPIs and trends |
| Screener | Configurable financial company screening |
| Peer Comparison | Peer benchmarking and comparisons |
| Trends | Historical financial performance |
| Sector Analysis | Sector health and financial metrics |
| Capital Allocation | Cashflow and capital allocation analysis |
| Reports | Annual reports and generated report downloads |

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Core development |
| Pandas | Data processing and analytics |
| NumPy | Numerical calculations |
| SQLite | Financial data storage |
| OpenPyXL | Excel reporting |
| Streamlit | Interactive dashboard |
| Plotly | Interactive visualizations |
| Matplotlib | Charts and analytics |
| ReportLab | PDF report generation |
| Pytest | Automated testing |

---

## Project Structure

```text
nifty100-project/
│
├── config/
│   └── screener_config.yaml
│
├── data/
│   ├── raw/
│   └── processed/
│       ├── curated/
│       └── review/
│
├── db/
│   └── nifty100.db
│
├── docs/
│   └── project-architecture.png
│
├── output/
│   ├── company_reports/
│   ├── sector_reports/
│   ├── cashflow_intelligence.xlsx
│   └── nifty100_portfolio_summary.pdf
│
├── pages/
│   ├── 01_home.py
│   ├── 02_profile.py
│   ├── 03_screener.py
│   ├── 04_peers.py
│   ├── 05_trends.py
│   ├── 06_sectors.py
│   ├── 07_capital.py
│   └── 08_reports.py
│
├── src/
│   ├── analytics/
│   ├── dashboard/
│   ├── db/
│   ├── etl/
│   ├── nlp/
│   ├── reports/
│   ├── screener/
│   └── visualization/
│
├── tests/
│   ├── etl/
│   └── analytics tests
│
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Installation

### Prerequisites

- Python 3.13
- Git

### Clone the Repository

```bash
git clone https://github.com/Jaychand12/nifty100-project.git
cd nifty100-project
```

### Create a Virtual Environment

```bash
python -m venv .venv
```

### Activate on Windows

```powershell
.venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
python -m pip install -r requirements.txt
```

---

## Running the Dashboard

Start the Streamlit application:

```bash
python -m streamlit run src/dashboard/app.py
```

Streamlit will display a local URL in the terminal. Open that URL in your browser.

---

## Running Automated Tests

Execute the complete test suite:

```bash
python -m pytest
```

Run tests with detailed output:

```bash
python -m pytest tests -v
```

### Current Validation

- **137 automated tests passed**
- Zero test failures in the latest full test run.
- Dashboard pages manually verified.
- PDF and Excel reporting workflows generated and verified.

---

## Generated Reports

The platform generates financial intelligence outputs under the `output/` directory.

| Output | Description |
|---|---|
| Company Reports | Individual company financial PDF reports |
| Sector Reports | Sector-level PDF analysis |
| Portfolio Summary | Nifty 100 portfolio summary PDF |
| Cashflow Intelligence | Excel workbook with cashflow and capital allocation analysis |
| Cashflow Distress | CSV export of identified distress signals |
| Valuation Summary | Excel-based valuation screening output |
| Valuation Flags | CSV-based valuation screening output |

Generated outputs are local artifacts and are not committed to the repository.

---

## Data Quality and Validation

The platform includes:

- Exact duplicate detection.
- Conflicting-record identification.
- Business-key validation.
- Source consistency checks.
- Financial ratio validation.
- Operating margin audits.
- Balance sheet reconciliation.
- Cashflow anomaly investigation.

Conflicting financial records are preserved for review rather than silently overwritten.

---

## Data Privacy and Reproducibility

Raw financial datasets, local databases, and generated outputs are excluded from Git.

Users must provide their own permitted source datasets to reproduce the complete data pipeline.

The exact analytical coverage may vary depending on the available financial statements and source data.

---

## Project Status

**Version 1.0 — Implementation and validation milestone**

The platform includes ETL, financial analytics, screening, peer benchmarking, dashboard visualization, cashflow intelligence, and automated reporting.

The latest automated test run completed successfully with 137 passing tests.

Further improvements may include expanded data coverage, additional test coverage for report generators, enhanced documentation, and reproducible deployment workflows.

---

## Disclaimer

This project is intended for educational, research, and analytical purposes only.

It does not constitute financial advice or a recommendation to buy, sell, or hold any security.

Financial metrics and screening outputs should be independently verified before making investment decisions.

