# STL Weather vs. Energy Prices
### CSE 3104 Data Engineering Project

Does extreme heat or cold in St. Louis drive up electricity prices?

---

## Setup

### 1. Install dependencies
```bash
pip install requests pandas snowflake-connector-python python-dotenv
```

### 2. Get API keys
- **NOAA:** https://www.ncdc.noaa.gov/cdo-web/token (free, emailed instantly)
- **EIA:** https://www.eia.gov/opendata/register.php (free, instant)

### 3. Set up Snowflake
- Create a free trial at https://snowflake.com
- Note your account identifier (found in the URL: `xxxx.snowflakecomputing.com`)

### 4. Create your .env file
Copy `.env.example` to `.env` and fill in your credentials:
```bash
cp .env.example .env
```

### 5. Create the Snowflake schema
Run `sql/01_schema.sql` in your Snowflake worksheet.

### 6. Run the full pipeline
```bash
python run_pipeline.py
```

### 7. Run analysis queries
Run `sql/02_analysis.sql` in your Snowflake worksheet.

---

## Project Structure
```
stl_energy_project/
├── run_pipeline.py          # Master pipeline runner
├── scripts/
│   ├── fetch_weather.py     # Pulls NOAA weather data -> data/weather_raw.csv
│   ├── fetch_energy.py      # Pulls EIA energy prices -> data/energy_raw.csv
│   └── load_to_snowflake.py # Cleans CSVs and loads into Snowflake
├── sql/
│   ├── 01_schema.sql        # Creates all Snowflake tables
│   └── 02_analysis.sql      # Analysis queries
├── data/                    # Auto-created, holds raw and clean CSVs
└── .env                     # Your credentials (never commit this!)
```

---

## Data Sources
- **Weather:** NOAA Climate Data Online, Lambert Airport Station (USW00013994)
- **Energy:** EIA Retail Electricity Sales, Missouri
