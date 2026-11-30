# Quant Engine V1

A quantitative research and portfolio backtesting platform built with Python.

Quant Engine V1 provides a structured environment for designing, configuring, executing and comparing systematic investment strategies against market benchmarks.

The platform combines a modular quantitative research engine with a Streamlit interface, allowing users to evaluate strategy performance, portfolio construction, execution behaviour and risk characteristics.

---

## Overview

Quant Engine is designed around a simple principle:

**A quantitative strategy should be evaluated not only by its returns, but also by its execution assumptions, risk characteristics and performance relative to an appropriate benchmark.**

V1 focuses on providing an interactive research environment with:

- Configurable investment strategies
- Historical portfolio backtesting
- Whole-share execution and cash management
- Benchmark comparison
- Portfolio risk analytics
- Multi-strategy performance comparison

## Key Features

### 1. Research Workbench

An interactive Streamlit application for configuring and running multiple investment strategies.

- Configure multiple strategies within a research session
- Maintain individual strategy configurations
- Execute and monitor strategy runs
- Compare completed strategies
- Review portfolio performance and holdings

### 2. Backtesting Engine

A modular backtesting engine designed to simulate portfolio execution over historical market data.

Core capabilities include:

- Historical portfolio simulation
- Portfolio initialization and cash management
- Whole-share position sizing
- Buy and sell order execution
- Sell-before-buy execution sequencing
- Insufficient-cash validation
- Overselling prevention
- Trade and executed-trade tracking
- Portfolio state and holdings history

### 3. Benchmark Comparison

Evaluate strategy performance against supported market benchmarks.

Currently supported:

| Benchmark | Yahoo Finance Symbol |
|---|---|
| NIFTY 50 | `^NSEI` |
| NIFTY 500 | `^CRSLDX` |
| S&P BSE SENSEX | `^BSESN` |

Benchmark comparisons use common available dates to improve comparability between strategy and benchmark performance.

### 4. Performance Analytics

The analytics engine provides a range of portfolio performance and risk measurements.

**Return metrics**
- Total return
- CAGR
- Excess return
- Excess CAGR

**Risk metrics**
- Annualized volatility
- Sharpe ratio
- Maximum drawdown
- Calmar ratio

**Comparative analytics**
- Strategy versus benchmark performance
- Benchmark-relative risk measurements
- Common-date return comparisons
- Portfolio equity curve comparison

### 5. Multi-Strategy Comparison

Compare multiple strategies within the same research session.

- Strategy performance leaderboard
- Comparative performance metrics
- Normalized equity curves
- Common-date comparison
- Individual strategy status and configuration

---

## Architecture

The application follows a modular architecture that separates research workflows, backtesting logic, execution and analytics.

```text
              Streamlit Research App
                       |
                       v
                Research Layer
                       |
          +------------+------------+
          |            |            |
          v            v            v
       Datasets     Strategies   Comparison
          |            |
          +------------+
                       |
                       v
                Backtesting Engine
                       |
          +------------+------------+
          |            |            |
          v            v            v
       Execution    Portfolio    Scheduler
          |          State
          +------------+
                       |
                       v
                Results Layer
                       |
                       v
                Analytics Engine
                       |
                       v
              Benchmark Comparison
```

### Main Modules

| Module | Responsibility |
|---|---|
| `research/` | Research application, datasets, strategy services, session management and comparison |
| `backtest/` | Backtesting engine, execution, portfolio state, results and analytics |
| `strategy/` | Strategy implementations and related logic |
| `portfolio/` | Portfolio construction and supporting components |
| `factors/` | Quantitative factor calculations |
| `providers/` | External market data providers |
| `pipeline/` | Data ingestion and processing |
| `config/` | Centralized project configuration |
| `data/` | Persisted market and factor datasets |
| `tests/` | Automated regression and unit tests |

---

## Project Structure

