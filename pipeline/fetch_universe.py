from datetime import datetime

import polars as pl

from config.settings import RAW_UNIVERSE_FILE, COMPANIES_FILE
from utils.logger import get_logger

logger = get_logger(__name__)


def extract() -> pl.DataFrame:
    """
    Extract the raw NSE universe CSV.
    """

    logger.info(f"Reading universe from {RAW_UNIVERSE_FILE}")

    return pl.read_csv(RAW_UNIVERSE_FILE)


def transform(df: pl.DataFrame) -> pl.DataFrame:
    """
    Transform the raw NSE schema into the Quant Engine schema.
    """

    df = df.rename(
        {
            "Company Name": "company_name",
            "Industry": "industry",
            "Symbol": "ticker",
            "Series": "series",
            "ISIN Code": "isin",
        }
    )

    df = df.with_columns(
        [
            (pl.col("ticker") + ".NS").alias("yahoo_symbol"),
            pl.lit("NIFTY500").alias("index"),
            pl.lit(True).alias("active"),
            pl.lit(datetime.utcnow()).alias("created_at"),
            pl.lit(datetime.utcnow()).alias("updated_at"),
        ]
    )

    logger.info("Universe transformed successfully")

    return df


def validate(df: pl.DataFrame) -> None:
    """
    Validate the transformed universe.
    """

    if df.is_empty():
        raise ValueError("Universe is empty")

    required_columns = [
        "ticker",
        "yahoo_symbol",
        "company_name",
        "industry",
        "series",
        "isin",
        "index",
        "active",
        "created_at",
        "updated_at",
    ]

    missing = set(required_columns) - set(df.columns)

    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if df["ticker"].null_count() > 0:
        raise ValueError("Null values found in ticker column")

    if df["ticker"].n_unique() != df.height:
        raise ValueError("Duplicate tickers found")

    if df["yahoo_symbol"].null_count() > 0:
        raise ValueError("Null values found in yahoo_symbol column")

    if df["isin"].null_count() > 0:
        raise ValueError("Null values found in ISIN column")

    logger.info("Universe validation successful")


def load(df: pl.DataFrame) -> None:
    """
    Save the processed universe.
    """

    COMPANIES_FILE.parent.mkdir(parents=True, exist_ok=True)

    df.write_parquet(COMPANIES_FILE)

    logger.info(f"Saved {df.height} companies to {COMPANIES_FILE}")


def main():

    logger.info("Starting Universe Pipeline")

    df = extract()

    df = transform(df)

    validate(df)

    load(df)

    logger.info("Universe Pipeline completed successfully")


if __name__ == "__main__":
    main()