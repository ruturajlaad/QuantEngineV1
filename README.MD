# Quant Engine V1

A production-oriented quantitative research engine built with Python.

The objective of this project is to build a modular quantitative research platform capable of ingesting, validating, storing, analyzing and eventually backtesting financial market data using production-quality software engineering practices.

The engine is being developed around a long-term multi-factor investment strategy combining:

- Fundamental factors
- Momentum
- Risk
- Additional quantitative factors
- Portfolio construction
- Systematic rebalancing
- Historical backtesting

---

# Current Architecture

```text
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
        │
        ▼
 Performance Analytics


 # Project Structure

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
│   ├── __init__.py
│   ├── momentum.py
│   └── risk.py
│
├── strategy/
├── portfolio/
├── tests/
│
├── utils/
│   ├── __init__.py
│   └── logger.py
│
├── requirements.txt
├── README.md
├── CHANGELOG.md
└── main.py



Tech Stack
Current
Python
Polars
NumPy
Pandas
PyArrow
yfinance
Parquet
Planned
DuckDB
SciPy
FastAPI
Streamlit
Plotly
Design Philosophy

The project follows a layered architecture.

The core principle is:

Data engineering, factor research, strategy logic and portfolio construction should remain independent modules.

This allows the system to evolve without tightly coupling the strategy to any specific external data provider.

Providers

Providers are responsible for interacting with external data sources.

Responsibilities:

Download market data
Hide third-party API implementation details
Normalize provider-specific schemas
Return standardized Polars DataFrames
Provide metadata required by downstream pipelines

Currently implemented:

Yahoo Finance provider
Pipelines

Pipelines are responsible for ETL operations.

Every pipeline follows:

Extract
   ↓
Transform
   ↓
Validate
   ↓
Load

Pipelines do not contain provider-specific API logic.

Data Lake

Processed datasets are stored as Parquet files.

Current datasets:

data/processed/
│
├── companies.parquet
├── prices.parquet
│
└── factors/
    ├── momentum.parquet
    └── risk.parquet

Planned datasets include:

income_statement.parquet
balance_sheet.parquet
cashflow.parquet

Fundamental data ingestion is currently being evaluated because obtaining reliable historical fundamental data at scale is significantly more difficult than obtaining market price data.

Configuration

Centralized configuration is maintained through:

config/settings.py

The configuration contains shared project paths and factor-related settings.

The objective is to avoid hardcoded filesystem paths throughout the codebase.

Logging

The project uses a shared application logger.

Logging provides:

Pipeline progress
Provider operations
Factor calculation status
Validation information
Dataset statistics
Error reporting

Example:

2026-08-09 14:47:18 | INFO | factors.risk |
Calculating rolling maximum drawdown
Universe Pipeline
Input
NIFTY 500 CSV
Output
companies.parquet

The universe pipeline handles:

CSV ingestion
Column normalization
Company metadata
Yahoo Finance symbol generation
Validation
Standardized Parquet storage

The current research universe contains approximately:

500 stocks
Price Pipeline
Input
companies.parquet
Output
prices.parquet

The price pipeline currently supports:

Historical price ingestion
Incremental loading
Automatic append
Deduplication
Dataset sorting
Validation
Progress logging
Standardized market data schema
Standard Price Schema
Column	Description
date	Trading date
ticker	Stock ticker
open	Open price
high	High price
low	Low price
close	Close price
adj_close	Adjusted close
volume	Trading volume
source	Data provider
updated_at	Dataset update timestamp
Incremental Price Loading

The price pipeline does not redownload the entire historical dataset every time it runs.

First Run
2020-01-01
     │
     ▼
Current Available Date

The initial run downloads the required historical dataset.

Subsequent Runs
Read prices.parquet
        │
        ▼
Find latest available date
        │
        ▼
Determine missing dates
        │
        ▼
Download only missing market data
        │
        ▼
Append new data
        │
        ▼
Deduplicate
        │
        ▼
Sort
        │
        ▼
Validate
        │
        ▼
Save prices.parquet

This allows the market data layer to be updated incrementally.

Factor Engine

The Factor Engine transforms historical market data into quantitative signals and risk measurements.

The current implementation contains:

Momentum
Risk

Additional factors will be added independently.

Each factor is designed to:

Accept standardized market data
Calculate the factor
Validate the result
Return a standardized DataFrame
Persist the factor dataset when required
Momentum Factor

The momentum factor is implemented in:

factors/momentum.py
Current Signals

The engine calculates:

1-month return
3-month return
6-month return
9-month return
12-month return
12-1 momentum

The primary momentum signal is:

12-1 Momentum

which measures approximately 12 months of price appreciation while excluding the most recent month.

Conceptually:

Momentum(12-1)
=
Price(t-21)
---------------- - 1
Price(t-252)

where the lookback periods are based on trading days.

Momentum Dataset

Output:

data/processed/factors/momentum.parquet

Current schema:

Column	Description
date	Trading date
ticker	Stock ticker
return_1m	1-month return
return_3m	3-month return
return_6m	6-month return
return_9m	9-month return
return_12m	12-month return
momentum_12_1	12-1 momentum
Risk Factors

Risk factors are implemented in:

factors/risk.py

The current Risk V1 implementation contains:

Daily returns
252-day annualized volatility
252-day rolling maximum drawdown
Annualized Volatility

Volatility is calculated using the standard deviation of daily returns over the trailing 252 trading days.

Annualized Volatility
=
Daily Standard Deviation × √252

This provides a standardized measure of historical price variability.

Maximum Drawdown

Maximum drawdown measures the largest peak-to-trough decline within the trailing 252 trading days.

Conceptually:

Drawdown
=
Current Price / Running Peak - 1

The maximum drawdown is the worst drawdown observed within the rolling window.

Drawdown values are therefore:

0%

or negative.

For example:

-10%  → 10% drawdown
-35%  → 35% drawdown
Risk Dataset

Output:

data/processed/factors/risk.parquet

Current schema:

Column	Description
date	Trading date
ticker	Stock ticker
daily_return	Daily price return
volatility_252	Annualized 252-day volatility
max_drawdown_252	Rolling 252-day maximum drawdown
Risk Factor Optimization

The initial maximum drawdown implementation used Python-level rolling calculations.

This was replaced with a vectorized NumPy implementation using sliding windows and cumulative maximum calculations.

Approximate performance improvement on the current dataset:

Previous implementation
~83 seconds

Optimized implementation
~3–4 seconds

The optimized implementation was independently validated against the original/manual calculation to ensure that performance improvements did not change the mathematical result.

Factor Validation

The project uses multiple levels of validation.

1. Structural Validation

Checks:

Expected schema
Expected row count
Expected stock count
Required columns
Missing values
Mathematical constraints
2. Manual Mathematical Validation

Selected stocks are independently calculated outside the factor implementation.

For example:

Manual Calculation
        │
        ▼
Expected Result
        │
        ▼
Factor Engine Result
        │
        ▼
Compare

The Risk factor has been manually validated using TCS.

The calculated maximum drawdown matched exactly:

Manual:
-0.38463942025818576

Engine:
-0.38463942025818576

Difference:
0.0
3. Persistence Validation

Factor datasets are:

Calculated
   ↓
Written to Parquet
   ↓
Reloaded
   ↓
Validated

This ensures that the persisted dataset can actually be consumed by downstream components.

Current Factor Pipeline

The current factor workflow is:

prices.parquet
      │
      ├───────────────┐
      │               │
      ▼               ▼
 Momentum            Risk
      │               │
      ▼               ▼
momentum.parquet   risk.parquet

Eventually this will become:

prices.parquet
      │
      ▼
Factor Engine
      │
      ├── Momentum
      ├── Risk
      ├── Quality
      ├── Value
      ├── Trend
      └── Other Factors
      │
      ▼
Factor Dataset
      │
      ▼
Strategy Engine
Fundamental Data

Fundamental data is an important component of the long-term strategy, particularly for the Magic Formula component.

The intended fundamental dataset includes metrics such as:

Income Statement
Revenue
EBIT / Operating Profit
Net Profit
Balance Sheet
Total Debt
Cash
Shareholders' Equity
Fixed Assets
Current Assets
Current Liabilities
Market Data
Market Capitalization

The current project is not yet treating the fundamental data pipeline as production-ready.

The main challenge is obtaining reliable historical fundamental data for approximately 500 companies over multiple years without depending on expensive proprietary APIs.

Therefore, the fundamental pipeline remains a separate research task rather than blocking development of the factor engine.

Strategy Development

The long-term strategy is intended to combine multiple quantitative signals.

The initial concept is:

Fundamental Quality / Value
          +
      Momentum
          +
         Risk
          +
   Additional Factors
          │
          ▼
     Composite Score
          │
          ▼
      Stock Ranking
          │
          ▼
   Portfolio Selection

The strategy is intended for long-term investing rather than high-frequency trading.

The expected portfolio process is:

Monthly
   │
   ▼
Update market/factor data
   │
   ▼
Review signals
   │
   ▼
Quarterly
   │
   ▼
Rebalance portfolio

The exact factor weights, ranking methodology and portfolio construction rules will be determined through research and backtesting rather than hardcoded assumptions.

Backtesting

Planned backtesting functionality will allow the strategy to be evaluated historically.

The backtesting engine will eventually handle:

Historical factor signals
Portfolio formation
Rebalancing
Transaction costs
Position sizing
Portfolio returns
Benchmark comparison
Drawdowns
Volatility
Sharpe ratio
Other performance metrics

A major design requirement is avoiding look-ahead bias.

Fundamental information must only become available to the strategy after the corresponding information/publication date.

Portfolio Engine

The future portfolio engine will transform factor rankings into actual portfolio weights.

Planned responsibilities:

Stock selection
Position sizing
Portfolio constraints
Maximum position limits
Sector constraints
Risk controls
Rebalancing
Transaction cost modelling
Development Principles

The project prioritizes:

Correctness

Financial calculations must be independently validated before being used by the strategy.

Reproducibility

The same input dataset should produce the same factor output.

Modularity

Providers, pipelines, factors, strategies and portfolio construction should remain independent.

Performance

Large datasets should be processed using vectorized and columnar operations where appropriate.

Observability

Important pipeline operations should be logged.

Data Integrity

Datasets should be validated, deduplicated and sorted before being persisted.

No Look-Ahead Bias

Backtests must only use information that would have been available at the time.

Current Roadmap
Completed
✅ Project foundation
✅ Configuration
✅ Shared logger
✅ Yahoo Finance provider
✅ NIFTY 500 universe pipeline
✅ Company metadata dataset
✅ Historical price pipeline
✅ Incremental price ingestion
✅ Automatic append
✅ Deduplication
✅ Dataset sorting
✅ Price validation
✅ Momentum factor
✅ Momentum persistence
✅ Momentum manual validation
✅ Risk factor
✅ 252-day volatility
✅ 252-day maximum drawdown
✅ Risk manual validation
✅ Risk persistence
✅ Risk performance optimization
In Progress
⏳ Fundamental data pipeline
⏳ Additional factor research
⏳ Factor combination methodology
Planned
⏳ Magic Formula strategy
⏳ Composite factor ranking
⏳ Portfolio construction
⏳ Backtesting engine
⏳ Transaction cost modelling
⏳ Performance analytics
⏳ Benchmark comparison
⏳ Research reports
⏳ Dashboard
⏳ Live/paper trading infrastructure
Version History

Current milestone:

v0.6.0
Risk Factors

Major milestones:

v0.1.0  Project Foundation
v0.2.0  Universe Pipeline
v0.3.0  Production Price Pipeline
v0.5.0  Momentum Factor
v0.6.0  Risk Factors

Detailed changes are maintained in:

CHANGELOG.md
Vision

Build a reusable quantitative research platform where strategies consume clean, validated datasets rather than directly depending on external APIs.

The long-term goal is to create a modular system separating:

Data Engineering
       │
       ▼
Factor Research
       │
       ▼
Strategy Research
       │
       ▼
Portfolio Construction
       │
       ▼
Backtesting
       │
       ▼
Performance Analytics
       │
       ▼
Execution