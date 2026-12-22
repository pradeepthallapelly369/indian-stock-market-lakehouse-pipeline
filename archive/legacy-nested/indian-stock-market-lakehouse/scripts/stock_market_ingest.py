#!/usr/bin/env python3
"""Live Indian stock market ingestion into Databricks.

This script pulls public market data from Yahoo Finance for a basket of Indian equities
and indexes and writes it into the raw layer in Databricks. It is designed as a real-world
prototype for data engineering workflows, with production parity around configuration,
validation, and repeatable execution.

For a production deployment, replace the public free source with an official exchange/API
provider such as NSE Data API, Refinitiv, Polygon, or another licensed vendor.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone, timedelta, date
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf
from dotenv import load_dotenv
from databricks import sql

from brokers import fyers_client
from universe_loader import get_symbols_list

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def get_env(name: str, default: str = "") -> str:
    value = os.getenv(name, default)
    return value.strip()


def load_stock_symbols() -> list[str]:
    """
    Load stock symbols from either:
    1. STOCK_TICKERS env var (if set and not empty)
    2. Dynamic universe from seed file based on UNIVERSE_TOP_N config
    
    Returns:
        List of stock ticker symbols
    """
    # Check if STOCK_TICKERS is explicitly set in env
    symbols_raw = get_env("STOCK_TICKERS", "")
    
    if symbols_raw:
        # Use explicit tickers from env
        symbols = [s.strip() for s in symbols_raw.split(",") if s.strip()]
        print(f"Loading {len(symbols)} symbols from STOCK_TICKERS environment variable")
        return symbols
    
    # Otherwise load from universe seed file
    try:
        top_n = int(get_env("UNIVERSE_TOP_N", "50"))
        use_universe = get_env("USE_UNIVERSE", "true").lower() in ("1", "true", "yes")
        
        if use_universe:
            seed_file = str(ROOT / "seeds" / "bse_nse_top_constituents.csv")
            symbols_str = get_symbols_list(seed_file, top_n)
            symbols = [s for s in (symbols_str.split(',') if symbols_str else []) if s]
            if '^NSEI' not in symbols:
                symbols.append('^NSEI')
            print(f"Loading top {top_n} symbols from universe seed file (+ index)")
            return symbols
    except Exception as e:
        print(f"WARNING: Failed to load universe from seed file: {e}")
    
    # Final fallback
    default_symbols = "RELIANCE.NS,TCS.NS,INFY.NS,HDFCBANK.NS,ICICIBANK.NS,SBIN.NS,^NSEI".split(',')
    print(f"Falling back to default symbols")
    return default_symbols



def normalize_ohlcv(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Normalize pandas output from yfinance into a dataframe with consistent schema."""
    if df.empty:
        return pd.DataFrame(columns=[
            "symbol",
            "trade_datetime",
            "trade_date",
            "open_price",
            "high_price",
            "low_price",
            "close_price",
            "adj_close_price",
            "volume",
            "source_provider",
            "ingested_at_utc",
        ])

    out = df.copy()
    cols = [str(c).lower() for c in out.columns]
    # accept either yfinance style ('open','high', ...) or provider style ('Open','High', ...)
    out.columns = cols
    out["symbol"] = symbol
    out["trade_datetime"] = pd.to_datetime(out.index)
    out["trade_date"] = out["trade_datetime"].dt.date

    for field in ["open", "high", "low", "close", "adj close"]:
        if field not in out.columns:
            out[field] = None

    out = out.rename(columns={
        "open": "open_price",
        "high": "high_price",
        "low": "low_price",
        "close": "close_price",
        "adj close": "adj_close_price",
        "adj_close": "adj_close_price",
        "volume": "volume",
    })

    # Prefer actual close price, but fallback to adjusted close when available.
    out["close_price"] = out["close_price"].fillna(out["adj_close_price"])
    out = out[out["close_price"].notna()]

    out["source_provider"] = "yfinance"
    out["ingested_at_utc"] = datetime.now(timezone.utc)
    out = out[[
        "symbol",
        "trade_datetime",
        "trade_date",
        "open_price",
        "high_price",
        "low_price",
        "close_price",
        "adj_close_price",
        "volume",
        "source_provider",
        "ingested_at_utc",
    ]]
    return out


