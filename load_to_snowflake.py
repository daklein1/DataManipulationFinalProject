"""
load_to_snowflake.py
Cleans raw CSVs and loads them into Snowflake RAW and CLEAN schemas.

Usage:
    python load_to_snowflake.py

Requires:
    pip install pandas snowflake-connector-python python-dotenv

Set these environment variables (or create a .env file):
    SNOWFLAKE_ACCOUNT=your_account_identifier
    SNOWFLAKE_USER=your_username
    SNOWFLAKE_PASSWORD=your_password
    SNOWFLAKE_WAREHOUSE=your_warehouse
"""

import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# Snowflake connection
# ============================================================

def get_connection():
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database="STL_ENERGY",
    )


# ============================================================
# Weather cleaning
# ============================================================

def clean_weather(path="data/weather_raw.csv"):
    """
    Clean NOAA weather data:
    - Convert units (C -> F, mm -> inches)
    - Compute heating/cooling degree days
    - Drop rows missing temperature
    """
    df = pd.read_csv(path, parse_dates=["date"])

    print(f"Weather raw rows: {len(df)}")

    # NOAA stores temps in tenths of degrees C
    for col in ["TMAX", "TMIN", "TAVG"]:
        df[col] = pd.to_numeric(df[col], errors="coerce") / 10.0

    # NOAA stores precip in tenths of mm
    df["PRCP"] = pd.to_numeric(df["PRCP"], errors="coerce") / 10.0

    df["AWND"] = pd.to_numeric(df["AWND"], errors="coerce")

    # Drop rows with no temperature at all
    df = df.dropna(subset=["TMAX", "TMIN"])

    # Fill missing TAVG with average of TMAX/TMIN
    df["TAVG"] = df["TAVG"].fillna((df["TMAX"] + df["TMIN"]) / 2)

    # Convert to Fahrenheit
    def c_to_f(c):
        return c * 9 / 5 + 32

    df["TMAX_F"] = c_to_f(df["TMAX"])
    df["TMIN_F"] = c_to_f(df["TMIN"])
    df["TAVG_F"] = c_to_f(df["TAVG"])

    # Convert precip mm -> inches
    df["PRCP_IN"] = df["PRCP"] / 25.4

    # Convert wind m/s -> mph
    df["AWND_MPH"] = df["AWND"] * 2.237

    # Heating degree days: max(0, 65 - avg_temp_F)
    df["HEATING_DEGREE_DAYS"] = (65 - df["TAVG_F"]).clip(lower=0)

    # Cooling degree days: max(0, avg_temp_F - 65)
    df["COOLING_DEGREE_DAYS"] = (df["TAVG_F"] - 65).clip(lower=0)

    # Final clean columns
    clean = df[[
        "date", "TMAX_F", "TMIN_F", "TAVG_F",
        "PRCP_IN", "AWND_MPH", "HEATING_DEGREE_DAYS", "COOLING_DEGREE_DAYS"
    ]].copy()

    clean["date"] = clean["date"].astype(str)

    # Snowflake wants uppercase column names
    clean.columns = [c.upper() for c in clean.columns]

    print(f"Weather clean rows: {len(clean)}")
    return clean


# ============================================================
# Energy cleaning
# ============================================================

def clean_energy(path="data/energy_raw.csv"):
    """
    Clean EIA energy data:
    - Parse year and month from period string
    - Drop rows with missing price
    """
    df = pd.read_csv(path)

    print(f"Energy raw rows: {len(df)}")

    # period is "YYYY-MM"
    df["YEAR"] = df["period"].str[:4].astype(int)
    df["MONTH"] = df["period"].str[5:7].astype(int)

    df["PRICE_CENTS_PER_KWH"] = pd.to_numeric(df["price_cents_per_kwh"], errors="coerce")
    df["SECTOR"] = df["sector"].str.upper()
    df["STATE"] = df["state"].str.upper()

    df = df.dropna(subset=["PRICE_CENTS_PER_KWH"])

    clean = df[["YEAR", "MONTH", "SECTOR", "PRICE_CENTS_PER_KWH"]].copy()

    print(f"Energy clean rows: {len(clean)}")
    return clean


# ============================================================
# Snowflake loaders
# ============================================================

def load_raw(conn, df, schema, table):
    """Truncate and reload a raw table."""
    cursor = conn.cursor()
    cursor.execute(f"TRUNCATE TABLE {schema}.{table}")
    success, nchunks, nrows, _ = write_pandas(conn, df, table, schema=schema)
    print(f"  Loaded {nrows} rows into {schema}.{table}")


def load_clean_weather(conn, df):
    cursor = conn.cursor()
    cursor.execute("TRUNCATE TABLE CLEAN.WEATHER")
    success, nchunks, nrows, _ = write_pandas(conn, df, "WEATHER", schema="CLEAN")
    print(f"  Loaded {nrows} rows into CLEAN.WEATHER")


def load_clean_energy(conn, df):
    cursor = conn.cursor()
    cursor.execute("TRUNCATE TABLE CLEAN.ENERGY_PRICES")
    success, nchunks, nrows, _ = write_pandas(conn, df, "ENERGY_PRICES", schema="CLEAN")
    print(f"  Loaded {nrows} rows into CLEAN.ENERGY_PRICES")


# ============================================================
# Main
# ============================================================

def main():
    print("=== Cleaning data ===")
    weather_clean = clean_weather()
    energy_clean = clean_energy()

    weather_clean.to_csv("data/weather_clean.csv", index=False)
    energy_clean.to_csv("data/energy_clean.csv", index=False)
    print("Clean CSVs saved.")

    print("\n=== Connecting to Snowflake ===")
    conn = get_connection()
    conn.cursor().execute("USE DATABASE STL_ENERGY")

    print("\n=== Loading to Snowflake ===")
    load_clean_weather(conn, weather_clean)
    load_clean_energy(conn, energy_clean)

    conn.close()
    print("\nAll done!")


if __name__ == "__main__":
    main()
