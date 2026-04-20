"""
load_storm_events.py
Cleans and loads storm events data into Snowflake.

Run after fetch_storm_events.py has created data/storm_events_raw.csv.

Usage:
    python load_storm_events.py
"""

import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
import os
from dotenv import load_dotenv

load_dotenv()

RELEVANT_EVENTS = [
    "Tornado", "Thunderstorm Wind", "Flash Flood", "Flood",
    "Hail", "Lightning", "Winter Storm", "Ice Storm",
    "Blizzard", "Heavy Snow", "Extreme Cold/Wind Chill",
    "Excessive Heat", "Heat", "High Wind", "Funnel Cloud",
    "Tropical Storm", "Hurricane"
]

def get_connection():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database="STL_ENERGY",
    )


def clean_storm_events(path="data/storm_events_raw.csv"):
    df = pd.read_csv(path, low_memory=False)
    print(f"Storm events raw rows: {len(df)}")

    # Aggregate to monthly level per event type
    df["INJURIES_DIRECT"] = pd.to_numeric(df.get("injuries_direct", 0), errors="coerce").fillna(0)
    df["INJURIES_INDIRECT"] = pd.to_numeric(df.get("injuries_indirect", 0), errors="coerce").fillna(0)
    df["DEATHS_DIRECT"] = pd.to_numeric(df.get("deaths_direct", 0), errors="coerce").fillna(0)
    df["DEATHS_INDIRECT"] = pd.to_numeric(df.get("deaths_indirect", 0), errors="coerce").fillna(0)
    df["DAMAGE_USD"] = pd.to_numeric(df.get("damage_property_usd", 0), errors="coerce").fillna(0)

    df["TOTAL_INJURIES"] = df["INJURIES_DIRECT"] + df["INJURIES_INDIRECT"]
    df["TOTAL_DEATHS"] = df["DEATHS_DIRECT"] + df["DEATHS_INDIRECT"]
    df["EVENT_TYPE"] = df["event_type"].str.strip()
    df["YEAR"] = pd.to_numeric(df["year"], errors="coerce")
    df["MONTH"] = pd.to_numeric(df["month"], errors="coerce")

    # Aggregate by year, month, event type
    agg = df.groupby(["YEAR", "MONTH", "EVENT_TYPE"]).agg(
        EVENT_COUNT=("EVENT_TYPE", "count"),
        TOTAL_INJURIES=("TOTAL_INJURIES", "sum"),
        TOTAL_DEATHS=("TOTAL_DEATHS", "sum"),
        TOTAL_DAMAGE_USD=("DAMAGE_USD", "sum"),
    ).reset_index()

    # Add boolean flags per month
    agg["HAS_TORNADO"] = agg["EVENT_TYPE"].str.contains("Tornado", case=False)
    agg["HAS_FLOOD"] = agg["EVENT_TYPE"].str.contains("Flood", case=False)
    agg["HAS_EXTREME_HEAT"] = agg["EVENT_TYPE"].str.contains("Heat", case=False)
    agg["HAS_EXTREME_COLD"] = agg["EVENT_TYPE"].str.contains("Cold|Blizzard|Ice|Snow|Winter", case=False)

    agg.columns = [c.upper() for c in agg.columns]
    print(f"Storm events clean rows: {len(agg)}")
    return agg


def main():
    print("=== Cleaning storm events ===")
    df = clean_storm_events()
    df.to_csv("data/storm_events_clean.csv", index=False)
    print("Clean CSV saved.")

    print("\n=== Connecting to Snowflake ===")
    conn = get_connection()
    conn.cursor().execute("USE DATABASE STL_ENERGY")

    print("\n=== Loading to Snowflake ===")
    conn.cursor().execute("TRUNCATE TABLE CLEAN.STORM_EVENTS")
    success, nchunks, nrows, _ = write_pandas(conn, df, "STORM_EVENTS", schema="CLEAN")
    print(f"  Loaded {nrows} rows into CLEAN.STORM_EVENTS")

    conn.close()
    print("\nDone! Now run the INSERT in 03_storm_schema.sql to build MONTHLY_SUMMARY_WITH_STORMS.")


if __name__ == "__main__":
    main()
