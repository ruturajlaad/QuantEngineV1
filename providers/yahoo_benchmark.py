from datetime import datetime

import pandas as pd
import polars as pl
import yfinance as yf

from utils.logger import get_logger


logger = get_logger(__name__)


class YahooBenchmarkProvider:
    """
    Yahoo Finance provider for benchmark index data.

    Downloads historical index levels and converts them into
    the Quant Engine benchmark schema.
    """

    SOURCE = "yahoo"

    def _download_raw(
        self,
        symbol: str,
        start_date: str,
        end_date: str | None = None,
    ) -> pd.DataFrame:

        if end_date is None:
            end_date = datetime.today().strftime("%Y-%m-%d")

        logger.info(f"Downloading benchmark {symbol}")

        df = yf.download(
            tickers=symbol,
            start=start_date,
            end=end_date,
            progress=False,
            auto_adjust=False,
        )

        if df.empty:
            raise ValueError(
                f"No data returned for benchmark {symbol}"
            )

        logger.info(
            f"{symbol}: {len(df)} benchmark rows downloaded"
        )

        return df

    def _standardize(
        self,
        df: pd.DataFrame,
        symbol: str,
    ) -> pl.DataFrame:

        # ---------------------------------------
        # Reset index
        # ---------------------------------------

        df = df.reset_index()

        # ---------------------------------------
        # Flatten Yahoo MultiIndex
        # ---------------------------------------

        new_columns = []

        for col in df.columns:

            if isinstance(col, tuple):
                new_columns.append(
                    str(col[0]).lower()
                )

            else:
                new_columns.append(
                    str(col).lower()
                )

        df.columns = new_columns

        logger.info(
            f"Flattened benchmark columns: "
            f"{df.columns.tolist()}"
        )

        # ---------------------------------------
        # Validate required Yahoo column
        # ---------------------------------------

        if "close" not in df.columns:
            raise ValueError(
                "Yahoo benchmark data is missing Close"
            )

        # ---------------------------------------
        # Convert to Polars
        # ---------------------------------------

        df = pl.from_pandas(df)

        # ---------------------------------------
        # Create benchmark schema
        # ---------------------------------------

        df = df.with_columns(
            [
                pl.col("date").cast(pl.Date),
                pl.col("close").cast(pl.Float64).alias("value"),
            ]
        )

        df = df.select(
            [
                "date",
                "value",
            ]
        )

        logger.info(
            f"{symbol}: benchmark schema standardized"
        )

        return df

    def _validate(
        self,
        df: pl.DataFrame,
    ) -> None:

        required_columns = {
            "date",
            "value",
        }

        missing = required_columns - set(
            df.columns
        )

        if missing:
            raise ValueError(
                f"Missing benchmark columns: {missing}"
            )

        if df.is_empty():
            raise ValueError(
                "Benchmark dataframe is empty"
            )

        if df["date"].null_count() > 0:
            raise ValueError(
                "Benchmark dates cannot contain null values"
            )

        if df["value"].null_count() > 0:
            raise ValueError(
                "Benchmark values cannot contain null values"
            )

        if df.filter(
            pl.col("value") <= 0
        ).height > 0:
            raise ValueError(
                "Benchmark values must be positive"
            )

        duplicate_dates = (
            df.group_by("date")
            .len()
            .filter(pl.col("len") > 1)
        )

        if not duplicate_dates.is_empty():
            raise ValueError(
                "Benchmark data contains duplicate dates"
            )

        logger.info(
            "Benchmark validation successful"
        )

    def download(
        self,
        symbol: str,
        start_date: str,
        end_date: str | None = None,
    ) -> pl.DataFrame:

        raw_df = self._download_raw(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
        )

        df = self._standardize(
            raw_df,
            symbol=symbol,
        )

        self._validate(df)

        logger.info(
            f"{symbol}: benchmark download completed"
        )

        return df