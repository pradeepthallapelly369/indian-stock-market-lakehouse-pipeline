#!/usr/bin/env python3
"""
BSE/NSE Universe Loader
Loads constituent lists and filters by market cap ranking or user config.
"""

import os
import csv
import sys
from pathlib import Path

def load_constituents(seed_file="seeds/bse_nse_top_constituents.csv", top_n=None):
    """
    Load BSE/NSE constituents from seed file.
    
    Args:
        seed_file: Path to CSV with columns: symbol, exchange, company_name, sector, market_cap_rank
        top_n: If set, return only top N stocks by market_cap_rank (None = all)
    
    Returns:
        list of dicts with symbol, exchange, company_name, sector, market_cap_rank
    """
    constituents = []
    
    if not os.path.exists(seed_file):
        print(f"WARNING: Seed file not found: {seed_file}")
        return constituents
    
    with open(seed_file, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Convert market_cap_rank to int for sorting
            try:
                row['market_cap_rank'] = int(row['market_cap_rank'])
            except:
                row['market_cap_rank'] = 9999
            constituents.append(row)
    
    # Sort by market cap rank
    constituents.sort(key=lambda x: x['market_cap_rank'])
    
    if top_n:
        constituents = constituents[:top_n]
    
    return constituents

def get_symbols_list(seed_file="seeds/bse_nse_top_constituents.csv", top_n=None):
    """
    Return comma-separated list of symbols for use in ingestion.
    
    Args:
        seed_file: Path to CSV
        top_n: Return only top N stocks (None = all)
    
    Returns:
        Comma-separated string of symbols (e.g., "SBIN.NS,RELIANCE.NS,HDFCBANK.NS")
    """
    constituents = load_constituents(seed_file, top_n)
    symbols = [c['symbol'] for c in constituents]
    return ','.join(symbols)

def print_universe_summary(seed_file="seeds/bse_nse_top_constituents.csv", top_n=None):
    """Print summary of universe to console."""
    constituents = load_constituents(seed_file, top_n)
    print(f"\n{'='*80}")
    print(f"BSE/NSE Universe Summary (Top {top_n if top_n else 'All'} Stocks)")
    print(f"{'='*80}")
    print(f"{'Symbol':<15} {'Company':<30} {'Sector':<20} {'Rank':<5}")
    print(f"{'-'*80}")
    for const in constituents[:20]:  # Print first 20
        print(f"{const['symbol']:<15} {const['company_name']:<30} {const['sector']:<20} {const['market_cap_rank']:<5}")
    if len(constituents) > 20:
        print(f"... and {len(constituents) - 20} more stocks")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    # Example usage
    if len(sys.argv) > 1:
        top_n = int(sys.argv[1])
    else:
        top_n = 50  # Default to top 50
    
    # Get symbols and print universe
    symbols = get_symbols_list(top_n=top_n)
    print_universe_summary(top_n=top_n)
    print(f"STOCK_TICKERS={symbols}\n")
