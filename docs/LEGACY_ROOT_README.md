# Indian Stock Market Lakehouse Pipeline

A professional-grade analytics engineering repository for ingesting, transforming, and validating Indian stock market data using a Databricks Lakehouse and dbt-based data pipeline.

## Why this project matters

- Demonstrates an end-to-end **data engineering workflow** from raw data ingestion to production-ready analytics tables.
- Uses **Databricks Delta Lake**, **dbt Core**, and **Python automation** to build a modern lakehouse pipeline.
- Includes **data validation**, **ETL orchestration**, and **AI-assisted reconciliation** for real-world robustness.
- Ideal for interviews because it shows domain knowledge, engineering best practices, and practical data pipeline implementation.

## What this repository contains

- `indian-stock-market-lakehouse-pipeline/`
  - A complete dbt project built for a Databricks environment.
  - `models/staging`, `models/intermediate`, and `models/marts` layers.
  - Seed data and data quality tests.
  - A Python ingestion and reconciliation pipeline under `scripts/`.

## Core capabilities

- **Automated data ingestion** from a stock market universe into raw lakehouse tables.
- **Staging models** to normalize raw fields and timestamps.
- **Intermediate transformations** to add business logic and enrichments.
- **Gold production tables** for analytics-ready stock market metrics.
- **Data testing and governance** with dbt assertions and custom SQL tests.
- **AI reconciliation agent** for comparing legacy vs. lakehouse results and identifying data drift.

## Skills demonstrated

- Analytics engineering with `dbt`
- Lakehouse architecture on Databricks
- Python automation and batch data handling
- SQL modeling and data quality testing
- GitHub repository setup and version control

## Quick start

1. Open the main project folder:
   ```bash
   cd indian-stock-market-lakehouse-pipeline
   ```
2. Copy and configure environment variables:
   ```bash
   cp .env.example .env
   ```
3. Install dependencies and run the pipeline:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

## Interview talking points

- Built a **lakehouse ETL pipeline** using dbt and Databricks.
- Added **data quality checks** to catch missing or invalid stock prices.
- Implemented an **AI-assisted reconciliation flow** for comparing legacy outputs with lakehouse results.
- Used GitHub for version control and demonstrated ability to deploy a working codebase.

## Repository URL

`https://github.com/pradeepthallapelly369/indian-stock-market-lakehouse-pipeline`
