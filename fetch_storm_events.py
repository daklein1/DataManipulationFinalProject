"""
fetch_storm_events.py
Downloads NOAA Storm Events data for Missouri (2015-2024).
Storm events include tornadoes, severe thunderstorms, floods, hail, etc.

Usage:
    python fetch_storm_events.py

No API key required - downloads directly from NOAA's server.
"""

import requests
import pandas as pd
import os
import gzip
import io
import re

NOAA_STORM_BASE = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"

RELEVANT_EVENTS = [
    "Tornado", "Thunderstorm Wind", "Flash Flood", "Flood",
    "Hail", "Lightning", "Winter Storm", "Ice Storm",
    "Blizzard", "Heavy Snow", "Extreme Cold/Wind Chill",
    "Excessive Heat", "Heat", "High Wind", "Funnel Cloud",
    "Tropical Storm", "Hurricane"
]


def get_filename_for_year(year):
    """
    Fetch the directory listing and extract the correct filename for the given year.
    """
    response = requests.get(NOAA_STORM_BASE, timeout=30)
    response.raise_for_status()

    # Use regex to extract just the filenames from the HTML listing
    pattern = rf'StormEvents_details-ftp_v1\.0_d{year}_c\d{{8}}\.csv\.gz'
    matches = re.findall(pattern, response.text)

    if not matches:
        return None

    # Use the last match (most recently updated file for that year)
    return matches[-1]


def fetch_year(year):
    """
    Download and filter storm events for Missouri for a given year.
    """
    filename = get_filename_for_year(year)
    if not filename:
        print(f"  Could not find file for {year}, skipping.")
        return None

    url = NOAA_STORM_BASE + filename
    print(f"  Downloading {filename}...")

    r = requests.get(url, timeout=120)
    r.raise_for_status()

    # Decompress and read
    with gzip.open(io.BytesIO(r.content), 'rt', encoding='latin-1') as f:
        df = pd.read_csv(f, low_memory=False)

    # Filter to Missouri only
    df = df[df["STATE"] == "MISSOURI"].copy()

    # Filter to relevant event types
    df = df[df["EVENT_TYPE"].isin(RELEVANT_EVENTS)].copy()

    # Filter to St. Louis area
    df = df[
        df["CZ_NAME"].str.upper().str.contains("ST. LOUIS|ST LOUIS|SAINT LOUIS", na=False)
    ].copy()

    return df


def clean(df):
    """
    Select and rename relevant columns, parse dates.
    """
    cols = {
        "BEGIN_YEARMONTH": "year_month",
        "BEGIN_DAY": "day",
        "STATE": "state",
        "CZ_NAME": "county_zone",
        "EVENT_TYPE": "event_type",
        "INJURIES_DIRECT": "injuries_direct",
        "INJURIES_INDIRECT": "injuries_indirect",
        "DEATHS_DIRECT": "deaths_direct",
        "DEATHS_INDIRECT": "deaths_indirect",
        "DAMAGE_PROPERTY": "damage_property",
        "DAMAGE_CROPS": "damage_crops",
        "TOR_F_SCALE": "tornado_f_scale",
    }

    existing = {k: v for k, v in cols.items() if k in df.columns}
    df = df[list(existing.keys())].rename(columns=existing)

    df["year_month"] = df["year_month"].astype(str)
    df["year"] = df["year_month"].str[:4].astype(int)
    df["month"] = df["year_month"].str[4:6].astype(int)

    def parse_damage(val):
        if pd.isna(val) or val == "":
            return 0.0
        val = str(val).strip().upper()
        if val.endswith("K"):
            return float(val[:-1]) * 1_000
        elif val.endswith("M"):
            return float(val[:-1]) * 1_000_000
        elif val.endswith("B"):
            return float(val[:-1]) * 1_000_000_000
        try:
            return float(val)
        except:
            return 0.0

    if "damage_property" in df.columns:
        df["damage_property_usd"] = df["damage_property"].apply(parse_damage)
    if "damage_crops" in df.columns:
        df["damage_crops_usd"] = df["damage_crops"].apply(parse_damage)

    return df


def main():
    all_dfs = []

    for year in range(2015, 2025):
        print(f"Fetching storm events for {year}...")
        try:
            df = fetch_year(year)
            if df is not None and len(df) > 0:
                df = clean(df)
                all_dfs.append(df)
                print(f"  Found {len(df)} St. Louis area events.")
            else:
                print(f"  No relevant events found for {year}.")
        except Exception as e:
            print(f"  Error for {year}: {e}")

    if not all_dfs:
        print("No data collected.")
        return

    combined = pd.concat(all_dfs, ignore_index=True)
    os.makedirs("data", exist_ok=True)
    combined.to_csv("data/storm_events_raw.csv", index=False)
    print(f"\nDone! {len(combined)} total storm events saved to data/storm_events_raw.csv")


if __name__ == "__main__":
    main()
