# Quant Engine V1

A research-oriented quantitative investment engine for Indian equities.

The long-term objective is to build a systematic long-term investment strategy combining:

* Value / Magic Formula
* Momentum
* Risk
* Trend
* Other quantitative factors

The strategy will eventually be evaluated through historical backtesting and designed for monthly review and quarterly portfolio rebalancing.

---

## Current Status

### Data Pipeline

* [x] NIFTY 500 universe created
* [x] Standardized company universe
* [x] Companies stored in Parquet
* [x] Yahoo Finance price provider
* [x] Standardized price schema
* [x] Historical price download
* [x] Incremental price updates
* [x] Automatic append
* [x] Deduplication
* [x] Sorting
* [x] Price data stored in Parquet
* [x] 500-stock price dataset validated

### Factor Engine

#### Momentum

* [x] 1-month return
* [x] 3-month return
* [x] 6-month return
* [x] 9-month return
* [x] 12-month return
* [x] 12-1 momentum
* [x] Manual validation against raw price data
* [x] Momentum factor persisted to Parquet
* [x] Saved factor data successfully reloaded and validated

#### Risk

* [ ] Annualized volatility
* [ ] Maximum drawdown
* [ ] Downside volatility

#### Other Factors

* [ ] Trend
* [ ] Liquidity
* [ ] Fundamentals
* [ ] Magic Formula
* [ ] Additional factors

### Strategy Engine

* [ ] Factor normalization
* [ ] Cross-sectional ranking
* [ ] Factor combination
* [ ] Composite score
* [ ] Stock selection
* [ ] Portfolio construction
* [ ] Position sizing
* [ ] Monthly review
* [ ] Quarterly rebalance

### Backtesting

* [ ] Historical portfolio simulation
* [ ] Transaction costs
* [ ] Slippage
* [ ] Benchmark comparison
* [ ] Performance metrics
* [ ] Drawdown analysis
* [ ] Factor attribution

---

# Architecture

```text
                    Quant Engine V1
                           |
                           v
                  +------------------+
                  |  Universe Data   |
                  +--------+---------+
                           |
                           v
                  +------------------+
                  |   Price Data     |
                  |   Yahoo Finance  |
                  +--------+---------+
                           |
                           v
                  +------------------+
                  |  Factor Engine   |
                  +--------+---------+
                           |
             +-------------+-------------+
             |             |             |
             v             v             v
        Momentum         Risk          Trend
             |             |             |
             +-------------+-------------+
                           |
                           v
                  +------------------+
                  | Factor Ranking   |
                  +--------+---------+
                           |
                           v
                  +------------------+
                  | Strategy Engine  |
                  +--------+---------+
                           |
                           v
                  +------------------+
                  | Portfolio /      |
                  | Backtest Engine  |
                  +------------------+
```

---

# Project Structure

```text
Quant Engine V1/
│
├── config/
│   ├── __init__.py
│   └── settings.py
│
├── data/
│   ├── raw/
│   │   └── universe/
│   │
│   ├── processed/
│   │   ├── companies.parquet
│   │   ├── prices.parquet
│   │   └── factors/
│   │       └── momentum.parquet
│   │
│   └── reports/
│
├── factors/
│   ├── __init__.py
│   └── momentum.py
│
├── providers/
│   ├── __init__.py
│   └── yahoo.py
│
├── tests/
│   ├── __init__.py
│   ├── test_yahoo_provider.py
│   ├── test_momentum.py
│   └── test_momentum_manual.py
│
├── utils/
│   ├── __init__.py
│   └── logger.py
│
├── requirements.txt
├── README.md
└── CHANGELOG.md
```

---

# Price Data

The price pipeline currently downloads historical daily OHLCV data using Yahoo Finance.

## Standardized Schema

```text
date
ticker
open
high
low
close
adj_close
volume
source
updated_at
```

Price data is stored at:

```text
data/processed/prices.parquet
```

## Incremental Updates

The pipeline supports incremental updates.

For example, if the existing dataset ends at:

```text
2026-08-07
```

and new market data is available for:

```text
2026-08-08
```

the pipeline fetches the missing period instead of downloading the complete historical dataset again.

The resulting dataset is:

1. Appended
2. Deduplicated
3. Sorted
4. Persisted to Parquet

This approach reduces unnecessary downloads and keeps the price pipeline efficient as the dataset grows.

