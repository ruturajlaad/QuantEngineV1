````markdown
# Quant Engine

A production-oriented quantitative research engine built with Python.

The objective of this project is to build a modular quantitative research platform capable of ingesting, validating, storing, analyzing and backtesting financial market data using production-quality software engineering practices.

---

# Current Architecture

```
External Data Sources
        │
        ▼
     Providers
        │
        ▼
   ETL Pipelines
        │
        ▼
  Parquet Data Lake
        │
        ▼
   Factor Engine
        │
        ▼
    Strategies
        │
        ▼
 Portfolio Engine
        │
        ▼
  Backtesting Engine
```

---

# Project Structure

```
quant-engine/
│
├── config/
│   ├── __init__.py
│   └── settings.py
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── reports/
│
├── providers/
│   ├── __init__.py
│   └── yahoo.py
│
├── pipeline/
│   ├── __init__.py
│   ├── fetch_universe.py
│   └── fetch_prices.py
│
├── factors/
├── strategy/
├── portfolio/
├── tests/
├── utils/
│   ├── __init__.py
│   └── logger.py
│
├── requirements.txt
├── README.md
├── CHANGELOG.md
└── main.py
```

---

# Tech Stack

- Python
- Polars
- Pandas
- PyArrow
- Yahoo Finance (yfinance)

Planned additions

- DuckDB
- NumPy
- SciPy
- FastAPI
- Streamlit
- Plotly

---

# Design Philosophy

This project follows a layered architecture.

## Providers

Responsible for:

- Downloading market data
- Hiding third-party API details
- Returning standardized schemas

## Pipelines

Responsible for:

- Extract
- Transform
- Validate
- Load (ETL)

Pipelines never know how providers fetch data.

## Data Lake

All processed datasets are stored as Parquet files.

Current datasets:

- companies.parquet
- prices.parquet

Future datasets:

- income_statement.parquet
- balance_sheet.parquet
- cashflow.parquet
- factors.parquet

---

# ETL Pattern

Every pipeline follows the same lifecycle.

```
extract()

↓

transform()

↓

validate()

↓

load()
```

---

# Current Features

## Configuration

- Centralized project settings
- Shared filesystem paths
- No hardcoded paths

---

## Logging

- Shared application logger
- Structured pipeline logs

---

## Yahoo Provider

Implemented

- Historical OHLCV download
- Standardized schema
- Validation
- Metadata generation
- Polars DataFrame output

Standard schema:

| Column |
|---------|
| date |
| ticker |
| open |
| high |
| low |
| close |
| adj_close |
| volume |
| source |
| updated_at |

---

## Universe Pipeline

Input

```
NIFTY500 CSV
```

Output

```
companies.parquet
```

Features

- Column normalization
- Yahoo symbol generation
- Validation
- Metadata generation

---

## Price Pipeline

Input

```
companies.parquet
```

Output

```
prices.parquet
```

Features

- Full historical load
- Incremental loading
- Automatic append
- Duplicate removal
- Dataset sorting
- Validation before storage

---

# Incremental Loading

First run

```
2020-01-01
        │
        ▼
Current Date
```

Subsequent runs

```
Read prices.parquet
        │
        ▼
Find latest available date
        │
        ▼
Download only missing market data
        │
        ▼
Append
        │
        ▼
Deduplicate
        │
        ▼
Sort
        │
        ▼
Save
```

---

# Current Roadmap

- ✅ Configuration
- ✅ Logger
- ✅ Yahoo Provider
- ✅ Universe Pipeline
- ✅ Price Pipeline (Incremental)
- ⏳ Fundamental Data Pipeline
- ⏳ Factor Engine
- ⏳ Magic Formula Strategy
- ⏳ Portfolio Construction
- ⏳ Backtesting Engine
- ⏳ Performance Analytics
- ⏳ Dashboard
- ⏳ Live Trading

---

# Vision

Build a reusable quantitative research platform where strategies consume clean datasets rather than external APIs.

The long-term goal is to separate data engineering, factor research, portfolio construction and execution into independent modules that can evolve without affecting one another.
````
