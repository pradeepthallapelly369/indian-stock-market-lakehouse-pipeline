<div align="center">

# 🔄 Enterprise dbt + Databricks Data Lakehouse & AI Reconciliation Pipeline

### *Modern Analytics Engineering Framework: Qlik-to-Databricks Migration, Modular dbt Models, and AI-Driven Data Validation*

[![dbt Core](https://img.shields.io/badge/dbt_Core-1.7%2B-FF694B?style=for-the-badge&logo=dbt&logoColor=white)](https://getdbt.com)
[![Databricks](https://img.shields.io/badge/Databricks-Delta_Lake-FF3621?style=for-the-badge&logo=databricks&logoColor=white)](https://databricks.com)
[![OpenRouter](https://img.shields.io/badge/OpenRouter-AI_Reconciliation-7C3AED?style=for-the-badge)](https://openrouter.ai)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

</div>

---

## 📌 Architectural Overview

This repository demonstrates an enterprise **Analytics Engineering and Data Lakehouse Pipeline** built for migrating legacy BI architectures (Qlik Sense QVD script layers, Intellicus) into a high-performance **dbt Core + Databricks Delta Lake** infrastructure.

It includes **3-tier modular model layering (Staging → Intermediate → Gold Marts)**, automated data quality testing, static seed data mapping, and an **AI Data Reconciliation Agent** powered by OpenRouter LLMs for automated variance detection between legacy and lakehouse datasets.

---

## ⚡ Lakehouse Data Pipeline Architecture

```mermaid
flowchart TD
    subgraph Raw Data Ingestion Layer
        RawQVD[(Raw QVD / SQL Data Sources)]
    end

    subgraph dbt Transformation Pipeline
        RawQVD -->|View| Staging[📁 Staging Layer / stg_banking_transactions]
        Staging -->|Ephemeral CTE| Inter[⚙️ Intermediate Layer / int_loan_risk_aggregated]
        Seeds[(🌱 Seeds / seed_risk_classification)] --> Inter
        Inter -->|Delta Table Materialization| Gold[🏆 Gold Marts / fct_daily_banking_summary]
    end

    subgraph Data Quality & Governance
        Gold --> TestSuite[🧪 dbt Data Quality Tests / Unique & Not Null]
    end

    subgraph AI Data Reconciliation
        Gold & RawQVD --> AIRec[🤖 AI Reconciliation Agent / ai_reconciliation_agent.py]
        AIRec -->|Variance Analysis| DiagnosticReport[📊 Automated AI Diagnostic Report]
    end
```

---

## 📁 Repository Structure

```
dbt-databricks-lakehouse-pipeline/
├── README.md                      # Architecture & Execution Guide
├── dbt_project.yml                # dbt project configuration & Delta table settings
├── profiles.yml.example           # Databricks target connection profile template
├── models/
│   ├── staging/                   # Staging Layer: View materializations normalizing raw fields
│   │   ├── stg_banking_transactions.sql
│   │   ├── stg_loan_portfolio.sql
│   │   └── schema.yml
│   ├── intermediate/              # Ephemeral transformation CTEs & business logic
│   │   └── int_loan_risk_aggregated.sql
│   └── marts/                     # Gold Production Layer: Delta Table materializations
│       ├── fct_daily_banking_summary.sql
│       └── schema.yml
├── seeds/                         # Static classification & risk lookup tables
│   └── seed_risk_classification.csv
├── tests/                         # Singular custom data quality assertion tests
│   └── assert_positive_loan_amounts.sql
├── scripts/
│   ├── ai_reconciliation_agent.py  # Python AI agent for legacy vs lakehouse reconciliation
│   └── run_dbt_lakehouse.sh       # Automated pipeline runner
└── requirements.txt
```

---

## 🔑 Key Engineering Highlights

1. **Modular 3-Tier Layering**:
   - **Staging (`models/staging`)**: Standardizes date formats, null handling, and type casting from legacy QVD scripts.
   - **Intermediate (`models/intermediate`)**: Joins staging records with reference seed data inside high-performance ephemeral CTEs.
   - **Marts (`models/marts`)**: Materializes production fact tables directly into **Databricks Delta Tables** with partitioning.

2. **🤖 Automated AI Data Reconciliation**:
   - The included `scripts/ai_reconciliation_agent.py` compares row counts and monetary metrics between legacy Qlik reports and target dbt tables.
   - When variances occur, it queries OpenRouter LLMs to generate technical root-cause diagnostics and dbt SQL fix recommendations.

3. **Data Quality Governance**:
   - Enforces strict data assertions (`unique`, `not_null`, custom SQL assertions) before production deployment.

---

## 🚀 Full Data Engineering Stack: What You Built

This repository is now structured like a real analytics engineering project for a data engineer working with:

- dbt Core for SQL transformations
- Databricks Lakehouse for storage and compute
- GitHub for version control and collaboration
- GitHub Actions for CI/CD validation
- MCP server tooling for local project automation and AI assisted workflows
- AI reconciliation for monitoring data quality and differences

### Core architecture

1. Raw data lands in Databricks or a staged lakehouse location
2. Staging models normalize source structure
3. Intermediate models apply logic and enrichments
4. Mart models materialize Delta tables for reporting and analytics
5. GitHub Actions validates dbt parse, seed, run, and test on every push or PR
6. MCP tools expose useful actions like `git_status`, `dbt parse`, and project validation to agents or AI assistants

---

## 🔐 Environment setup

Create a local `.env` file from the sample and fill in your real values:

```bash
cp .env.example .env
```

Then update:

- `DATABRICKS_HOST`
- `DATABRICKS_HTTP_PATH`
- `DATABRICKS_TOKEN`
- `GITHUB_TOKEN`
- `OPENROUTER_API_KEY`

Use a Databricks SQL warehouse and generate a PAT for the token. Keep credentials out of Git.

---

## 🧠 MCP and agent setup

The project includes a local MCP server in `mcp/databricks_mcp_server.py` and VS Code configuration in `.vscode/mcp.json`.

Run the server locally:

```bash
python3 mcp/databricks_mcp_server.py
```

This server exposes tools such as:

- `run_dbt_command`
- `git_status`
- `list_env`
- `validate_dbt_project`

These are great for connecting to AI tooling or an agent workflow that can validate dbt code, inspect repo state, and help troubleshoot pipeline issues.

---

## 🛠️ Recommended daily workflow

```bash
# 1. Create your local environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Create a dbt local profile
cp profiles.yml.example ~/.dbt/profiles.yml

# 3. Validate and run the project
dbt parse
dbt seed
dbt run
dbt test

# 4. Check the repo and branch
git status
```

If you want a single command for the whole flow:

```bash
make pipeline
```

---

## ☁️ GitHub + CI/CD flow

This project is set up to run dbt validation in GitHub Actions using `.github/workflows/dbt-ci.yml`.

The workflow will:

- install Python dependencies
- copy the dbt profile
- run `dbt deps`
- run `dbt parse`
- run `dbt seed`
- run `dbt run`
- run `dbt test`

You should store Databricks secrets in GitHub repository secrets:

- `DATABRICKS_HOST`
- `DATABRICKS_HTTP_PATH`
- `DATABRICKS_TOKEN`
- `OPENROUTER_API_KEY`

This is the correct pattern for production workflows.

---

## 📚 Learning path for a data engineer

If you are learning from zero, use this order:

1. Learn SQL and data modeling
2. Understand dbt project structure: `staging`, `intermediate`, `marts`
3. Connect dbt to Databricks using profile variables
4. Add testing and schema validation
5. Learn Git/GitHub branch workflows and PR review
6. Add CI/CD with GitHub Actions
7. Add AI tooling and MCP for automation
8. Build observability and reconciliation checks

The key idea is that a modern data engineer is not only writing SQL—they are also managing code quality, deployments, governance, and automated validation.

---

## 🧩 Summary

You now have a foundation for a modern, production-style analytics engineering stack:

- source data into Databricks
- transform with dbt
- validate with tests
- deploy via GitHub Actions
- automate with MCP tools and AI agents
- monitor with reconciliation scripts

This is the exact kind of project that gives real-world experience as a data engineer in 2026.

---

## 📈 Live Indian Stock Market Pipeline

This project now includes a live market data ingestion pattern for Indian equities and market indices, built around the same dbt + Databricks architecture as the rest of the lakehouse pipeline.

### Data flow

```mermaid
flowchart LR
    A[Yahoo Finance / market source] --> B[Python ingestion script]
    B --> C[Databricks raw_layer stock tables]
    C --> D[dbt staging models]
    D --> E[dbt intermediate logic]
    E --> F[Gold market summary tables]
    F --> G[Monitoring, alerts, analysis]
```

### Included symbols

The default live ingestion config is:

- RELIANCE.NS
- TCS.NS
- INFY.NS
- HDFCBANK.NS
- ICICIBANK.NS
- SBIN.NS
- ^NSEI (Nifty 50 index)

You can change this in `.env` using `STOCK_TICKERS`.

### Production note

This live prototype uses a public market source (`yfinance`) for learning and prototyping.
For real production-grade Indian market data, you should switch to an official provider with exchange-grade licensing, such as:

- NSE Data API
- Polygon
- Refinitiv
- TrueData
- Alpha Vantage (for a lower-tier commercial solution)

The architecture is still production-like, but the source must be licensed for institutional and compliance-grade trading data.

### Run the stock pipeline

```bash
make stock-market
```

or

```bash
./scripts/run_stock_market_pipeline.sh
```

### Example environment variables

```bash
STOCK_TICKERS=RELIANCE.NS,TCS.NS,INFY.NS,HDFCBANK.NS,ICICIBANK.NS,SBIN.NS,^NSEI
DATA_SOURCE_PROVIDER=yfinance
RAW_SCHEMA=raw_layer
STOCK_CATALOG=workspace
PULL_INTERVAL_MINUTES=5
```

This is a useful working pattern for real-world analytics engineering and monitoring of equity markets.
