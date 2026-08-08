"""Lightweight Fyers historical fetch helper.

This is a minimal, configurable scaffold that attempts to query a Fyers-style
historical endpoint and return OHLCV as a pandas.DataFrame with a datetime
index. The exact endpoint URL and token are read from environment variables so
you can adapt this to your Fyers developer setup without changing code.

If you prefer, replace this implementation with the official Fyers SDK calls.
"""
from __future__ import annotations

import os
from datetime import datetime
from typing import Iterable

import pandas as pd
import requests


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def get_databricks_secret(scope: str, key: str) -> str:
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


def fetch_ohlcv_for_symbols(symbols: Iterable[str], start: str, end: str, interval: str = "1d") -> dict[str, pd.DataFrame]:
    """Fetch OHLCV for multiple symbols from a configured Fyers endpoint.

    - `FYERS_HIST_URL` should be a URL accepting query params: symbol, from, to, resolution
    - `FYERS_TOKEN` should be the access token for Authorization

    Returns a mapping symbol -> DataFrame (datetime index, columns: Open, High, Low, Close, Volume)
    """
    url = get_env("FYERS_HIST_URL", "https://api.fyers.in/data-rest/v2/history")
    token = resolve_fyers_token()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    results: dict[str, pd.DataFrame] = {}
    for sym in symbols:
        params = {
            "symbol": sym,
            "resolution": interval.replace("d", "D").replace("1d", "D"),
            "date_format": "0",
            "range_from": start,
            "range_to": end,
            "cont_flag": "1",
        }
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=30)
            resp.raise_for_status()
            payload = resp.json()
        except Exception as exc:
            # On any error return an empty frame for this symbol (caller will fallback)
            results[sym] = pd.DataFrame()
            continue

        # Attempt to parse common response shapes: {"candles": [[ts, o,h,l,c,v], ...]}
        candles = None
        if isinstance(payload, dict):
            candles = payload.get("candles") or payload.get("data") or payload.get("series")

        if not candles:
            results[sym] = pd.DataFrame()
            continue

        df = pd.DataFrame(candles)
        # Expect first column is epoch ms or date string
        if df.shape[1] >= 6:
            df = df.iloc[:, :6]
            df.columns = ["ts", "open", "high", "low", "close", "volume"]
            try:
                # ts might be epoch milliseconds
                df["ts"] = pd.to_datetime(df["ts"], unit="ms", origin="unix")
            except Exception:
                df["ts"] = pd.to_datetime(df["ts"])
            df = df.set_index("ts")
            results[sym] = df.rename(columns={"open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"})
        else:
            results[sym] = pd.DataFrame()

    return results
