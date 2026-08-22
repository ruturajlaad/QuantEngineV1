import polars as pl

from factors.trend import TrendFactor
from config.settings import PRICES_FILE


def main():

    print("\n===== TREND FACTOR TEST =====\n")

    print("Loading price data...")

    prices = pl.read_parquet(PRICES_FILE)

    print(f"Price rows: {len(prices):,}")
    print(
        f"Stocks: {prices['ticker'].n_unique()}"
    )

    # --------------------------------------------------
    # Calculate factor
    # --------------------------------------------------

    trend_factor = TrendFactor()

    trend = trend_factor.calculate(prices)

    print("\n===== TREND RESULT =====")

    print(f"Shape: {trend.shape}")

    print("\n===== SCHEMA =====")

    print(trend.schema)

    # --------------------------------------------------
    # Latest date
    # --------------------------------------------------

    latest_date = trend["date"].max()

    print("\n===== LATEST DATE =====")

    print(latest_date)

    latest = (
        trend
        .filter(pl.col("date") == latest_date)
    )

    # --------------------------------------------------
    # Strongest bullish trends
    # --------------------------------------------------

    print("\n===== TOP 20 BULLISH TREND =====")

    print(
        latest
        .filter(pl.col("trend_signal") == 1)
        .sort(
            "price_to_sma_200",
            descending=True,
        )
        .head(20)
    )

    # --------------------------------------------------
    # Strongest bearish trends
    # --------------------------------------------------

    print("\n===== TOP 20 BEARISH TREND =====")

    print(
        latest
        .filter(pl.col("trend_signal") == -1)
        .sort(
            "price_to_sma_200"
        )
        .head(20)
    )

    # --------------------------------------------------
    # Validation
    # --------------------------------------------------

    print("\n===== VALIDATION =====")

    expected_columns = {
        "date",
        "ticker",
        "adj_close",
        "sma_50",
        "sma_200",
        "price_to_sma_50",
        "price_to_sma_200",
        "trend_signal",
    }

    assert set(trend.columns) == expected_columns

    assert (
        trend["ticker"].n_unique()
        == prices["ticker"].n_unique()
    )

    valid_signals = {-1, 0, 1}

    actual_signals = set(
        trend
        .filter(
            pl.col("trend_signal").is_not_null()
        )["trend_signal"]
        .unique()
        .to_list()
    )

    assert actual_signals.issubset(
        valid_signals
    )

    print("PASS: Trend factor structure validated.")
    print("PASS: Stock count preserved.")
    print("PASS: Trend signals are valid.")

    print("\n===== TREND TEST SUCCESS =====")


if __name__ == "__main__":
    main()