```text
QuantEngineV1/
|
|-- backtest/
|   |-- analytics.py
|   |-- benchmark.py
|   |-- benchmark_loader.py
|   |-- calendar.py
|   |-- config.py
|   |-- engine.py
|   |-- executed_trade.py
|   |-- execution.py
|   |-- portfolio_state.py
|   |-- result.py
|   |-- scheduler.py
|   |-- trade.py
|
|-- research/
|   |-- app.py
|   |-- comparison.py
|   |-- datasets.py
|   |-- service.py
|   |-- session.py
|
|-- strategy/
|-- portfolio/
|-- factors/
|-- providers/
|-- pipeline/
|-- config/
|-- data/
|-- utils/
|
|-- tests/
|-- requirements.txt
|-- run_backtest.py
|-- verify_benchmarks.py
|-- CHANGELOG.MD
|-- README.MD
```

---

## Quantitative Methodology

Quant Engine is designed to support systematic investment research using historical market data and quantitative signals.

The broader research framework includes:

- Momentum
- Risk
- Value
- Quality
- Trend
- Portfolio construction

The current factor and strategy implementations are developed independently from the backtesting engine. This separation allows strategy logic to evolve without coupling it to execution or performance measurement.

Fundamental data ingestion and additional factor research remain areas of ongoing development.

---

## Execution Assumptions

Backtesting results depend on the assumptions used to simulate portfolio execution.

The current engine incorporates the following constraints:

- Positions are traded in whole shares.
- Orders are processed with sell-before-buy sequencing.
- The engine prevents overselling existing positions.
- Purchases are constrained by available cash.
- Portfolio cash and holdings are tracked through the simulation.
- Share quantities are maintained using integer representations.

These constraints help ensure that simulated portfolio activity remains consistent with the configured execution rules.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application and quantitative logic |
| Polars | Columnar data processing |
| Pandas | Data manipulation and compatibility |
| NumPy | Numerical computation |
| PyArrow | Parquet data handling |
| Parquet | Persisted datasets |
| yfinance | Market data retrieval |
| Streamlit | Research application interface |
| Plotly | Interactive visualizations |
| Pytest | Automated testing |

---

## Installation and Setup

### Prerequisites

- Python 3.11 or later
- Git
- pip

### 1. Clone the repository

```bash
git clone https://github.com/ruturajlaad/QuantEngineV1.git
cd QuantEngineV1
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the research application

```bash
streamlit run research/app.py
```

The application will be available at:

```text
http://localhost:8501
```

---

## Running Tests

Run the complete test suite:

```bash
pytest -q
```

Run specific test modules:

```bash
pytest tests/test_backtest_engine.py -v
pytest tests/test_execution.py -v
pytest tests/test_analytics.py -v
pytest tests/test_benchmark.py -v
pytest tests/test_research_comparison.py -v
pytest tests/test_research_session.py -v
```

The test suite covers backtesting, execution, portfolio state, analytics, benchmarks, factor calculations, data pipelines and research session functionality.

---

## Current Limitations

- Historical market data availability depends on the external data provider.
- Benchmark comparisons depend on available historical data and overlapping trading dates.
- Fundamental data ingestion is not yet production-ready.
- Research sessions are not backed by persistent user accounts.
- Automated scheduled dataset updates are not yet part of the deployed V1 workflow.
- Backtest results are simulations and do not guarantee future investment performance.

---

## Roadmap

### Completed in V1

- Modular quantitative research architecture
- Market data ingestion and persistence
- Momentum and risk factor infrastructure
- Historical backtesting engine
- Portfolio execution and cash management
- Benchmark integration
- Comparative performance and risk analytics
- Multi-strategy research interface
- Automated regression testing

### Future Development

- Fundamental data ingestion
- Expanded factor library
- Magic Formula and composite factor strategies
- Improved portfolio construction
- Transaction cost modelling enhancements
- Automated market data updates
- Persistent research sessions
- Paper trading infrastructure
- Expanded research reporting

---

## Disclaimer

Quant Engine V1 is a quantitative research and educational tool.

Backtest results are based on historical data and simulated execution assumptions. They do not represent actual investment returns or guarantee future performance.

The application is not investment advice. Users should independently evaluate data quality, methodology, execution assumptions and investment risks before making financial decisions.

---

**Quant Engine V1**
Built for systematic research, portfolio analysis and quantitative experimentation.
