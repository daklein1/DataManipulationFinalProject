"""
fetch_energy.py
Fetches monthly Missouri electricity retail prices by sector
from the EIA API v2 and saves to CSV.

Usage:
    python fetch_energy.py --start 2015-01 --end 2024-12

Requires:
    pip install requests pandas
"""

import requests
import pandas as pd
import argparse
import os

EIA_API_URL = "https://api.eia.gov/v2/electricity/retail-sales/data/"

# Sectors to pull: residential, commercial, industrial
SECTORS = {
    "RES": "residential",
    "COM": "commercial",
    "IND": "industrial",
}


def fetch_sector(api_key, sector_code, start, end):
    """
    Fetch monthly retail electricity prices for Missouri for one sector.
    """
    params = {
        "api_key": api_key,
        "frequency": "monthly",
        "data[0]": "price",
        "data[1]": "revenue",
        "data[2]": "sales",
        "facets[stateid][]": "MO",
        "facets[sectorid][]": sector_code,
        "start": start,
        "end": end,
        "sort[0][column]": "period",
        "sort[0][direction]": "asc",
        "offset": 0,
        "length": 5000,
    }

    response = requests.get(EIA_API_URL, params=params)
    response.raise_for_status()
    data = response.json()

    records = data.get("response", {}).get("data", [])
    if not records:
        print(f"  Warning: no data returned for sector {sector_code}")
        return []

    return records


def fetch_all(api_key, start, end):
    """
    Fetch all sectors and combine into a single DataFrame.
    """
    all_dfs = []

    for code, name in SECTORS.items():
        print(f"Fetching {name} prices for Missouri ({start} to {end})...")
        records = fetch_sector(api_key, code, start, end)
        if not records:
            continue

        df = pd.DataFrame(records)
        df["sector"] = name
        all_dfs.append(df)
        print(f"  Got {len(df)} months.")

    if not all_dfs:
        raise ValueError("No data returned -- check your API key and parameters.")

    combined = pd.concat(all_dfs, ignore_index=True)
    return combined


def clean(df):
    """
    Rename and select relevant columns.
    """
    df = df.rename(columns={
        "period": "period",
        "stateid": "state",
        "price": "price_cents_per_kwh",
        "revenue": "revenue_million_dollars",
        "sales": "sales_million_kwh",
    })

    cols = ["period", "state", "sector", "price_cents_per_kwh", "revenue_million_dollars", "sales_million_kwh"]
    existing = [c for c in cols if c in df.columns]
    return df[existing]


def main():
    parser = argparse.ArgumentParser(description="Fetch EIA electricity prices for Missouri")
    parser.add_argument("--start", default="2015-01", help="Start period YYYY-MM")
    parser.add_argument("--end", default="2024-12", help="End period YYYY-MM")
    parser.add_argument("--api-key", default=os.environ.get("EIA_API_KEY"), help="EIA API key")
    parser.add_argument("--output", default="data/energy_raw.csv", help="Output CSV path")
    args = parser.parse_args()

    if not args.api_key:
        raise ValueError("EIA API key required. Pass --api-key or set EIA_API_KEY env variable.")

    df = fetch_all(args.api_key, args.start, args.end)
    df = clean(df)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f"\nDone! {len(df)} rows saved to {args.output}")


if __name__ == "__main__":
    main()
