from datetime import datetime

import pandas as pd
import polars as pl
import yfinance as yf

from utils.logger import get_logger

logger = get_logger(__name__)


class YahooProvider:
    """
    Yahoo Finance data provider.

    Downloads historical prices from Yahoo Finance and converts
    them into the Quant Engine standard schema.
    """

    SOURCE = "yahoo"

    def _download_raw_price_history(
        self,
        symbol: str,
        start_date: str,
        end_date: str | None = None,
    ) -> pd.DataFrame:

        if end_date is None:
            end_date = datetime.today().strftime("%Y-%m-%d")

        logger.info(f"Downloading {symbol}")

        df = yf.download(
            tickers=symbol,
            start=start_date,
            end=end_date,
            progress=False,
            auto_adjust=False,
        )

        if df.empty:
            raise ValueError(f"No data returned for {symbol}")

        logger.info(f"{symbol}: {len(df)} rows downloaded")

        # ---------------------------------------
        # Flatten Yahoo MultiIndex BEFORE Polars
        # ---------------------------------------

        df = df.reset_index()

        new_columns = []

        for col in df.columns:

            if isinstance(col, tuple):
                new_columns.append(col[0].lower())

            else:
                new_columns.append(str(col).lower())

        df.columns = new_columns

        logger.info(f"Flattened columns: {df.columns.tolist()}")

        return df

    def _standardize_price_schema(
        self,
        df: pd.DataFrame,
        symbol: str,
    ) -> pl.DataFrame:

        # ---------------------------------------
        # Rename columns
        # ---------------------------------------

        if "adj close" in df.columns:
            df = df.rename(
                columns={
                    "adj close": "adj_close",
                }
            )
        else:
            # Some Yahoo versions don't return Adj Close
            df["adj_close"] = df["close"]

        # ---------------------------------------
        # Convert to Polars
        # ---------------------------------------

        df = pl.from_pandas(df)

        ticker = symbol.replace(".NS", "")

        df = df.with_columns(
            [
                pl.col("date").cast(pl.Date),

                pl.col("open").cast(pl.Float64),
                pl.col("high").cast(pl.Float64),
                pl.col("low").cast(pl.Float64),
                pl.col("close").cast(pl.Float64),
                pl.col("adj_close").cast(pl.Float64),
                pl.col("volume").cast(pl.Int64),

                pl.lit(ticker).alias("ticker"),
                pl.lit(self.SOURCE).alias("source"),
                pl.lit(datetime.utcnow()).alias("updated_at"),
            ]
        )

        df = df.select(
            [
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
        )

        logger.info(f"{symbol}: schema standardized")

        return df

    def _validate(self, df: pl.DataFrame) -> None:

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
            raise ValueError(f"Missing columns: {missing}")

        if df.is_empty():
            raise ValueError("Returned dataframe is empty")

        if df.select(pl.col("date").is_null().any()).item():
            raise ValueError("Null dates found")

        if df.select(pl.col("ticker").is_null().any()).item():
            raise ValueError("Null ticker found")

        logger.info("Validation successful")

    def download_price_history(
        self,
        symbol: str,
        start_date: str,
        end_date: str | None = None,
    ) -> pl.DataFrame:

        raw_df = self._download_raw_price_history(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
        )

        df = self._standardize_price_schema(
            raw_df,
            symbol,
        )

        self._validate(df)

        logger.info(f"{symbol}: completed successfully")

        return df