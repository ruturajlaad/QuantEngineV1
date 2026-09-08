import math

import numpy as np
import polars as pl
from factors.base import BaseFactor
from utils.logger import get_logger


logger = get_logger(__name__)


class RiskFactor(BaseFactor):
    """
    Risk factor calculations.

    V1:
    - Daily returns
    - 252-day annualized volatility
    - 252-day rolling maximum drawdown

    Input:
        date
        ticker
        adj_close

    Output:
        date
        ticker
        daily_return
        volatility_252
        max_drawdown_252
    """
    name = "risk"
    family = "risk"
    supported_asset_classes = {"equity", "etf", "crypto"}
    direction = "mixed"
    

    TRADING_DAYS = 252

    @staticmethod
    def _calculate_rolling_max_drawdown(
        prices: np.ndarray,
        window: int,
    ) -> np.ndarray:
        """
        Calculate strict rolling maximum drawdown.

        For every trailing window:

            1. Calculate the running peak.
            2. Calculate drawdown from each running peak.
            3. Take the worst drawdown.

        The calculation is performed independently for each
        stock's complete price history.
        """

        n = len(prices)

        result = np.full(n, np.nan, dtype=np.float64)

        if n < window:
            return result

        # Create overlapping trailing windows.
        #
        # Shape:
        #     number_of_windows x window
        #
        windows = np.lib.stride_tricks.sliding_window_view(
            prices,
            window_shape=window,
        )

        # Running maximum inside every individual window.
        running_peaks = np.maximum.accumulate(
            windows,
            axis=1,
        )

        # Drawdown from the running peak.
        drawdowns = (
            windows / running_peaks
        ) - 1.0

        # Numerical safety:
        # Drawdown can never be positive.
        drawdowns = np.minimum(drawdowns, 0.0)

        # Worst drawdown in each window.
        rolling_drawdown = np.min(
            drawdowns,
            axis=1,
        )

        result[window - 1:] = rolling_drawdown

        return result

    def calculate(self, prices: pl.DataFrame) -> pl.DataFrame:

        logger.info("Starting risk calculation")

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
        # Daily returns
        # --------------------------------------------------

        df = df.with_columns(
            (
                pl.col("adj_close")
                / pl.col("adj_close")
                .shift(1)
                .over("ticker")
                - 1
            ).alias("daily_return")
        )

        # --------------------------------------------------
        # 252-day annualized volatility
        # --------------------------------------------------

        df = df.with_columns(
            (
                pl.col("daily_return")
                .rolling_std(
                    window_size=self.TRADING_DAYS
                )
                .over("ticker")
                * math.sqrt(self.TRADING_DAYS)
            ).alias("volatility_252")
        )

        # --------------------------------------------------
        # Rolling maximum drawdown
        # --------------------------------------------------

        logger.info(
            "Calculating rolling maximum drawdown"
        )

        drawdown_frames = []

        for ticker_df in df.partition_by(
            "ticker",
            maintain_order=True,
        ):

            ticker = ticker_df["ticker"][0]

            prices_array = (
                ticker_df["adj_close"]
                .to_numpy()
            )

            drawdown_array = (
                self._calculate_rolling_max_drawdown(
                    prices_array,
                    self.TRADING_DAYS,
                )
            )

            drawdown_df = pl.DataFrame(
                {
                    "date": ticker_df["date"],
                    "ticker": ticker_df["ticker"],
                    "max_drawdown_252": drawdown_array,
                }
            )

            drawdown_frames.append(drawdown_df)

        drawdowns = pl.concat(drawdown_frames)

        # --------------------------------------------------
        # Join drawdown back to factor dataframe
        # --------------------------------------------------

        df = df.join(
            drawdowns,
            on=["date", "ticker"],
            how="left",
        )
        # Convert unavailable NumPy NaN values to proper nulls.
        df = df.with_columns(
            pl.col("max_drawdown_252").fill_nan(None)
        )

        # --------------------------------------------------
        # Final schema
        # --------------------------------------------------

        df = df.select(
            [
                "date",
                "ticker",
                "daily_return",
                "volatility_252",
                "max_drawdown_252",
            ]
        )

        logger.info(
            f"Risk calculation completed: {len(df):,} rows"
        )

        return df