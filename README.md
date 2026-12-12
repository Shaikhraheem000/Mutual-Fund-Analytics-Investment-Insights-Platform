# Indian Mutual Fund Analytics Platform

## Project Overview

An end-to-end Data Engineering, ETL Pipeline, Quantitative Analytics, and Interactive Dashboard project focused on the Indian mutual fund industry.

The project ingests mutual fund datasets (NAV history, AMC AUM, industry folios, SIP inflows, investor transactions, portfolio holdings, and benchmark indices), cleans and transforms them into a SQLite Star Schema (`data/db/mf_analytics.db`), computes risk-return metrics (CAGR, Sharpe, Sortino, Alpha, Beta, Max Drawdown, Historical VaR/CVaR, Markowitz Optimization, Monte Carlo Projections), and delivers both a Power BI Dashboard and a Streamlit web app.

## Project Architecture & ETL Pipeline

1. **Extract**: Ingests historical datasets from `data/raw/*.csv` and live scheme NAV snapshots from `api.mfapi.in` (`scripts/live_nav_fetch.py`).
2. **Transform**: Cleans and standardizes datasets via `scripts/etl_pipeline.py` (whitespace normalization, calendar reindexing with forward-filled holiday/weekend NAVs, daily percentage returns, expense ratio bounds, and standardized transaction types).
3. **Load**: Builds and populates `data/db/mf_analytics.db` via `scripts/load_to_sqlite.py` following `sql/schema.sql` (2 dimension tables and 9 fact tables with foreign key checks and indexes).
4. **Analyse**: Computes quantitative metrics, composite scorecard rankings, portfolio optimization, and simulations via `scripts/compute_metrics.py`, `scripts/recommender.py`, `notebooks/`, and `scripts/*.py`.
5. **Visualise**: Interactive Power BI dashboard (`dashboard/`) and 3-tab Streamlit web application (`app.py`).

## Folder Structure

```text
indian-mf-analytics/
├── app.py                   <- Streamlit 3-tab analytics dashboard
├── requirements.txt         <- Python dependencies
├── data/
│   ├── raw/                 <- Source CSV datasets & live MFAPI snapshots
│   ├── processed/           <- Cleaned CSVs, alpha_beta.csv, fund_scorecard.csv
│   └── db/                  <- SQLite Star Schema database (mf_analytics.db)
├── notebooks/               <- Jupyter notebooks (ingestion, cleaning, EDA, analytics)
├── scripts/                 <- ETL, DB loader, metrics, recommender, scheduler & quant scripts
├── sql/                     <- Star Schema DDL (schema.sql) and analytical queries (queries.sql)
├── dashboard/               <- Power BI Dashboard (.pbix)
└── reports/                 <- Reports, charts, data dictionary, data quality summary, HTML preview
```

## Setup Instructions

### 1. Prerequisites
- Python 3.10+
- Power BI Desktop (optional, for viewing `.pbix`)
- Git

### 2. Installation
```bash
git clone <your-repo-url>
cd <your-repo-folder>
pip install -r requirements.txt
```

### 3. Running the Master Pipeline
Execute the full pipeline (clean raw CSVs → rebuild SQLite Star Schema → compute scorecard & alpha/beta → generate recommendations):
```bash
python scripts/run_pipeline.py
```

### 4. Running the Streamlit Dashboard & Quant Scripts
```bash
streamlit run app.py
python scripts/monte_carlo_simulation.py
python scripts/markowitz_optimization.py
python scripts/email_report.py
```

### 5. Viewing the Power BI Dashboard
1. Open Power BI Desktop.
2. Open the `.pbix` file in `dashboard/`.
3. Point data sources to your local `data/db/mf_analytics.db` or `data/processed/` CSVs if refreshing.

## Author
Built by **Shaikh Raheem**.
