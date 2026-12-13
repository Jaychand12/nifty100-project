

\# Nifty 100 Financial Intelligence Platform



A Python-based financial data engineering and analytics project focused on collecting, cleaning, validating, storing, and analyzing financial information for Nifty 100 companies.



\## Project Overview



This project transforms raw financial Excel datasets into structured, quality-checked data stored in SQLite. It includes ETL pipelines, data quality audits, financial analysis, and reporting components.



\## Objectives



\- Build a reproducible ETL pipeline.

\- Clean and audit financial datasets.

\- Identify duplicate and conflicting financial records.

\- Store structured financial data in SQLite.

\- Support financial analysis and visualization.

\- Maintain traceability of source data and quality issues.



\## Tech Stack



\- Python 3.13

\- Pandas

\- NumPy

\- SQLite

\- OpenPyXL

\- Streamlit

\- Plotly

\- Matplotlib

\- ReportLab

\- Pytest



\## Project Structure



```text

nifty100-project/

├── data/

│   ├── raw/

│   └── processed/

│       ├── curated/

│       └── review/

├── db/

├── reports/

├── src/

│   ├── etl/

│   ├── db/

│   ├── dashboard/

│   └── api/

├── tests/

├── requirements.txt

├── Makefile

└── README.md

```



\## Data Engineering



The project processes financial datasets covering:



\- Company information

\- Balance sheets

\- Cash flows

\- Profit and loss statements

\- Financial ratios

\- Market capitalization

\- Stock prices

\- Peer groups

\- Sector information

\- Company documents



\### Data Quality



The pipeline includes:



\- Exact duplicate detection

\- Conflicting-record identification

\- Business-key validation

\- Source data consistency checks

\- Financial ratio audits

\- Operating margin validation

\- Cash flow anomaly investigation



Conflicting records are preserved for review rather than silently overwritten.



\## Database



SQLite is used to store structured financial datasets and support analytical queries.



Database integrity and data loading are validated through automated tests.



\## Installation



Clone the repository:



```bash

git clone https://github.com/Jaychand12/nifty100-project.git

cd nifty100-project

```



Create a virtual environment:



```bash

python -m venv .venv

```



Activate it on Windows:



```powershell

.venv\\Scripts\\Activate.ps1

```



Install dependencies:



```bash

python -m pip install -r requirements.txt

```



\## Running Tests



```bash

python -m pytest tests -v

```



\## Data Privacy



Raw source datasets, local databases, and generated review exports are excluded from Git through `.gitignore`.



Users must supply their own permitted source datasets to reproduce the complete pipeline.



\## Project Status



Active development.



\## Disclaimer



This project is intended for educational, research, and analytical purposes. It does not constitute investment advice or a recommenda## Project Architecture



!\[Project Architecture](docs/project-architecture.png)tion to buy or sell securities.


## Sprint 4 — Dashboard and Valuation

### Interactive Dashboard

The platform provides an interactive Streamlit dashboard with eight screens:

1. Home — Platform overview and key financial insights.
2. Company Profile — Financial KPIs, trends, and company analysis.
3. Screener — Filter companies using configurable financial criteria.
4. Peer Comparison — Compare companies against peer groups and benchmarks.
5. Trends — Explore historical financial performance.
6. Sector Analysis — Analyze sector health and financial metrics.
7. Capital Allocation — Review cash flows, dividends, and capital structure.
8. Annual Reports — Browse available annual report references.

### Valuation Engine

Implemented `src/analytics/valuation.py` to generate valuation screening outputs.

Generated files:

- `output/valuation_summary.xlsx`
- `output/valuation_flags.csv`

The screening engine evaluates available valuation multiples and dividend yield using configurable threshold logic.

### Validation

- Full automated test suite: 122 passed.
- Valuation Excel export verified.
- Valuation CSV export verified.
- Streamlit dashboard pages implemented and tested interactively.

