import polars as pl
from factors.base import BaseFactor
from utils.logger import get_logger


logger = get_logger(__name__)


class TrendFactor(BaseFactor):
    """
    Trend factor calculations.

    V1:
    - 50-day simple moving average
    - 200-day simple moving average
    - Price distance from 50-day SMA
    - Price distance from 200-day SMA
    - Trend regime signal

    Input:
        date
        ticker
        adj_close

    Output:
        date
        ticker
        adj_close
        sma_50
        sma_200
        price_to_sma_50
        price_to_sma_200
        trend_signal
    """

    name = "trend"
    family = "trend"
    supported_asset_classes = {"equity", "etf", "crypto"}
    direction = "higher"

    SHORT_WINDOW = 50
    LONG_WINDOW = 200

    def calculate(self, prices: pl.DataFrame) -> pl.DataFrame:

        logger.info("Starting trend calculation")

        # --------------------------------------------------
        # Validate input
        # --------------------------------------------------

        required_columns = {
            "date",
            "ticker",
            "adj_close",
        }

        missing = required_columns - set(prices.columns)

        if missing:
            raise ValueError(
                f"Missing required price columns: {missing}"
            )

        if prices.is_empty():
            raise ValueError("Price dataframe is empty")

        # --------------------------------------------------
        # Prepare price data
        # --------------------------------------------------

        df = (
            prices
            .select(
                [
                    "date",
                    "ticker",
                    "adj_close",
                ]
            )
            .sort(["ticker", "date"])
        )

        # --------------------------------------------------
        # Moving averages
        # --------------------------------------------------

        df = df.with_columns(
            [
                pl.col("adj_close")
                .rolling_mean(
                    window_size=self.SHORT_WINDOW
                )
                .over("ticker")
                .alias("sma_50"),

                pl.col("adj_close")
                .rolling_mean(
                    window_size=self.LONG_WINDOW
                )
                .over("ticker")
                .alias("sma_200"),
            ]
        )

        # --------------------------------------------------
        # Price relative to moving averages
        # --------------------------------------------------

        df = df.with_columns(
            [
                (
                    pl.col("adj_close")
                    / pl.col("sma_50")
                    - 1.0
                ).alias("price_to_sma_50"),

                (
                    pl.col("adj_close")
                    / pl.col("sma_200")
                    - 1.0
                ).alias("price_to_sma_200"),
            ]
        )

        # --------------------------------------------------
        # Trend regime
        #
        # +1 = strong bullish trend
        #      price > SMA50 > SMA200
        #
        # -1 = strong bearish trend
        #      price < SMA50 < SMA200
        #
        #  0 = transitional / mixed regime
        # --------------------------------------------------

        df = df.with_columns(
            pl.when(
                (pl.col("adj_close") > pl.col("sma_50"))
                & (pl.col("sma_50") > pl.col("sma_200"))
            )
            .then(1)
            .when(
                (pl.col("adj_close") < pl.col("sma_50"))
                & (pl.col("sma_50") < pl.col("sma_200"))
            )
            .then(-1)
            .otherwise(0)
            .alias("trend_signal")
        )

        # --------------------------------------------------
        # Final schema
        # --------------------------------------------------

        df = df.select(
            [
                "date",
                "ticker",
                "adj_close",
                "sma_50",
                "sma_200",
                "price_to_sma_50",
                "price_to_sma_200",
                "trend_signal",
            ]
        )

        logger.info(
            f"Trend calculation completed: {len(df):,} rows"
        )

        return df