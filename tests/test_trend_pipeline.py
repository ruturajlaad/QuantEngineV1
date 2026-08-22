import polars as pl

from config.settings import PRICES_FILE, TREND_FILE
from factors.trend import TrendFactor


def main():

    print("\n===== TREND PIPELINE =====\n")

    # --------------------------------------------------
    # Load prices
    # --------------------------------------------------

    print("Loading price data...")

    prices = pl.read_parquet(PRICES_FILE)

    print(f"Price rows: {len(prices):,}")
    print(f"Stocks: {prices['ticker'].n_unique()}")

    input_stocks = prices["ticker"].n_unique()

    # --------------------------------------------------
    # Calculate trend factors
    # --------------------------------------------------

    factor = TrendFactor()

    trend = factor.calculate(prices)

    print("\nTrend calculation completed.")

    # --------------------------------------------------
    # Save
    # --------------------------------------------------

    TREND_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    trend.write_parquet(TREND_FILE)

    print("\nSaved trend data to:")
    print(TREND_FILE)

    # --------------------------------------------------
    # Reload
    # --------------------------------------------------

    saved = pl.read_parquet(TREND_FILE)

    print("\n===== SAVED DATA VALIDATION =====")

    print(f"Rows: {len(saved):,}")
    print(f"Columns: {len(saved.columns)}")

    print("\nSchema:")
    print(saved.schema)

    output_stocks = saved["ticker"].n_unique()

    print(f"\nInput stocks:  {input_stocks}")
    print(f"Output stocks: {output_stocks}")

    print(
        f"\nLatest factor date: "
        f"{saved['date'].max()}"
    )

    # --------------------------------------------------
    # Structural validation
    # --------------------------------------------------

    assert len(saved) == len(prices)

    assert input_stocks == output_stocks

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

    assert set(saved.columns) == expected_columns

    # --------------------------------------------------
    # Signal validation
    # --------------------------------------------------

    invalid_signals = (
        saved
        .filter(
            ~pl.col("trend_signal").is_in(
                [-1, 0, 1]
            )
        )
        .height
    )

    assert invalid_signals == 0

    # --------------------------------------------------
    # SMA validation
    # --------------------------------------------------

    positive_sma = (
        saved
        .filter(
            (pl.col("sma_50").is_not_null())
            & (pl.col("sma_50") <= 0)
        )
        .height
    )

    assert positive_sma == 0

    positive_sma = (
        saved
        .filter(
            (pl.col("sma_200").is_not_null())
            & (pl.col("sma_200") <= 0)
        )
        .height
    )

    assert positive_sma == 0

    # --------------------------------------------------
    # Display latest trends
    # --------------------------------------------------

    latest_date = saved["date"].max()

    latest = saved.filter(
        pl.col("date") == latest_date
    )

    print("\n===== TOP 20 BULLISH TREND =====")

    print(
        latest
        .filter(
            pl.col("trend_signal") == 1
        )
        .sort(
            "price_to_sma_200",
            descending=True,
        )
        .head(20)
    )

    print("\n===== TOP 20 BEARISH TREND =====")

    print(
        latest
        .filter(
            pl.col("trend_signal") == -1
        )
        .sort(
            "price_to_sma_200",
        )
        .head(20)
    )


if __name__ == "__main__":
    main()