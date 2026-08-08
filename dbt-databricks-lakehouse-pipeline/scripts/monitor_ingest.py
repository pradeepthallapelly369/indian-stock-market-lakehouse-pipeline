#!/usr/bin/env python3
"""Simple monitor for stock ingest audit.

Queries the `raw_layer.ingest_audit` table to check latest runs per symbol and
prints a summary. Can be extended to send alerts (email/Slack) when data is stale.
"""

from datetime import datetime, timedelta
import os
from databricks import sql

def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def main():
    host = get_env('DATABRICKS_HOST').replace('https://','')
    http_path = get_env('DATABRICKS_HTTP_PATH')
    token = get_env('DATABRICKS_TOKEN')
    catalog = get_env('STOCK_CATALOG', 'workspace')
    schema = get_env('RAW_SCHEMA', 'raw_layer')

    if not host or not http_path or not token:
        raise RuntimeError('Missing Databricks env vars')

    conn = sql.connect(server_hostname=host, http_path=http_path, access_token=token)
    cur = conn.cursor()

    cutoff = datetime.utcnow() - timedelta(minutes=30)

    query = f"""
    SELECT symbol, max(run_ts) as last_run, max(rows_inserted) as rows
    FROM {catalog}.{schema}.ingest_audit
    GROUP BY symbol
    """

    cur.execute(query)
    rows = cur.fetchall()

    print('Ingest status (symbols):')
    for r in rows:
        sym, last_run, rows_inserted = r
        status = 'OK' if last_run and last_run >= cutoff else 'STALE'
        print(f"- {sym}: last_run={last_run}, rows={rows_inserted}, status={status}")

    cur.close(); conn.close()


if __name__ == '__main__':
    main()
