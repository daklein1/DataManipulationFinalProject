-- ============================================================
-- STL Weather vs. Energy Prices -- Analysis Queries
-- Run these after data is loaded into Snowflake
-- ============================================================

USE DATABASE STL_ENERGY;
USE WAREHOUSE dklein_wh;

-- ============================================================
-- STEP 1: Build the monthly summary table
-- ============================================================

INSERT OVERWRITE INTO ANALYSIS.MONTHLY_SUMMARY
SELECT
    e.YEAR,
    e.MONTH,
    AVG(w.TMAX_F)               AS AVG_TMAX_F,
    AVG(w.TMIN_F)               AS AVG_TMIN_F,
    AVG(w.TAVG_F)               AS AVG_TAVG_F,
    SUM(w.PRCP_IN)              AS TOTAL_PRCP_IN,
    SUM(w.HEATING_DEGREE_DAYS)  AS TOTAL_HDD,
    SUM(w.COOLING_DEGREE_DAYS)  AS TOTAL_CDD,
    MAX(CASE WHEN e.SECTOR = 'RESIDENTIAL' THEN e.PRICE_CENTS_PER_KWH END) AS RES_PRICE,
    MAX(CASE WHEN e.SECTOR = 'COMMERCIAL'  THEN e.PRICE_CENTS_PER_KWH END) AS COM_PRICE,
    MAX(CASE WHEN e.SECTOR = 'INDUSTRIAL'  THEN e.PRICE_CENTS_PER_KWH END) AS IND_PRICE
FROM CLEAN.ENERGY_PRICES e
JOIN CLEAN.WEATHER w
    ON e.YEAR  = YEAR(TO_DATE(w.DATE))
    AND e.MONTH = MONTH(TO_DATE(w.DATE))
GROUP BY e.YEAR, e.MONTH
ORDER BY e.YEAR, e.MONTH;


-- ============================================================
-- QUERY 1: Average energy price by season
-- ============================================================

SELECT
    CASE
        WHEN MONTH IN (12, 1, 2) THEN 'Winter'
        WHEN MONTH IN (3, 4, 5)  THEN 'Spring'
        WHEN MONTH IN (6, 7, 8)  THEN 'Summer'
        ELSE 'Fall'
    END AS SEASON,
    ROUND(AVG(AVG_TAVG_F), 1)   AS AVG_TEMP_F,
    ROUND(AVG(TOTAL_HDD), 0)    AS AVG_HDD,
    ROUND(AVG(TOTAL_CDD), 0)    AS AVG_CDD,
    ROUND(AVG(RES_PRICE), 3)    AS AVG_RES_PRICE,
    ROUND(AVG(COM_PRICE), 3)    AS AVG_COM_PRICE,
    ROUND(AVG(IND_PRICE), 3)    AS AVG_IND_PRICE
FROM ANALYSIS.MONTHLY_SUMMARY
GROUP BY SEASON
ORDER BY AVG_RES_PRICE DESC;


-- ============================================================
-- QUERY 2: Hottest and coldest months
-- ============================================================

SELECT
    YEAR,
    MONTH,
    ROUND(AVG_TAVG_F, 1)    AS AVG_TEMP_F,
    ROUND(TOTAL_HDD, 0)     AS HDD,
    ROUND(TOTAL_CDD, 0)     AS CDD,
    ROUND(RES_PRICE, 3)     AS RES_PRICE,
    CASE
        WHEN AVG_TAVG_F >= 80 THEN 'Extreme Heat'
        WHEN AVG_TAVG_F <= 25 THEN 'Extreme Cold'
        ELSE 'Normal'
    END AS TEMP_CATEGORY
FROM ANALYSIS.MONTHLY_SUMMARY
WHERE AVG_TAVG_F >= 80 OR AVG_TAVG_F <= 25
ORDER BY ABS(AVG_TAVG_F - 55) DESC
LIMIT 20;


-- ============================================================
-- QUERY 3: HDD/CDD vs. residential price buckets
-- ============================================================

SELECT
    CASE
        WHEN TOTAL_HDD > 800 THEN 'Very High Heating (>800 HDD)'
        WHEN TOTAL_HDD > 400 THEN 'High Heating (400-800 HDD)'
        WHEN TOTAL_CDD > 400 THEN 'High Cooling (>400 CDD)'
        WHEN TOTAL_CDD > 200 THEN 'Moderate Cooling (200-400 CDD)'
        ELSE 'Mild Month'
    END AS DEMAND_CATEGORY,
    COUNT(*)                    AS MONTHS,
    ROUND(AVG(RES_PRICE), 3)    AS AVG_RES_PRICE,
    ROUND(MIN(RES_PRICE), 3)    AS MIN_RES_PRICE,
    ROUND(MAX(RES_PRICE), 3)    AS MAX_RES_PRICE
FROM ANALYSIS.MONTHLY_SUMMARY
GROUP BY DEMAND_CATEGORY
ORDER BY AVG_RES_PRICE DESC;


-- ============================================================
-- QUERY 4: Year-over-year price trends
-- ============================================================

SELECT
    YEAR,
    ROUND(AVG(AVG_TAVG_F), 1)   AS AVG_ANNUAL_TEMP_F,
    ROUND(SUM(TOTAL_HDD), 0)    AS ANNUAL_HDD,
    ROUND(SUM(TOTAL_CDD), 0)    AS ANNUAL_CDD,
    ROUND(AVG(RES_PRICE), 3)    AS AVG_RES_PRICE,
    ROUND(AVG(COM_PRICE), 3)    AS AVG_COM_PRICE,
    ROUND(AVG(IND_PRICE), 3)    AS AVG_IND_PRICE
FROM ANALYSIS.MONTHLY_SUMMARY
GROUP BY YEAR
ORDER BY YEAR;


-- ============================================================
-- QUERY 5: Full month-by-month detail for charting
-- ============================================================

SELECT
    YEAR,
    MONTH,
    TO_DATE(YEAR || '-' || LPAD(MONTH, 2, '0') || '-01') AS PERIOD,
    ROUND(AVG_TAVG_F, 1)    AS AVG_TEMP_F,
    ROUND(TOTAL_HDD, 0)     AS HDD,
    ROUND(TOTAL_CDD, 0)     AS CDD,
    ROUND(RES_PRICE, 3)     AS RES_PRICE_CENTS_KWH,
    ROUND(COM_PRICE, 3)     AS COM_PRICE_CENTS_KWH,
    ROUND(IND_PRICE, 3)     AS IND_PRICE_CENTS_KWH
FROM ANALYSIS.MONTHLY_SUMMARY
ORDER BY YEAR, MONTH;
