from datetime import datetime, timedelta
from pathlib import Path

import polars as pl

from config.settings import COMPANIES_FILE, PRICES_FILE
from providers.yahoo import YahooProvider
from utils.logger import get_logger
from config.settings import DEFAULT_PRICE_START_DATE

logger = get_logger(__name__)

provider = YahooProvider()

FULL_LOAD_START_DATE = DEFAULT_PRICE_START_DATE 


# ==========================================================
# Extract
# ==========================================================

def extract() -> pl.DataFrame:
    """
    Read companies universe.
    """

    logger.info(f"Reading companies from {COMPANIES_FILE}")

    return pl.read_parquet(COMPANIES_FILE)


# ==========================================================
# Incremental Planning
# ==========================================================

def _get_start_date() -> str:
    """
    Determine where the download should start.

    First Run:
        2020-01-01

    Incremental:
        latest_date + 1 day
    """

    if not PRICES_FILE.exists():

        logger.info("prices.parquet not found.")
        logger.info("Running FULL historical download.")

        return FULL_LOAD_START_DATE

    logger.info("Existing prices.parquet found.")
    logger.info("Checking latest available date.")

    prices = pl.read_parquet(
        PRICES_FILE,
        columns=["date"],
    )

    latest_date = prices["date"].max()

    next_day = latest_date + timedelta(days=1)

    logger.info(
        f"Latest date = {latest_date}. "
        f"Downloading from {next_day}"
    )

    return next_day.strftime("%Y-%m-%d")


# ==========================================================
# Download
# ==========================================================

def _download_all_prices(
    companies: pl.DataFrame,
    start_date: str,
    end_date: str | None = None,
) -> pl.DataFrame:
    """
    Download prices for every company.
    """

    all_prices = []

    total = companies.height

    logger.info(f"Downloading prices for {total} companies")

    for idx, company in enumerate(
        companies.iter_rows(named=True),
        start=1,
    ):

        symbol = company["yahoo_symbol"]

        logger.info(f"[{idx}/{total}] {symbol}")

        try:

            df = provider.download_price_history(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
            )

            if not df.is_empty():
                all_prices.append(df)

        except Exception as e:

            logger.exception(f"{symbol} failed : {e}")

    if not all_prices:

        logger.warning("No new price data downloaded.")

        return pl.DataFrame()

    logger.info("Concatenating downloaded data")

    return pl.concat(all_prices)


# ==========================================================
# Transform
# ==========================================================

def transform(companies: pl.DataFrame) -> pl.DataFrame:

    start_date = _get_start_date()

    return _download_all_prices(
        companies,
        start_date=start_date,
    )


# ==========================================================
# Validation
# ==========================================================

def validate(df: pl.DataFrame):

    if df.is_empty():

        logger.info("Nothing new to validate.")

        return

    required_columns = [
        "date",
        "ticker",
        "open",
        "high",
        "low",
        "close",
        "adj_close",
        "volume",
        "source",
        "updated_at",
    ]

    missing = set(required_columns) - set(df.columns)

    if missing:

        raise ValueError(
            f"Missing required columns : {missing}"
        )

    if df.select(pl.col("date").is_null().any()).item():
        raise ValueError("Null dates found.")

    if df.select(pl.col("ticker").is_null().any()).item():
        raise ValueError("Null tickers found.")

    logger.info("Validation successful.")


# ==========================================================
# Storage Helpers
# ==========================================================

def _prepare_for_storage(df: pl.DataFrame) -> pl.DataFrame:
    """
    Clean dataset before writing.
    """

    logger.info("Removing duplicates")

    df = df.unique(
        subset=["ticker", "date"],
        keep="last",
    )

    logger.info("Sorting dataset")

    df = df.sort(
        by=["ticker", "date"]
    )

    return df


# ==========================================================
# Load
# ==========================================================

def load(new_prices: pl.DataFrame):

    if new_prices.is_empty():

        logger.info("No new prices.")
        logger.info("Skipping save.")

        return

    if PRICES_FILE.exists():

        logger.info("Appending to existing dataset")

        old_prices = pl.read_parquet(PRICES_FILE)

        df = pl.concat(
            [
                old_prices,
                new_prices,
            ]
        )

    else:

        logger.info("Creating new prices dataset")

        df = new_prices

    df = _prepare_for_storage(df)

    PRICES_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.write_parquet(PRICES_FILE)

    logger.info(
        f"Saved {df.height:,} rows "
        f"to {PRICES_FILE}"
    )


# ==========================================================
# Main
# ==========================================================

def main():

    logger.info("=" * 60)
    logger.info("Starting Price Pipeline")
    logger.info("=" * 60)

    companies = extract()

    prices = transform(companies)

    validate(prices)

    load(prices)

    logger.info("=" * 60)
    logger.info("Price Pipeline Completed Successfully")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()