"""
fetch_weather.py
Fetches daily weather data for St. Louis (Lambert Airport station)
from the NOAA Climate Data Online API and saves to CSV.

Usage:
    python fetch_weather.py --start 2015-01-01 --end 2024-12-31

Requires:
    pip install requests pandas
"""

import requests
import pandas as pd
import time
import argparse
import os
from datetime import datetime, timedelta

# St. Louis Lambert Airport -- main NOAA station for St. Louis
STATION_ID = "GHCND:USW00013994"

NOAA_API_URL = "https://www.ncei.noaa.gov/cdo-web/api/v2/data"

# Data types to pull
DATATYPES = ["TMAX", "TMIN", "TAVG", "PRCP", "AWND"]

def fetch_chunk(token, start_date, end_date, retries=5):
    """
    Fetch one chunk of weather data, with retries on 503 errors.
    """
    headers = {"token": token}
    params = {
        "datasetid": "GHCND",
        "stationid": STATION_ID,
        "startdate": start_date,
        "enddate": end_date,
        "datatypeid": ",".join(DATATYPES),
        "limit": 1000,
        "units": "metric",
    }

    for attempt in range(retries):
        response = requests.get(NOAA_API_URL, headers=headers, params=params)
        if response.status_code == 503:
            wait = 10 * (attempt + 1)
            print(f"  503 error, retrying in {wait}s (attempt {attempt+1}/{retries})...")
            time.sleep(wait)
            continue
        response.raise_for_status()
        data = response.json()
        return data.get("results", [])

    raise Exception(f"Failed after {retries} retries for {start_date} to {end_date}")


def fetch_all(token, start_date, end_date):
    """
    Iterates in 6-month chunks to avoid NOAA's 1000 record limit.
    """
    all_records = []
    current = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")

    while current <= end:
        # Use 6-month chunks instead of yearly
        if current.month <= 6:
            chunk_end = datetime(current.year, 6, 30)
        else:
            chunk_end = datetime(current.year, 12, 31)

        chunk_end = min(chunk_end, end)

        print(f"Fetching {current.strftime('%Y-%m-%d')} to {chunk_end.strftime('%Y-%m-%d')}...")
        records = fetch_chunk(
            token,
            current.strftime("%Y-%m-%d"),
            chunk_end.strftime("%Y-%m-%d")
        )
        all_records.extend(records)
        print(f"  Got {len(records)} records.")

        # Move to next chunk
        if current.month <= 6:
            current = datetime(current.year, 7, 1)
        else:
            current = datetime(current.year + 1, 1, 1)

        time.sleep(0.5)

    return all_records


def pivot_records(records):
    """
    NOAA returns one row per (date, datatype). Pivot to one row per date.
    """
    df = pd.DataFrame(records)
    if df.empty:
        raise ValueError("No records returned -- check your API token and date range.")

    df["date"] = pd.to_datetime(df["date"]).dt.date
    df_pivot = df.pivot_table(
        index=["date", "station"],
        columns="datatype",
        values="value",
        aggfunc="first"
    ).reset_index()

    df_pivot.columns.name = None

    # Fill in any missing datatype columns with None
    for col in DATATYPES:
        if col not in df_pivot.columns:
            df_pivot[col] = None

    df_pivot["STATION_NAME"] = "ST LOUIS LAMBERT INTL AP"
    return df_pivot[["date", "station", "STATION_NAME", "TMAX", "TMIN", "TAVG", "PRCP", "AWND"]]


def main():
    parser = argparse.ArgumentParser(description="Fetch NOAA weather data for St. Louis")
    parser.add_argument("--start", default="2015-01-01", help="Start date YYYY-MM-DD")
    parser.add_argument("--end", default="2024-12-31", help="End date YYYY-MM-DD")
    parser.add_argument("--token", default=os.environ.get("NOAA_API_TOKEN"), help="NOAA API token")
    parser.add_argument("--output", default="data/weather_raw.csv", help="Output CSV path")
    args = parser.parse_args()

    if not args.token:
        raise ValueError("NOAA API token required. Pass --token or set NOAA_API_TOKEN env variable.")

    print(f"Fetching St. Louis weather data from {args.start} to {args.end}...")
    records = fetch_all(args.token, args.start, args.end)
    df = pivot_records(records)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f"\nDone! {len(df)} days saved to {args.output}")


if __name__ == "__main__":
    main()
