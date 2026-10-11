from pathlib import Path

# Root directory of the project
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Data folders
DATA_DIR = PROJECT_ROOT / "data"

RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
REPORTS_DIR = DATA_DIR / "reports"

# Raw files
RAW_UNIVERSE_FILE = RAW_DATA_DIR / "universe" / "ind_nifty500list.csv"

# Processed files
COMPANIES_FILE = PROCESSED_DATA_DIR / "companies.parquet"
PRICES_FILE = PROCESSED_DATA_DIR / "prices.parquet"
INCOME_STATEMENT_FILE = PROCESSED_DATA_DIR / "income_statement.parquet"
BALANCE_SHEET_FILE = PROCESSED_DATA_DIR / "balance_sheet.parquet"
CASHFLOW_FILE = PROCESSED_DATA_DIR / "cashflow.parquet"
DEFAULT_PRICE_START_DATE = "2020-01-01"

FACTORS_DIR = PROCESSED_DATA_DIR / "factors"

MOMENTUM_FILE = FACTORS_DIR / "momentum.parquet"
RISK_FILE = FACTORS_DIR / "risk.parquet"
TREND_FILE = FACTORS_DIR / "trend.parquet"

SCORES_FILE = PROCESSED_DATA_DIR / "scores.parquet"



BENCHMARKS_DIR = RAW_DATA_DIR / "benchmarks"

NIFTY50_FILE = PROCESSED_DATA_DIR / "benchmarks" / "nifty50.parquet"

NIFTY50_SYMBOL = "^NSEI"