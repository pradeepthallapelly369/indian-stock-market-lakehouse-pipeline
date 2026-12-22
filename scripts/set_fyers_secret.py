#!/usr/bin/env python3
"""Create a Databricks secret scope and store the Fyers token securely.

Usage:
    python3 scripts/set_fyers_secret.py

Required env vars:
    DATABRICKS_HOST
    DATABRICKS_TOKEN
    FYERS_TOKEN
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def main() -> None:
    host = get_env("DATABRICKS_HOST", "").rstrip("/")
    token = get_env("DATABRICKS_TOKEN", "")
    fyers_token = get_env("FYERS_TOKEN", "")
    scope = get_env("DATABRICKS_SECRET_SCOPE", "market-data")
    key = get_env("FYERS_SECRET_KEY", "fyers_token")

    if not host or not token:
        raise SystemExit("Set DATABRICKS_HOST and DATABRICKS_TOKEN first")
    if not fyers_token:
        raise SystemExit("Set FYERS_TOKEN first")

    create_scope_url = f"{host}/api/2.0/secrets/scopes/create"
    create_secret_url = f"{host}/api/2.0/secrets/put"
    headers = {"Authorization": f"Bearer {token}"}

    # Create scope (ignore if already exists)
    try:
        requests.post(create_scope_url, headers=headers, json={"scope": scope}, timeout=30).raise_for_status()
    except Exception:
        pass

    # Put secret
    payload = {"scope": scope, "key": key, "string_value": fyers_token}
    response = requests.post(create_secret_url, headers=headers, json=payload, timeout=30)
    response.raise_for_status()

    print(f"Stored Fyers token in Databricks secret scope '{scope}' key '{key}'")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)
