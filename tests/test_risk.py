import polars as pl

from config.settings import PRICES_FILE
from factors.risk import RiskFactor


def main():

    print("\n===== RISK FACTOR TEST =====\n")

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

    # --------------------------------------------------
    # Results
    # --------------------------------------------------

    print("\n===== RISK RESULT =====")

    print(f"Shape: {risk.shape}")

    print("\n===== SCHEMA =====")

    print(risk.schema)

    # --------------------------------------------------
    # Latest date
    # --------------------------------------------------

    latest_date = risk["date"].max()

    print("\n===== LATEST DATE =====")

    print(latest_date)

    latest = (
        risk
        .filter(pl.col("date") == latest_date)
        .filter(
            pl.col("volatility_252").is_not_null()
            & pl.col("max_drawdown_252").is_not_null()
        )
    )

    # --------------------------------------------------
    # Highest volatility
    # --------------------------------------------------

    print("\n===== TOP 20 HIGHEST VOLATILITY STOCKS =====")

    print(
        latest
        .sort("volatility_252", descending=True)
        .head(20)
    )

    # --------------------------------------------------
    # Lowest volatility
    # --------------------------------------------------

    print("\n===== TOP 20 LOWEST VOLATILITY STOCKS =====")

    print(
        latest
        .sort("volatility_252")
        .head(20)
    )

    # --------------------------------------------------
    # Worst drawdowns
    # --------------------------------------------------

    print("\n===== TOP 20 WORST MAX DRAWDOWN STOCKS =====")

    print(
        latest
        .sort("max_drawdown_252")
        .head(20)
    )

    # --------------------------------------------------
    # Basic validation
    # --------------------------------------------------

    assert risk.height == prices.height

    assert (
        risk["ticker"].n_unique()
        == prices["ticker"].n_unique()
    )

    assert "daily_return" in risk.columns
    assert "volatility_252" in risk.columns
    assert "max_drawdown_252" in risk.columns

    # --------------------------------------------------
    # Volatility validation
    # --------------------------------------------------

    negative_volatility = (
        risk
        .filter(
            pl.col("volatility_252").is_not_null()
            & (pl.col("volatility_252") < 0)
        )
        .height
    )

    assert negative_volatility == 0

    # --------------------------------------------------
    # Drawdown validation
    # --------------------------------------------------

    positive_drawdown = (
        risk
        .filter(
            pl.col("max_drawdown_252").is_not_null()
            & (pl.col("max_drawdown_252") > 0)
        )
        .height
    )

    assert positive_drawdown == 0

    # --------------------------------------------------
    # Final validation
    # --------------------------------------------------

    print("\n===== VALIDATION =====")

    print("PASS: Risk factor structure validated.")
    print("PASS: Stock count preserved.")
    print("PASS: Volatility is non-negative.")
    print("PASS: Maximum drawdown is non-positive.")

    print("\n===== RISK TEST SUCCESS =====")


if __name__ == "__main__":
    main()