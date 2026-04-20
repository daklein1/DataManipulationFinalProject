"""
visualize.py
Pulls data from Snowflake and generates 5 charts:
1. Temperature vs. residential price over time
2. Seasonal price comparison (bar chart)
3. Residential price trends by season over time
4. Year-over-year price trends
5. Residential price heatmap by month and year

Usage:
    python visualize.py

Requires:
    pip install matplotlib seaborn snowflake-connector-python pandas python-dotenv
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns
import snowflake.connector
import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# Connect and pull data
# ============================================================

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
            TOTAL_HDD,
            TOTAL_CDD,
            RES_PRICE,
            COM_PRICE,
            IND_PRICE,
            CASE
                WHEN MONTH IN (12, 1, 2) THEN 'Winter'
                WHEN MONTH IN (3, 4, 5)  THEN 'Spring'
                WHEN MONTH IN (6, 7, 8)  THEN 'Summer'
                ELSE 'Fall'
            END AS SEASON
        FROM ANALYSIS.MONTHLY_SUMMARY
        ORDER BY YEAR, MONTH
    """

    df = pd.read_sql(query, conn)
    conn.close()
    df.columns = [c.lower() for c in df.columns]
    df["period"] = pd.to_datetime(df["period"])
    df["season"] = df["season"].str.capitalize()
    return df


# ============================================================
# Chart 1: Temperature vs. Residential Price Over Time
# ============================================================

def chart_temp_vs_price(df, ax1):
    ax2 = ax1.twinx()

    ax1.plot(df["period"], df["avg_tavg_f"], color="#4A90D9", linewidth=1.5, label="Avg Temp (°F)")
    ax1.fill_between(df["period"], df["avg_tavg_f"], alpha=0.1, color="#4A90D9")
    ax2.plot(df["period"], df["res_price"], color="#E8524A", linewidth=2, label="Residential Price")

    ax1.set_ylabel("Average Temperature (°F)", color="#4A90D9")
    ax2.set_ylabel("Price (cents/kWh)", color="#E8524A")
    ax1.set_title("St. Louis Temperature vs. Residential Electricity Price (2015–2024)", fontsize=13, fontweight="bold")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

    ax1.tick_params(axis="y", labelcolor="#4A90D9")
    ax2.tick_params(axis="y", labelcolor="#E8524A")
    ax1.grid(True, alpha=0.3)


# ============================================================
# Chart 2: Seasonal Price Comparison (bar chart)
# ============================================================

def chart_seasonal(df, ax):
    season_order = ["Winter", "Spring", "Summer", "Fall"]
    colors = ["#4A90D9", "#E8524A", "#F5A623"]

    seasonal = df.groupby("season")[["res_price", "com_price", "ind_price"]].mean()
    seasonal = seasonal.reindex(season_order).reset_index()

    x = range(len(season_order))
    width = 0.25

    ax.bar([i - width for i in x], seasonal["res_price"], width=width, label="Residential", color=colors[0])
    ax.bar([i for i in x], seasonal["com_price"], width=width, label="Commercial", color=colors[1])
    ax.bar([i + width for i in x], seasonal["ind_price"], width=width, label="Industrial", color=colors[2])

    ax.set_xticks(list(x))
    ax.set_xticklabels(season_order)
    ax.set_ylabel("Avg Price (cents/kWh)")
    ax.set_title("Average Electricity Price by Season", fontsize=13, fontweight="bold")
    ax.legend()
    ax.grid(True, axis="y", alpha=0.3)


# ============================================================
# Chart 3: Residential Price Trends by Season Over Time
# ============================================================

def chart_seasonal_trends(df, ax):
    season_order = ["Winter", "Spring", "Summer", "Fall"]
    colors = ["#4A90D9", "#82C46C", "#E8524A", "#F5A623"]

    for season, color in zip(season_order, colors):
        seasonal_yearly = df[df["season"] == season].groupby("year")["res_price"].mean().reset_index()
        ax.plot(seasonal_yearly["year"], seasonal_yearly["res_price"],
                marker="o", color=color, linewidth=2, label=season)

    ax.set_xlabel("Year")
    ax.set_ylabel("Avg Residential Price (cents/kWh)")
    ax.set_title("Residential Price Trends by Season (2015–2024)", fontsize=13, fontweight="bold")
    ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    ax.legend()
    ax.grid(True, alpha=0.3)


# ============================================================
# Chart 4: Year-over-Year Price Trends (all sectors)
# ============================================================

def chart_yoy(df, ax):
    yearly = df.groupby("year")[["res_price", "com_price", "ind_price"]].mean().reset_index()

    ax.plot(yearly["year"], yearly["res_price"], marker="o", color="#4A90D9", linewidth=2, label="Residential")
    ax.plot(yearly["year"], yearly["com_price"], marker="s", color="#E8524A", linewidth=2, label="Commercial")
    ax.plot(yearly["year"], yearly["ind_price"], marker="^", color="#F5A623", linewidth=2, label="Industrial")

    ax.set_xlabel("Year")
    ax.set_ylabel("Avg Price (cents/kWh)")
    ax.set_title("Year-over-Year Electricity Price Trends in Missouri", fontsize=13, fontweight="bold")
    ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    ax.legend()
    ax.grid(True, alpha=0.3)


# ============================================================
# Chart 5: Heatmap of residential price by month and year
# ============================================================

def chart_heatmap(df, ax):
    pivot = df.pivot(index="month", columns="year", values="res_price")
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    sns.heatmap(
        pivot,
        ax=ax,
        cmap="YlOrRd",
        annot=True,
        fmt=".1f",
        linewidths=0.5,
        linecolor="white",
        cbar_kws={"label": "Price (cents/kWh)"},
        yticklabels=month_labels
    )
    ax.set_title("Residential Price Heatmap (cents/kWh)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Year")
    ax.set_ylabel("Month")


# ============================================================
# Main
# ============================================================

def main():
    print("Pulling data from Snowflake...")
    df = get_data()
    print(f"Got {len(df)} months of data.")

    fig, axes = plt.subplots(2, 3, figsize=(24, 10))
    fig.suptitle("St. Louis Weather vs. Electricity Prices (2015–2024)",
                 fontsize=16, fontweight="bold", y=1.01)

    chart_temp_vs_price(df, axes[0, 0])
    chart_seasonal(df, axes[0, 1])
    chart_seasonal_trends(df, axes[0, 2])
    chart_yoy(df, axes[1, 0])
    chart_heatmap(df, axes[1, 1])

    # Hide the unused 6th subplot
    axes[1, 2].set_visible(False)

    plt.tight_layout()
    plt.savefig("charts.png", dpi=150, bbox_inches="tight")
    print("Charts saved to charts.png!")
    plt.show()


if __name__ == "__main__":
    main()
