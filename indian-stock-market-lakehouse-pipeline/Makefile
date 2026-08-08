install:
	python3 -m venv .venv
	. .venv/bin/activate && pip install -r requirements.txt

setup-env:
	cp .env.example .env

parse:
	dbt parse --project-dir . --profiles-dir .

seed:
	dbt seed --project-dir . --profiles-dir .

run:
	dbt run --project-dir . --profiles-dir .

test:
	dbt test --project-dir . --profiles-dir .

pipeline:
	./scripts/run_dbt_lakehouse.sh

mcp:
	python3 mcp/databricks_mcp_server.py

stock-market:
	./scripts/run_stock_market_pipeline.sh
