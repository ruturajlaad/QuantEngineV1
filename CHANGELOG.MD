# Changelog

All notable changes to this project will be documented in this file.

---

## v0.4.0 - Momentum Factor

### Added

- Momentum factor calculation pipeline
- 1-month price return
- 3-month price return
- 6-month price return
- 9-month price return
- 12-month price return
- 12-1 momentum signal
- Persistent momentum factor dataset
- Factor data directory under `data/processed/factors/`
- `MOMENTUM_FILE` configuration in `config/settings.py`
- Momentum calculation validation against raw adjusted closing prices

### Improved

- Factor architecture introduced under `factors/`
- Factor outputs are persisted as Parquet datasets
- Momentum pipeline validates saved data after writing
- Latest momentum ranking excludes stocks with insufficient historical data
- Development workflow now uses a Python virtual environment
- Python modules/tests are executed using the `python -m` approach

### Validation

- Momentum calculation manually verified using ATHERENERG
- Manual 12-1 momentum calculation matched the factor engine exactly
- Difference between manual and engine calculation: `0.0`
- Momentum dataset validated across 500 stocks
- Momentum dataset successfully written and reloaded from Parquet

---
## v0.6.0 - Risk Factors

### Added

- Risk factor calculation pipeline
- Daily return calculation
- 252-day annualized volatility
- 252-day rolling maximum drawdown
- Risk factor persistence to Parquet
- Risk factor pipeline validation
- Manual mathematical validation for volatility and drawdown
- Separate validation for highest/lowest volatility stocks
- Separate validation for worst maximum drawdown stocks

### Improved

- Optimized rolling maximum drawdown calculation using NumPy vectorization
- Reduced risk calculation runtime from approximately 83 seconds to approximately 3–4 seconds for 711K+ rows
- Converted unavailable rolling-window values from `NaN` to proper null values
- Added numerical protection ensuring drawdown cannot become positive because of floating-point precision
## v0.3.0 - Price Pipeline

### Added

- Historical price ingestion pipeline
- Incremental loading support
- Automatic append to existing datasets
- Dataset deduplication
- Automatic sorting before storage
- Validation for downloaded price data
- Progress logging during downloads

### Improved

- Production-style ETL architecture
- Separation of Provider and Pipeline responsibilities

---

## v0.2.0 - Universe Pipeline

### Added

- Universe ingestion pipeline
- NIFTY 500 CSV processing
- Company metadata generation
- Yahoo symbol generation
- Validation framework
- `companies.parquet` dataset

---

## v0.1.0 - Project Foundation

### Added

- Project structure
- Configuration module
- Shared logger
- Yahoo Finance provider
- Standardized market data schema
- Initial testing framework


## v0.7.0 - Trend Factor

### Added

- Trend factor calculation pipeline
- 50-day simple moving average
- 200-day simple moving average
- Price-to-SMA50 measurement
- Price-to-SMA200 measurement
- Bullish, neutral and bearish trend signals
- Trend factor persistence to Parquet
- Manual mathematical validation for trend calculations
- Trend pipeline persistence validation

### Improved

- Factor engine now contains Momentum, Risk and Trend factors
- Trend reporting separates bullish and bearish stocks using validated trend signals