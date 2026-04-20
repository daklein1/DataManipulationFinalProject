-- ============================================================
-- STL Weather vs. Energy Prices -- Snowflake Schema Setup
-- Run this first to create all tables
-- ============================================================

USE DATABASE STL_ENERGY;
USE WAREHOUSE dklein_wh;

CREATE DATABASE IF NOT EXISTS STL_ENERGY;
USE DATABASE STL_ENERGY;
CREATE SCHEMA IF NOT EXISTS RAW;
CREATE SCHEMA IF NOT EXISTS CLEAN;
CREATE SCHEMA IF NOT EXISTS ANALYSIS;

-- ============================================================
-- RAW TABLES (data lands here straight from APIs)
-- ============================================================
USE SCHEMA RAW;

CREATE TABLE IF NOT EXISTS WEATHER_RAW (
    DATE        DATE,
    STATION     VARCHAR(50),
    STATION_NAME VARCHAR(100),
    TMAX        FLOAT,
    TMIN        FLOAT,
    TAVG        FLOAT,
    PRCP        FLOAT,
    AWND        FLOAT,
    LOADED_AT   TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS ENERGY_RAW (
    PERIOD      VARCHAR(10),
    STATE       VARCHAR(5),
    SECTOR      VARCHAR(50),
    PRICE       FLOAT,
    REVENUE     FLOAT,
    SALES       FLOAT,
    LOADED_AT   TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

-- ============================================================
-- CLEAN TABLES (normalized, typed, deduplicated)
-- ============================================================
USE SCHEMA CLEAN;

CREATE TABLE IF NOT EXISTS WEATHER (
    DATE                VARCHAR(20),
    TMAX_F              FLOAT,
    TMIN_F              FLOAT,
    TAVG_F              FLOAT,
    PRCP_IN             FLOAT,
    AWND_MPH            FLOAT,
    HEATING_DEGREE_DAYS FLOAT,
    COOLING_DEGREE_DAYS FLOAT
);

CREATE TABLE IF NOT EXISTS ENERGY_PRICES (
    YEAR        INT,
    MONTH       INT,
    SECTOR      VARCHAR(50),
    PRICE_CENTS_PER_KWH FLOAT,
    PRIMARY KEY (YEAR, MONTH, SECTOR)
);

-- ============================================================
-- ANALYSIS TABLES
-- ============================================================
USE SCHEMA ANALYSIS;

CREATE TABLE IF NOT EXISTS MONTHLY_SUMMARY (
    YEAR                INT,
    MONTH               INT,
    AVG_TMAX_F          FLOAT,
    AVG_TMIN_F          FLOAT,
    AVG_TAVG_F          FLOAT,
    TOTAL_PRCP_IN       FLOAT,
    TOTAL_HDD           FLOAT,
    TOTAL_CDD           FLOAT,
    RES_PRICE           FLOAT,
    COM_PRICE           FLOAT,
    IND_PRICE           FLOAT,
    PRIMARY KEY (YEAR, MONTH)
);
