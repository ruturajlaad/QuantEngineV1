import math

import polars as pl

from config.settings import PRICES_FILE
from factors.risk import RiskFactor


def main():

    ticker = "TCS"

    print(f"\n===== {ticker} RISK MANUAL VALIDATION =====")

    # --------------------------------------------------
    # Load prices
    # --------------------------------------------------

    prices = (
        pl.read_parquet(PRICES_FILE)
        .filter(pl.col("ticker") == ticker)
        .sort("date")
    )

    print(f"Rows: {prices.height}")
    print(f"First date: {prices['date'].min()}")
    print(f"Last date: {prices['date'].max()}")

    # --------------------------------------------------
    # Calculate daily returns manually
    # --------------------------------------------------

    prices = prices.with_columns(
        (
            pl.col("adj_close")
            / pl.col("adj_close").shift(1)
            - 1
        ).alias("daily_return")
    )

    # --------------------------------------------------
    # Take the latest 252 daily returns
    # --------------------------------------------------

    latest_date = prices["date"].max()

    recent_returns = (
        prices
        .filter(pl.col("daily_return").is_not_null())
        .tail(252)
    )

    print("\n===== MANUAL INPUT =====")

    print(f"Latest date: {latest_date}")
    print(f"Return observations: {recent_returns.height}")

    # --------------------------------------------------
    # Manual volatility
    # --------------------------------------------------

    daily_std = recent_returns["daily_return"].std()

    manual_volatility = daily_std * math.sqrt(252)

    print("\n===== MANUAL CALCULATION =====")

    print(f"Daily standard deviation: {daily_std}")
    print(f"sqrt(252): {math.sqrt(252)}")
    print(f"Manual annualized volatility: {manual_volatility}")

    # --------------------------------------------------
    # Factor engine
    # --------------------------------------------------

    risk_factor = RiskFactor()

    risk = risk_factor.calculate(
        pl.read_parquet(PRICES_FILE)
    )

    engine_value = (
        risk
        .filter(
            (pl.col("ticker") == ticker)
            & (pl.col("date") == latest_date)
        )
        .select("volatility_252")
        .item()
    )

    print("\n===== FACTOR ENGINE =====")

    print(f"Engine annualized volatility: {engine_value}")

    # --------------------------------------------------
    # Compare
    # --------------------------------------------------

    difference = abs(
        manual_volatility - engine_value
    )

    print("\n===== VALIDATION =====")

    print(f"Difference: {difference}")

    assert math.isclose(
        manual_volatility,
        engine_value,
        rel_tol=1e-10,
        abs_tol=1e-10,
    )

    print("PASS: Manual calculation matches factor engine.")


if __name__ == "__main__":
    main()