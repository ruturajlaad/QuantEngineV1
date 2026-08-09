import polars as pl

from config.settings import PRICES_FILE, RISK_FILE
from factors.risk import RiskFactor


def main():

    print("\n===== RISK PIPELINE =====\n")

    # --------------------------------------------------
    # Load price data
    # --------------------------------------------------

    print("Loading price data...")

    prices = pl.read_parquet(PRICES_FILE)

    print(f"Price rows: {len(prices):,}")
    print(f"Stocks: {prices['ticker'].n_unique():,}")

    # --------------------------------------------------
    # Calculate risk
    # --------------------------------------------------

    risk_factor = RiskFactor()

    risk = risk_factor.calculate(prices)

    print("\nRisk calculation completed.")

    # --------------------------------------------------
    # Save
    # --------------------------------------------------

    risk.write_parquet(RISK_FILE)

    print("\nSaved risk data to:")
    print(RISK_FILE)

    # --------------------------------------------------
    # Reload
    # --------------------------------------------------

    saved = pl.read_parquet(RISK_FILE)

    # --------------------------------------------------
    # Validation
    # --------------------------------------------------

    print("\n===== SAVED DATA VALIDATION =====")

    print(f"Rows: {saved.height:,}")
    print(f"Columns: {len(saved.columns)}")

    print("\nSchema:")
    print(saved.schema)

    input_stocks = prices["ticker"].n_unique()
    output_stocks = saved["ticker"].n_unique()

    print(f"\nInput stocks:  {input_stocks}")
    print(f"Output stocks: {output_stocks}")

    latest_date = saved["date"].max()

    print(f"\nLatest factor date: {latest_date}")

    assert saved.height == prices.height

    assert input_stocks == output_stocks

    assert set(saved.columns) == {
        "date",
        "ticker",
        "daily_return",
        "volatility_252",
        "max_drawdown_252",
    }

    assert (
        saved
        .filter(pl.col("volatility_252").is_not_null())
        .height
        > 0
    )

    assert (
        saved
        .filter(pl.col("max_drawdown_252").is_not_null())
        .height
        > 0
    )

    # --------------------------------------------------
    # Latest risk ranking
    # --------------------------------------------------

    latest = (
        saved
        .filter(pl.col("date") == latest_date)
        .filter(
            pl.col("volatility_252").is_not_null()
            & pl.col("max_drawdown_252").is_not_null()
        )
    )

    print("\n===== TOP 20 HIGHEST VOLATILITY =====")

    print(
        latest
        .sort("volatility_252", descending=True)
        .head(20)
    )

    print("\n===== TOP 20 WORST DRAWDOWN =====")

    print(
        latest
        .sort("max_drawdown_252")
        .head(20)
    )

    print("\n===== PIPELINE SUCCESS =====")

    print(
        "Risk factors calculated, persisted, "
        "reloaded and validated successfully."
    )


if __name__ == "__main__":
    main()