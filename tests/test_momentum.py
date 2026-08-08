import polars as pl

from config.settings import PRICES_FILE, MOMENTUM_FILE
from factors.momentum import MomentumFactor


def main():

    print("\n===== MOMENTUM PIPELINE =====")

    # --------------------------------------------------
    # 1. Load price data
    # --------------------------------------------------

    print("\nLoading price data...")

    prices = pl.read_parquet(PRICES_FILE)

    print(f"Price rows: {prices.height:,}")
    print(f"Stocks: {prices['ticker'].n_unique()}")

    # --------------------------------------------------
    # 2. Calculate momentum
    # --------------------------------------------------

    momentum_factor = MomentumFactor()

    result = momentum_factor.calculate(prices)

    print("\nMomentum calculation completed.")

    # --------------------------------------------------
    # 3. Create output directory
    # --------------------------------------------------

    MOMENTUM_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------
    # 4. Save factor data
    # --------------------------------------------------

    result.write_parquet(MOMENTUM_FILE)

    print(
        f"\nSaved momentum data to:\n"
        f"{MOMENTUM_FILE}"
    )

    # --------------------------------------------------
    # 5. Read it back
    # --------------------------------------------------

    saved = pl.read_parquet(MOMENTUM_FILE)

    print("\n===== SAVED DATA VALIDATION =====")

    print(f"Rows: {saved.height:,}")
    print(f"Columns: {saved.width}")

    print("\nSchema:")
    print(saved.schema)

    # --------------------------------------------------
    # 6. Validate row count
    # --------------------------------------------------

    if saved.height != result.height:
        raise ValueError(
            "Saved momentum row count does not "
            "match calculated result."
        )

    # --------------------------------------------------
    # 7. Validate tickers
    # --------------------------------------------------

    input_tickers = prices["ticker"].n_unique()
    output_tickers = saved["ticker"].n_unique()

    print(f"\nInput stocks:  {input_tickers}")
    print(f"Output stocks: {output_tickers}")

    if input_tickers != output_tickers:
        raise ValueError(
            "Ticker count changed during "
            "momentum calculation."
        )

    # --------------------------------------------------
    # 8. Latest available date
    # --------------------------------------------------

    latest_date = saved["date"].max()

    print(
        f"\nLatest factor date: {latest_date}"
    )

    # --------------------------------------------------
    # 9. Latest momentum ranking
    # --------------------------------------------------

    latest = (
        saved
        .filter(
            (pl.col("date") == latest_date)
            & pl.col("momentum_12_1").is_not_null()
        )
        .sort(
            "momentum_12_1",
            descending=True
        )
    )

    print(
        "\n===== TOP 20 MOMENTUM STOCKS ====="
    )

    print(latest.head(20))

    # --------------------------------------------------
    # 10. Final success message
    # --------------------------------------------------

    print(
        "\n===== PIPELINE SUCCESS ====="
    )

    print(
        "Momentum factor calculated, "
        "saved and successfully reloaded."
    )


if __name__ == "__main__":
    main()