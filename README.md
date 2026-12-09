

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