def fetch_live_market_data(symbols: list[str]) -> pd.DataFrame:
    """Download live market data from Yahoo Finance for the configured Indian symbols."""
    if not symbols:
        raise ValueError("No stock tickers were provided in STOCK_TICKERS.")

    use_fyers = get_env("USE_FYERS", "false").lower() in ("1", "true", "yes")

    # For EOD daily usage prefer 1d resolution
    end = datetime.utcnow().date()
    start = end - timedelta(days=7)

    frames: list[pd.DataFrame] = []
    remaining_for_yf: list[str] = []

    if use_fyers:
        # fyers expects exchange-qualified symbols (e.g. NSE:SBIN-EQ). The user may
        # already provide ticker shapes; attempt to call fyers and fall back on failures.
        fyers_map = fyers_client.fetch_ohlcv_for_symbols(symbols, start.isoformat(), end.isoformat(), interval="1d")
        for sym in symbols:
            df = fyers_map.get(sym)
            if df is None or df.empty:
                remaining_for_yf.append(sym)
                continue
            # Convert to the lower-case column names expected by normalize_ohlcv
            df2 = df.rename(columns={"Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"})
            frames.append(normalize_ohlcv(df2, sym))
    else:
        remaining_for_yf = symbols

    # Fetch missing symbols from Yahoo Finance as a fallback
    # For large universes, download in smaller batches to avoid long hangs
    def chunked(iterable, size):
        for i in range(0, len(iterable), size):
            yield iterable[i:i+size]

    if remaining_for_yf:
        batch_size = int(get_env("YF_BATCH_SIZE", "20"))
        for batch in chunked(remaining_for_yf, batch_size):
            print(f"Downloading yfinance batch (size={len(batch)}): {batch}")
            try:
                market_data = yf.download(
                    tickers=batch,
                    period="7d",
                    interval="1d",
                    group_by="ticker",
                    auto_adjust=False,
                    threads=False,
                    actions=False,
                    progress=False,
                )
            except Exception as e:
                print(f"WARNING: yfinance download error for batch {batch}: {e}")
                continue

            if market_data is None or market_data.empty:
                # nothing returned for this batch
                print(f"No data returned for batch: {batch}")
                continue

            start_count = len(frames)
            if isinstance(market_data.columns, pd.MultiIndex):
                for symbol in batch:
                    try:
                        symbol_df = market_data[symbol].copy()
                    except KeyError:
                        print(f"Missing symbol in yfinance response: {symbol}")
                        continue
                    if symbol_df.empty:
                        print(f"Empty data for symbol: {symbol}")
                        continue
                    frames.append(normalize_ohlcv(symbol_df, symbol))
            else:
                # single symbol result
                frames.append(normalize_ohlcv(market_data, batch[0]))
            fetched = len(frames) - start_count
            print(f"Completed batch; added {fetched} normalized frames for batch size {len(batch)}")

    if not frames:
        raise RuntimeError("No rows were returned from the market data provider.")

    result = pd.concat(frames, ignore_index=True)
    result["trade_datetime"] = pd.to_datetime(result["trade_datetime"]).dt.tz_localize(None)
    result["ingested_at_utc"] = pd.to_datetime(result["ingested_at_utc"]).dt.tz_localize(None)
    return result


def connect_to_databricks() -> sql.Cursor:
    host = get_env("DATABRICKS_HOST").replace("https://", "")
    http_path = get_env("DATABRICKS_HTTP_PATH")
    token = get_env("DATABRICKS_TOKEN")
    if not host or not http_path or not token:
        raise RuntimeError("Missing required Databricks env vars: DATABRICKS_HOST, DATABRICKS_HTTP_PATH, DATABRICKS_TOKEN")

    connection = sql.connect(server_hostname=host, http_path=http_path, access_token=token)
    return connection.cursor()


