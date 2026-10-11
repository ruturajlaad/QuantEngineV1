import argparse
from datetime import timedelta

import polars as pl

from config.settings import (
    COMPANIES_FILE,
    DEFAULT_PRICE_START_DATE,
    PRICES_FILE,
)
from providers.yahoo import YahooProvider
from utils.logger import get_logger


logger = get_logger(__name__)

provider = YahooProvider()

FULL_LOAD_START_DATE = DEFAULT_PRICE_START_DATE


def extract() -> pl.DataFrame:
    logger.info(f"Reading companies from {COMPANIES_FILE}")
    return pl.read_parquet(COMPANIES_FILE)


def _get_start_date() -> str:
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


def _download_all_prices(
    companies: pl.DataFrame,
    start_date: str,
    end_date: str | None = None,
) -> pl.DataFrame:

    all_prices = []

    failed_symbols = []
    empty_symbols = []

    total = companies.height

    logger.info(
        f"Downloading prices for {total} companies"
    )

    for idx, company in enumerate(
        companies.iter_rows(named=True),
        start=1,
    ):

        symbol = company["yahoo_symbol"]

        logger.info(
            f"[{idx}/{total}] {symbol}"
        )

        try:
            df = provider.download_price_history(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
            )

            if df.is_empty():
                empty_symbols.append(symbol)

                logger.warning(
                    f"{symbol}: empty dataframe returned"
                )

                continue

            all_prices.append(df)

        except Exception as e:
            failed_symbols.append(symbol)

            logger.exception(
                f"{symbol} failed: {e}"
            )

    logger.info(
        f"Download completed: "
        f"{len(all_prices)} successful, "
        f"{len(failed_symbols)} failed, "
        f"{len(empty_symbols)} empty"
    )

    if failed_symbols:
        logger.error(
            "Failed symbols:"
        )

        for symbol in failed_symbols:
            logger.error(
                f"  - {symbol}"
            )

    if empty_symbols:
        logger.error(
            "Empty symbols:"
        )

        for symbol in empty_symbols:
            logger.error(
                f"  - {symbol}"
            )

    if failed_symbols or empty_symbols:

        failure_count = (
            len(failed_symbols)
            + len(empty_symbols)
        )

        raise RuntimeError(
            f"Price download incomplete: "
            f"{failure_count} of {total} companies "
            f"did not return data."
        )

    if not all_prices:
        raise RuntimeError(
            "No price data downloaded."
        )

    logger.info(
        "Concatenating downloaded data"
    )

    return pl.concat(all_prices)


def transform(
    companies: pl.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pl.DataFrame:

    if start_date is None:
        start_date = _get_start_date()

    logger.info(
        f"Price download range: "
        f"{start_date} -> "
        f"{end_date or 'today'}"
    )

    return _download_all_prices(
        companies=companies,
        start_date=start_date,
        end_date=end_date,
    )


def validate(df: pl.DataFrame):

    if df.is_empty():
        raise ValueError(
            "Downloaded price dataframe is empty."
        )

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

    missing = (
        set(required_columns)
        - set(df.columns)
    )

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    if df.select(
        pl.col("date")
        .is_null()
        .any()
    ).item():
        raise ValueError(
            "Null dates found."
        )

    if df.select(
        pl.col("ticker")
        .is_null()
        .any()
    ).item():
        raise ValueError(
            "Null tickers found."
        )

    invalid_prices = df.filter(
        (pl.col("open") <= 0)
        | (pl.col("high") <= 0)
        | (pl.col("low") <= 0)
        | (pl.col("close") <= 0)
        | (pl.col("adj_close") <= 0)
    )

    if not invalid_prices.is_empty():
        raise ValueError(
            "Invalid price values found."
        )

    invalid_volume = df.filter(
        pl.col("volume") < 0
    )

    if not invalid_volume.is_empty():
        raise ValueError(
            "Invalid volume values found."
        )

    logger.info(
        "Validation successful."
    )


def _prepare_for_storage(
    df: pl.DataFrame,
) -> pl.DataFrame:

    logger.info(
        "Removing duplicate date/ticker rows"
    )

    df = df.unique(
        subset=[
            "ticker",
            "date",
        ],
        keep="last",
    )

    logger.info(
        "Sorting dataset"
    )

    return df.sort(
        by=[
            "ticker",
            "date",
        ]
    )


def load(
    new_prices: pl.DataFrame,
):

    if new_prices.is_empty():
        raise ValueError(
            "No new prices to save."
        )

    if PRICES_FILE.exists():

        logger.info(
            "Appending to existing dataset"
        )

        old_prices = pl.read_parquet(
            PRICES_FILE
        )

        df = pl.concat(
            [
                old_prices,
                new_prices,
            ]
        )

    else:

        logger.info(
            "Creating new prices dataset"
        )

        df = new_prices

    df = _prepare_for_storage(df)

    PRICES_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.write_parquet(
        PRICES_FILE
    )

    logger.info(
        f"Saved {df.height:,} rows "
        f"to {PRICES_FILE}"
    )


def parse_args():

    parser = argparse.ArgumentParser(
        description="Fetch historical price data."
    )

    parser.add_argument(
        "--start-date",
        type=str,
        default=None,
        help=(
            "Override automatic start date. "
            "Example: 2026-09-07"
        ),
    )

    parser.add_argument(
        "--end-date",
        type=str,
        default=None,
        help=(
            "Optional end date. "
            "Yahoo Finance end date is exclusive."
        ),
    )

    return parser.parse_args()


def main():

    args = parse_args()

    logger.info("=" * 60)
    logger.info(
        "Starting Price Pipeline"
    )
    logger.info("=" * 60)

    companies = extract()

    prices = transform(
        companies=companies,
        start_date=args.start_date,
        end_date=args.end_date,
    )

    validate(prices)

    load(prices)

    logger.info("=" * 60)
    logger.info(
        "Price Pipeline Completed Successfully"
    )
    logger.info("=" * 60)


if __name__ == "__main__":
    main()