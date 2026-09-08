import polars as pl
from factors.base import BaseFactor
from utils.logger import get_logger


logger = get_logger(__name__)


class MomentumFactor(BaseFactor):
    """
    Calculates price-based momentum factors.

    Input schema:
        date
        ticker
        adj_close

    Output:
        date
        ticker
        return_1m
        return_3m
        return_6m
        return_9m
        return_12m
        momentum_12_1
    """

    name = "momentum"
    family = "price"
    supported_asset_classes = {"equity", "etf", "crypto"}
    direction = "higher"
    
    # Approximate trading days
    DAYS_1M = 21
    DAYS_3M = 63
    DAYS_6M = 126
    DAYS_9M = 189
    DAYS_12M = 252

    REQUIRED_COLUMNS = {
        "date",
        "ticker",
        "adj_close",
    }

    def __init__(self):
        pass

    def _validate_input(self, df: pl.DataFrame) -> None:
        """Validate the input price dataframe."""

        missing = self.REQUIRED_COLUMNS - set(df.columns)

        if missing:
            raise ValueError(
                f"Momentum input missing columns: {missing}"
            )

        if df.is_empty():
            raise ValueError(
                "Momentum input dataframe is empty"
            )

        if df.select(
            pl.col("ticker").is_null().any()
        ).item():
            raise ValueError(
                "Null ticker values found"
            )

        if df.select(
            pl.col("date").is_null().any()
        ).item():
            raise ValueError(
                "Null date values found"
            )

        if df.select(
            pl.col("adj_close").is_null().any()
        ).item():
            raise ValueError(
                "Null adjusted prices found"
            )

    def calculate(self, prices: pl.DataFrame) -> pl.DataFrame:
        """
        Calculate momentum returns for every stock/date.

        Returns are calculated using adjusted close.

        1M  = 21 trading days
        3M  = 63 trading days
        6M  = 126 trading days
        9M  = 189 trading days
        12M = 252 trading days

        12-1 momentum:
            Price 21 trading days ago
            ------------------------- - 1
            Price 252 trading days ago
        """

        self._validate_input(prices)

        logger.info(
            "Starting momentum calculation"
        )

        # --------------------------------------------------
        # Sort price data
        # --------------------------------------------------

        df = prices.sort(
            ["ticker", "date"]
        )

        # --------------------------------------------------
        # Calculate historical returns
        # --------------------------------------------------

        df = df.with_columns(

            # 1 Month
            (
                pl.col("adj_close")
                / pl.col("adj_close")
                .shift(self.DAYS_1M)
                .over("ticker")
                - 1
            ).alias("return_1m"),

            # 3 Months
            (
                pl.col("adj_close")
                / pl.col("adj_close")
                .shift(self.DAYS_3M)
                .over("ticker")
                - 1
            ).alias("return_3m"),

            # 6 Months
            (
                pl.col("adj_close")
                / pl.col("adj_close")
                .shift(self.DAYS_6M)
                .over("ticker")
                - 1
            ).alias("return_6m"),

            # 9 Months
            (
                pl.col("adj_close")
                / pl.col("adj_close")
                .shift(self.DAYS_9M)
                .over("ticker")
                - 1
            ).alias("return_9m"),

            # 12 Months
            (
                pl.col("adj_close")
                / pl.col("adj_close")
                .shift(self.DAYS_12M)
                .over("ticker")
                - 1
            ).alias("return_12m"),

            # --------------------------------------------------
            # 12-1 Momentum
            #
            # Excludes the most recent 21 trading days.
            # --------------------------------------------------

            (
                pl.col("adj_close")
                .shift(self.DAYS_1M)
                .over("ticker")
                /
                pl.col("adj_close")
                .shift(self.DAYS_12M)
                .over("ticker")
                - 1
            ).alias("momentum_12_1"),
        )

        # --------------------------------------------------
        # Select final factor schema
        # --------------------------------------------------

        result = df.select(
            [
                "date",
                "ticker",
                "return_1m",
                "return_3m",
                "return_6m",
                "return_9m",
                "return_12m",
                "momentum_12_1",
            ]
        )

        logger.info(
            f"Momentum calculation completed: "
            f"{result.height:,} rows"
        )

        return result