---

# Momentum Factor

The first quantitative factor implemented is **Momentum**.

The engine currently calculates:

```text
return_1m
return_3m
return_6m
return_9m
return_12m
momentum_12_1
```

The primary momentum signal is:

```text
12-1 Momentum
```

This excludes approximately the most recent month from the 12-month lookback period.

## Momentum 12-1

Conceptually:

```text
Momentum 12-1 =

Price approximately 1 month ago
--------------------------------
Price approximately 12 months ago
                - 1
```

The resulting factor dataset is stored at:

```text
data/processed/factors/momentum.parquet
```

### Current Dataset

```text
~711k observations
500 stocks
```

---

# Momentum Validation

The 12-1 momentum calculation was independently validated using raw adjusted closing prices.

For `ATHERENERG` on `2026-08-07`:

```text
Price 21 trading observations ago:
1218.400024

Price 252 trading observations ago:
395.950012
```

Manual calculation:

```text
(1218.400024 / 395.950012) - 1
= 2.077156173
```

Engine result:

```text
2.077156173
```

Difference:

```text
0.0
```

Result:

```text
PASS
```

This confirms that the engine's 12-1 momentum calculation matches the independently calculated result for the validation case.

---

# Factor Persistence

The momentum pipeline follows the following workflow:

```text
Load Price Dataset
        ↓
Calculate Momentum Factors
        ↓
Save Factor Dataset
        ↓
Persist to Parquet
        ↓
Reload Saved Dataset
        ↓
Validate Row Count
        ↓
Validate Stock Count
        ↓
Display Latest Momentum Ranking
```

Momentum factor data is persisted at:

```text
data/processed/factors/momentum.parquet
```

---

# Environment Setup

The project uses a Python virtual environment.

## Create Virtual Environment

```bash
python -m venv .venv
```

## Activate on Windows

```powershell
.venv\Scripts\Activate.ps1
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

# Running Tests

Run tests from the project root.

## Yahoo Finance Provider

```bash
python -m tests.test_yahoo_provider
```

## Momentum Factor

```bash
python -m tests.test_momentum
```

## Manual Momentum Validation

```bash
python -m tests.test_momentum_manual
```

---

# Development Philosophy

The engine is being developed incrementally.

Each factor follows the same development workflow:

```text
Implement
   ↓
Test
   ↓
Manual Validation
   ↓
Persist
   ↓
Document
   ↓
Commit
   ↓
Move to Next Factor
```

This keeps the research pipeline reproducible and makes it easier to identify errors before multiple factors are combined.

---

# Roadmap

## Phase 1 — Data Infrastructure

* [x] Universe
* [x] Price data
* [x] Incremental updates
* [x] Data validation

## Phase 2 — Factor Engine

* [x] Momentum
* [ ] Risk
* [ ] Trend
* [ ] Liquidity
* [ ] Fundamentals
* [ ] Magic Formula

## Phase 3 — Ranking Engine

* [ ] Cross-sectional ranking
* [ ] Percentile / normalized scores
* [ ] Factor weighting
* [ ] Composite score

## Phase 4 — Strategy

* [ ] Stock selection
* [ ] Portfolio construction
* [ ] Position sizing
* [ ] Monthly monitoring
* [ ] Quarterly rebalancing

## Phase 5 — Backtesting

* [ ] Historical simulation
* [ ] Transaction costs
* [ ] Slippage
* [ ] Benchmark comparison
* [ ] Performance metrics
* [ ] Drawdown analysis
* [ ] Factor attribution

## Phase 6 — Production Pipeline

Eventually, the entire process should be executable through a single pipeline:

```text
Update Prices
     ↓
Calculate Factors
     ↓
Update Factor Datasets
     ↓
Rank Stocks
     ↓
Generate Portfolio
     ↓
Generate Research Report
```

---

# Current Architecture Direction

The project is intentionally being built from the bottom up:

```text
Data
  ↓
Factors
  ↓
Ranking
  ↓
Strategy
  ↓
Portfolio
  ↓
Backtesting
  ↓
Production
```

The priority is to establish reliable and independently validated data and factor calculations before introducing portfolio construction and backtesting logic.

---

# Changelog

For detailed development history, see [`CHANGELOG.md`](CHANGELOG.md).

---

# Disclaimer

This project is for **research, educational, and quantitative-development purposes**.

It is **not investment advice**.
