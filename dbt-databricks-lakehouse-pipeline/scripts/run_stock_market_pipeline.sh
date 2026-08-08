#!/usr/bin/env bash
set -e

cd "$(dirname "$0")/.."

set -a
. ./.env
set +a

source .venv/bin/activate

python3 scripts/stock_market_ingest.py

dbt seed --project-dir . --profiles-dir .
dbt run --project-dir . --profiles-dir .
dbt test --project-dir . --profiles-dir .

echo "✅ Stock market pipeline completed successfully."
