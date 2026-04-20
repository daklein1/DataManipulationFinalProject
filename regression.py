"""
regression.py
Builds a linear regression model to test the correlation between
weather variables and residential electricity prices in St. Louis.

Usage:
    python regression.py

Requires:
    pip install scikit-learn statsmodels snowflake-connector-python pandas python-dotenv
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import snowflake.connector
import os
from dotenv import load_dotenv
import statsmodels.api as sm
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.preprocessing import StandardScaler

load_dotenv()


# ============================================================
# Pull data from Snowflake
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
            YEAR,
            MONTH,
            AVG_TAVG_F,
            TOTAL_HDD,
            TOTAL_CDD,
            TOTAL_PRCP_IN,
            RES_PRICE,
            STORM_EVENT_COUNT,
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

    # Convert booleans to integers
    for col in ["has_tornado", "has_flood", "has_extreme_heat", "has_extreme_cold"]:
        df[col] = df[col].astype(int)

    return df


# ============================================================
# Run regression
# ============================================================

def run_regression(df):
    # Features and target
    feature_cols = [
        "avg_tavg_f",
        "total_hdd",
        "total_cdd",
        "storm_event_count",
        "has_tornado",
        "has_flood",
        "year"
    ]

    X = df[feature_cols].copy()
    y = df["res_price"].copy()

    # Add constant for intercept (statsmodels requires this)
    X_const = sm.add_constant(X)

    # ---- Statsmodels OLS (for statistical detail) ----
    model = sm.OLS(y, X_const).fit()
    print("\n" + "="*60)
    print("REGRESSION RESULTS")
    print("="*60)
    print(model.summary())

    return model, X, y, feature_cols


# ============================================================
# Visualize regression results
# ============================================================

def plot_results(model, X, y, feature_cols, df):
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle("Regression Analysis: Weather vs. Electricity Price",
                 fontsize=15, fontweight="bold")

    # --- Chart 1: Actual vs Predicted ---
    y_pred = model.predict(sm.add_constant(X))

    axes[0, 0].scatter(y, y_pred, alpha=0.6, color="#4A90D9", s=50)
    axes[0, 0].plot([y.min(), y.max()], [y.min(), y.max()],
                    color="#E8524A", linewidth=2, linestyle="--", label="Perfect fit")
    axes[0, 0].set_xlabel("Actual Price (cents/kWh)")
    axes[0, 0].set_ylabel("Predicted Price (cents/kWh)")
    axes[0, 0].set_title("Actual vs. Predicted Residential Price", fontweight="bold")
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)

    r2 = r2_score(y, y_pred)
    mae = mean_absolute_error(y, y_pred)
    axes[0, 0].annotate(f"R² = {r2:.3f}\nMAE = {mae:.3f} cents/kWh",
                        xy=(0.05, 0.88), xycoords="axes fraction",
                        fontsize=11, bbox=dict(boxstyle="round", facecolor="white", alpha=0.8))

    # --- Chart 2: Coefficients (feature importance) ---
    coefs = model.params[1:]  # exclude intercept
    pvals = model.pvalues[1:]
    colors = ["#E8524A" if p < 0.05 else "#AAAAAA" for p in pvals]

    axes[0, 1].barh(feature_cols, coefs, color=colors)
    axes[0, 1].axvline(x=0, color="black", linewidth=0.8)
    axes[0, 1].set_xlabel("Coefficient (effect on price per unit)")
    axes[0, 1].set_title("Regression Coefficients\n(red = statistically significant, p < 0.05)",
                          fontweight="bold")
    axes[0, 1].grid(True, axis="x", alpha=0.3)

    # --- Chart 3: Residuals over time ---
    residuals = y - y_pred
    period = pd.to_datetime(df["year"].astype(str) + "-" +
                            df["month"].astype(str).str.zfill(2) + "-01")

    axes[1, 0].scatter(period, residuals, alpha=0.6, color="#4A90D9", s=40)
    axes[1, 0].axhline(y=0, color="#E8524A", linewidth=1.5, linestyle="--")
    axes[1, 0].set_xlabel("Date")
    axes[1, 0].set_ylabel("Residual (cents/kWh)")
    axes[1, 0].set_title("Residuals Over Time", fontweight="bold")
    axes[1, 0].grid(True, alpha=0.3)

    # --- Chart 4: Temperature vs price with regression line ---
    axes[1, 1].scatter(df["avg_tavg_f"], y, alpha=0.5, color="#4A90D9", s=40, label="Actual")

    # Simple univariate regression line for temperature
    temp_range = np.linspace(df["avg_tavg_f"].min(), df["avg_tavg_f"].max(), 100)
    simple_model = np.polyfit(df["avg_tavg_f"], y, 2)  # quadratic fit
    poly_line = np.polyval(simple_model, temp_range)
    axes[1, 1].plot(temp_range, poly_line, color="#E8524A", linewidth=2.5,
                    label="Quadratic trend")

    axes[1, 1].set_xlabel("Average Monthly Temperature (F)")
    axes[1, 1].set_ylabel("Residential Price (cents/kWh)")
    axes[1, 1].set_title("Temperature vs. Price with Trend Line", fontweight="bold")
    axes[1, 1].legend()
    axes[1, 1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig("regression_charts.png", dpi=150, bbox_inches="tight")
    print("\nCharts saved to regression_charts.png!")
    plt.show()


# ============================================================
# Print key findings summary
# ============================================================

def print_summary(model, feature_cols):
    print("\n" + "="*60)
    print("KEY FINDINGS SUMMARY")
    print("="*60)
    print(f"R-squared: {model.rsquared:.3f} ({model.rsquared*100:.1f}% of price variation explained)")
    print(f"Adjusted R-squared: {model.rsquared_adj:.3f}")
    print(f"F-statistic p-value: {model.f_pvalue:.6f}")
    print()
    print("Statistically significant predictors (p < 0.05):")
    for var in feature_cols:
        pval = model.pvalues[var]
        coef = model.params[var]
        if pval < 0.05:
            direction = "increases" if coef > 0 else "decreases"
            print(f"  - {var}: price {direction} by {abs(coef):.4f} cents/kWh per unit (p={pval:.4f})")

    print()
    print("Not statistically significant (p >= 0.05):")
    for var in feature_cols:
        pval = model.pvalues[var]
        if pval >= 0.05:
            print(f"  - {var} (p={pval:.4f})")


# ============================================================
# Main
# ============================================================

def main():
    print("Pulling data from Snowflake...")
    df = get_data()
    print(f"Got {len(df)} months of data.")

    model, X, y, feature_cols = run_regression(df)
    print_summary(model, feature_cols)
    plot_results(model, X, y, feature_cols, df)


if __name__ == "__main__":
    main()
