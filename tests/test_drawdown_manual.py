import math

import polars as pl

from config.settings import PRICES_FILE
from factors.risk import RiskFactor


def main():

    ticker = "TCS"

    print(f"\n===== {ticker} DRAWDOWN MANUAL VALIDATION =====")

    # --------------------------------------------------
    # Load TCS prices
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
    # Select latest 252 trading days
    # --------------------------------------------------

    window = prices.tail(252)

    latest_date = window["date"].max()

    print("\n===== MANUAL INPUT =====")

    print(f"Latest date: {latest_date}")
    print(f"Window rows: {window.height}")

    # --------------------------------------------------
    # Calculate running peak manually
    # --------------------------------------------------

    running_peak = (
        window["adj_close"]
        .cum_max()
    )

    drawdowns = (
        window["adj_close"]
        / running_peak
        - 1
    )

    manual_max_drawdown = drawdowns.min()

    # --------------------------------------------------
    # Find the actual peak and trough
    # --------------------------------------------------

    worst_index = drawdowns.arg_min()

    worst_date = window["date"][worst_index]
    worst_price = window["adj_close"][worst_index]

    peak_index = (
        window["adj_close"]
        .slice(0, worst_index + 1)
        .arg_max()
    )

    peak_date = window["date"][peak_index]
    peak_price = window["adj_close"][peak_index]

    print("\n===== MANUAL CALCULATION =====")

    print(f"Peak date:        {peak_date}")
    print(f"Peak price:       {peak_price}")

    print(f"Trough date:      {worst_date}")
    print(f"Trough price:     {worst_price}")

    print(
        f"Manual max drawdown: {manual_max_drawdown}"
    )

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
        .select("max_drawdown_252")
        .item()
    )

    print("\n===== FACTOR ENGINE =====")

    print(
        f"Engine max drawdown: {engine_value}"
    )

    # --------------------------------------------------
    # Compare
    # --------------------------------------------------

    difference = abs(
        manual_max_drawdown - engine_value
    )

    print("\n===== VALIDATION =====")

    print(f"Difference: {difference}")

    assert math.isclose(
        manual_max_drawdown,
        engine_value,
        rel_tol=1e-10,
        abs_tol=1e-10,
    )

    print(
        "PASS: Manual calculation matches factor engine."
    )


if __name__ == "__main__":
    main()