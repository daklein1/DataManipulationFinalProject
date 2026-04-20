"""
visualize_storms.py
Generates visualizations combining storm events with electricity prices.

Usage:
    python visualize_storms.py

Requires:
    pip install matplotlib seaborn snowflake-connector-python pandas python-dotenv
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import matplotlib.patches as mpatches
import snowflake.connector
import os
from dotenv import load_dotenv

load_dotenv()


def get_data():
    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database="STL_ENERGY",
        schema="ANALYSIS"
    )

    query = """
        SELECT
            YEAR, MONTH,
            TO_DATE(YEAR || '-' || LPAD(MONTH, 2, '0') || '-01') AS PERIOD,
            AVG_TAVG_F,
            RES_PRICE,
            STORM_EVENT_COUNT,
            TOTAL_DAMAGE_USD,
            TOTAL_INJURIES,
            TOTAL_DEATHS,
            HAS_TORNADO,
            HAS_FLOOD,
            HAS_EXTREME_HEAT,
            HAS_EXTREME_COLD
        FROM ANALYSIS.MONTHLY_SUMMARY_WITH_STORMS
        ORDER BY YEAR, MONTH
    """

    df = pd.read_sql(query, conn)
    conn.close()
    df.columns = [c.lower() for c in df.columns]
    df["period"] = pd.to_datetime(df["period"])
    return df


# ============================================================
# Chart 1: Price over time with storm events marked
# ============================================================

def chart_price_with_storms(df, ax):
    ax.plot(df["period"], df["res_price"], color="#E8524A", linewidth=2, label="Residential Price")

    # Mark tornado months
    tornado_months = df[df["has_tornado"] == True]
    ax.scatter(tornado_months["period"], tornado_months["res_price"],
               color="#8B0000", s=80, zorder=5, label="Tornado month", marker="v")

    # Mark flood months
    flood_months = df[df["has_flood"] == True]
    ax.scatter(flood_months["period"], flood_months["res_price"],
               color="#1a5276", s=60, zorder=5, label="Flood month", marker="^")

    ax.set_ylabel("Price (cents/kWh)")
    ax.set_title("Residential Price with Major Weather Events (2015-2024)",
                 fontsize=13, fontweight="bold")
    ax.legend(loc="upper left")
    ax.grid(True, alpha=0.3)


# ============================================================
# Chart 2: Storm events per year (stacked bar)
# ============================================================

def chart_storms_by_year(df, ax):
    yearly = df.groupby("year").agg(
        tornadoes=("has_tornado", "sum"),
        floods=("has_flood", "sum"),
        heat=("has_extreme_heat", "sum"),
        cold=("has_extreme_cold", "sum"),
    ).reset_index()

    x = range(len(yearly))
    width = 0.6

    ax.bar(x, yearly["tornadoes"], width=width, label="Tornado", color="#8B0000")
    ax.bar(x, yearly["floods"], width=width, bottom=yearly["tornadoes"], label="Flood", color="#1a5276")
    ax.bar(x, yearly["heat"], width=width,
           bottom=yearly["tornadoes"] + yearly["floods"], label="Extreme Heat", color="#E8524A")
    ax.bar(x, yearly["cold"], width=width,
           bottom=yearly["tornadoes"] + yearly["floods"] + yearly["heat"],
           label="Extreme Cold", color="#4A90D9")

    ax.set_xticks(list(x))
    ax.set_xticklabels(yearly["year"].astype(int), rotation=45)
    ax.set_ylabel("Months with Event")
    ax.set_title("Major Weather Events per Year", fontsize=13, fontweight="bold")
    ax.legend()
    ax.grid(True, axis="y", alpha=0.3)


# ============================================================
# Chart 3: Price in storm vs non-storm months
# ============================================================

def chart_storm_vs_normal(df, ax):
    df["major_event"] = (
        df["has_tornado"] | df["has_flood"] |
        df["has_extreme_heat"] | df["has_extreme_cold"]
    )

    groups = df.groupby("major_event")["res_price"].apply(list)
    labels = ["No Major Event", "Major Weather Event"]
    data = [groups.get(False, []), groups.get(True, [])]
    colors = ["#4A90D9", "#E8524A"]

    bp = ax.boxplot(data, patch_artist=True, labels=labels)
    for patch, color in zip(bp["boxes"], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)

    ax.set_ylabel("Residential Price (cents/kWh)")
    ax.set_title("Price Distribution: Storm vs. Normal Months",
                 fontsize=13, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.3)


# ============================================================
# Chart 4: Property damage vs price
# ============================================================

def chart_damage_vs_price(df, ax):
    storm_months = df[df["total_damage_usd"] > 0].copy()
    storm_months["damage_millions"] = storm_months["total_damage_usd"] / 1_000_000

    scatter = ax.scatter(
        storm_months["damage_millions"],
        storm_months["res_price"],
        c=storm_months["avg_tavg_f"],
        cmap="RdYlBu_r",
        s=80,
        alpha=0.8
    )

    plt.colorbar(scatter, ax=ax, label="Avg Temp (F)")
    ax.set_xlabel("Property Damage (millions USD)")
    ax.set_ylabel("Residential Price (cents/kWh)")
    ax.set_title("Storm Damage vs. Electricity Price", fontsize=13, fontweight="bold")
    ax.grid(True, alpha=0.3)


# ============================================================
# Main
# ============================================================

def main():
    print("Pulling data from Snowflake...")
    df = get_data()
    print(f"Got {len(df)} months of data.")
    print(f"Tornado months: {df['has_tornado'].sum()}")
    print(f"Flood months: {df['has_flood'].sum()}")

    fig, axes = plt.subplots(2, 2, figsize=(18, 12))
    fig.suptitle("St. Louis Weather Shocks vs. Electricity Prices (2015-2024)",
                 fontsize=16, fontweight="bold", y=1.01)

    chart_price_with_storms(df, axes[0, 0])
    chart_storms_by_year(df, axes[0, 1])
    chart_storm_vs_normal(df, axes[1, 0])
    chart_damage_vs_price(df, axes[1, 1])

    plt.tight_layout()
    plt.savefig("storm_charts.png", dpi=150, bbox_inches="tight")
    print("Charts saved to storm_charts.png!")
    plt.show()


if __name__ == "__main__":
    main()