def create_raw_tables(cursor) -> None:
    catalog = get_env("STOCK_CATALOG", "workspace")
    schema = get_env("RAW_SCHEMA", "raw_layer")

    cursor.execute(f"CREATE CATALOG IF NOT EXISTS {catalog}")
    cursor.execute(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")

    create_sql = f"""
        CREATE TABLE IF NOT EXISTS {catalog}.{schema}.stock_market_prices (
            symbol STRING,
            trade_datetime TIMESTAMP,
            trade_date DATE,
            open_price DOUBLE,
            high_price DOUBLE,
            low_price DOUBLE,
            close_price DOUBLE,
            adj_close_price DOUBLE,
            volume BIGINT,
            source_provider STRING,
            ingested_at_utc TIMESTAMP
        )
        USING DELTA
    """
    cursor.execute(create_sql)

    index_sql = f"""
        CREATE TABLE IF NOT EXISTS {catalog}.{schema}.market_index_prices (
            symbol STRING,
            trade_datetime TIMESTAMP,
            trade_date DATE,
            open_price DOUBLE,
            high_price DOUBLE,
            low_price DOUBLE,
            close_price DOUBLE,
            adj_close_price DOUBLE,
            volume BIGINT,
            source_provider STRING,
            ingested_at_utc TIMESTAMP
        )
        USING DELTA
    """
    cursor.execute(index_sql)

    # audit table for ingest runs
    audit_sql = f"""
        CREATE TABLE IF NOT EXISTS {catalog}.{schema}.ingest_audit (
            run_id STRING,
            run_ts TIMESTAMP,
            symbol STRING,
            status STRING,
            rows_inserted INT,
            error_message STRING
        ) USING DELTA
    """
    cursor.execute(audit_sql)


def upsert_market_records(cursor, df: pd.DataFrame, table_name: str) -> None:
    catalog = get_env("STOCK_CATALOG", "workspace")
    schema = get_env("RAW_SCHEMA", "raw_layer")
    fq_table = f"{catalog}.{schema}.{table_name}"

    print(f"  → Building records for {table_name} ({len(df)} rows)...")
    
    if len(df) == 0:
        print("No rows to write. Exiting.")
        return
    
    # Format values for SQL insertion - properly escape and format each value
    def format_value(val):
        if pd.isna(val):
            return "NULL"
        elif isinstance(val, (int, float)):
            return str(val)
        elif isinstance(val, datetime):
            return f"'{val.isoformat()}'"
        elif isinstance(val, date):
            return f"'{val.isoformat()}'"
        else:
            # Escape single quotes in strings
            escaped = str(val).replace("'", "''")
            return f"'{escaped}'"
    
    trade_dates = sorted({pd.Timestamp(d).date() for d in df["trade_date"]})
    start_date = trade_dates[0].isoformat()
    end_date = trade_dates[-1].isoformat()
    
    print(f"  → Deleting existing records for trade_date BETWEEN {start_date} AND {end_date}...")
    cursor.execute(
        f"DELETE FROM {fq_table} WHERE trade_date BETWEEN DATE('{start_date}') AND DATE('{end_date}')"
    )
    print(f"  ✓ Delete complete")
    
    # Build bulk INSERT statement with VALUES clauses
    print(f"  → Building bulk INSERT statement for {len(df)} records...")
    value_rows = []
    for idx, (_, row) in enumerate(df.iterrows()):
        symbol = format_value(row["symbol"])
        trade_datetime = format_value(pd.Timestamp(row["trade_datetime"]).to_pydatetime())
        trade_date = format_value(pd.Timestamp(row["trade_date"]).date())
        open_price = format_value(float(row["open_price"]) if pd.notna(row["open_price"]) else None)
        high_price = format_value(float(row["high_price"]) if pd.notna(row["high_price"]) else None)
        low_price = format_value(float(row["low_price"]) if pd.notna(row["low_price"]) else None)
        close_price = format_value(float(row["close_price"]) if pd.notna(row["close_price"]) else None)
        adj_close_price = format_value(float(row["adj_close_price"]) if pd.notna(row["adj_close_price"]) else None)
        volume = format_value(int(row["volume"]) if pd.notna(row["volume"]) else 0)
        source_provider = format_value(row["source_provider"])
        ingested_at_utc = format_value(pd.Timestamp(row["ingested_at_utc"]).to_pydatetime())
        
        value_rows.append(
            f"({symbol}, {trade_datetime}, {trade_date}, {open_price}, {high_price}, "
            f"{low_price}, {close_price}, {adj_close_price}, {volume}, {source_provider}, {ingested_at_utc})"
        )
    
    # Split into batches of 100 to avoid SQL statement size limits
    batch_size = 100
    for batch_idx in range(0, len(value_rows), batch_size):
        batch = value_rows[batch_idx:batch_idx + batch_size]
        batch_num = batch_idx // batch_size + 1
        total_batches = (len(value_rows) + batch_size - 1) // batch_size
        
        print(f"  → Batch {batch_num}/{total_batches}: Inserting {len(batch)} records...")
        
        insert_sql = f"""
            INSERT INTO {fq_table} (
                symbol, trade_datetime, trade_date, open_price, high_price, low_price,
                close_price, adj_close_price, volume, source_provider, ingested_at_utc
            )
            VALUES {','.join(batch)}
        """
        
        cursor.execute(insert_sql)
        print(f"  ✓ Batch {batch_num} complete")
    
    print(f"  ✓ Insert complete for {table_name}")



def write_audit_rows(cursor, run_id: str, run_ts: datetime, results: list[dict]):
    catalog = get_env("STOCK_CATALOG", "workspace")
    schema = get_env("RAW_SCHEMA", "raw_layer")
    fq_table = f"{catalog}.{schema}.ingest_audit"

    records = [(
        run_id,
        run_ts,
        r.get('symbol'),
        r.get('status'),
        int(r.get('rows', 0)),
        r.get('error')
    ) for r in results]

    cursor.executemany(
        f"""
        INSERT INTO {fq_table} (run_id, run_ts, symbol, status, rows_inserted, error_message)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        records,
    )


def main() -> None:
    symbols = load_stock_symbols()

    print(f"Fetching data for {len(symbols)} symbols: {symbols}")
    market_df = fetch_live_market_data(symbols)
    stock_df = market_df[~market_df["symbol"].str.contains(r"\^", na=False)].copy()
    index_df = market_df[market_df["symbol"].str.contains(r"\^", na=False)].copy()

    conn = sql.connect(
        server_hostname=get_env("DATABRICKS_HOST").replace("https://", ""),
        http_path=get_env("DATABRICKS_HTTP_PATH"),
        access_token=get_env("DATABRICKS_TOKEN"),
    )
    cursor = conn.cursor()

    try:
        print("[DB] Creating raw tables...")
        create_raw_tables(cursor)
        print(f"[DB] Upserting {len(stock_df)} stock records...")
        upsert_market_records(cursor, stock_df, "stock_market_prices")
        print(f"[DB] Upserting {len(index_df)} index records...")
        upsert_market_records(cursor, index_df, "market_index_prices")
        print("[DB] Committing transaction...")
        conn.commit()
        print("[DB] ✓ Success!")
        print(f"Inserted {len(stock_df)} stock rows and {len(index_df)} index rows.")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)


def get_databricks_secret(scope: str, key: str) -> str:
    """Read a secret from Databricks using the workspace PAT from env vars."""
    host = get_env("DATABRICKS_HOST", "").rstrip("/")
    token = get_env("DATABRICKS_TOKEN", "")
    if not host or not token or not scope or not key:
        return ""

    url = f"{host}/api/2.0/secrets/get"
    headers = {"Authorization": f"Bearer {token}"}
    params = {"scope": scope, "key": key}
    try:
        response = requests.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        payload = response.json()
        return str(payload.get("value", "")).strip()
    except Exception:
        return ""


def resolve_fyers_token() -> str:
    token = get_env("FYERS_TOKEN", "")
    if token:
        return token

    scope = get_env("DATABRICKS_SECRET_SCOPE", "market-data")
    key = get_env("FYERS_SECRET_KEY", "fyers_token")
    return get_databricks_secret(scope, key)
