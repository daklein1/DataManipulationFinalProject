"""
run_pipeline.py
Master script -- runs the entire pipeline end to end.

Usage:
    python run_pipeline.py

Make sure your .env file is configured first (see README.md).
"""

import subprocess
import sys
import os
from dotenv import load_dotenv
load_dotenv()


def run(cmd, desc):
    print(f"\n{'='*50}")
    print(f"STEP: {desc}")
    print(f"{'='*50}")
    result = subprocess.run(cmd, shell=True)
    if result.returncode != 0:
        print(f"\nERROR: Step failed -- '{desc}'")
        sys.exit(1)


def main():
    # Load env for date range config
    start = os.environ.get("DATA_START", "2015-01-01")
    end   = os.environ.get("DATA_END",   "2024-12-31")
    eia_start = start[:7]  # YYYY-MM
    eia_end   = end[:7]

    run(
        f"python fetch_weather.py --start {start} --end {end}",
        "Fetch NOAA weather data"
    )
    run(
        f"python fetch_energy.py --start {eia_start} --end {eia_end}",
        "Fetch EIA energy price data"
    )
    run(
        "python load_to_snowflake.py",
        "Clean data and load to Snowflake"
    )
    run(
        "python fetch_storm_events.py",
        "Fetch NOAA storm events data"
    )
    run(
        "python load_storm_events.py",
        "Clean and load storm events to Snowflake"
    )

    print("\n" + "="*50)
    print("Pipeline complete! Now run the SQL analysis queries:")
    print("  02_analysis.sql")
    print("="*50)


if __name__ == "__main__":
    main()
