import polars as pl

from factors.trend import TrendFactor
from config.settings import PRICES_FILE


def main():

    print("\n===== TCS TREND MANUAL VALIDATION =====\n")

    prices = (
        pl.read_parquet(PRICES_FILE)
        .filter(pl.col("ticker") == "TCS")
        .sort("date")
    )

    print(f"Rows: {len(prices)}")
    print(f"First date: {prices['date'].min()}")
    print(f"Last date: {prices['date'].max()}")

    # --------------------------------------------------
    # Latest 200 observations
    # --------------------------------------------------

    latest = prices.tail(1)

    latest_date = latest["date"][0]
    latest_price = latest["adj_close"][0]

    window_50 = prices.tail(50)
    window_200 = prices.tail(200)

    manual_sma_50 = window_50["adj_close"].mean()
    manual_sma_200 = window_200["adj_close"].mean()

    manual_price_to_sma_50 = (
        latest_price / manual_sma_50
    ) - 1.0

    manual_price_to_sma_200 = (
        latest_price / manual_sma_200
    ) - 1.0

    if (
        latest_price > manual_sma_50
        and manual_sma_50 > manual_sma_200
    ):
        manual_signal = 1

    elif (
        latest_price < manual_sma_50
        and manual_sma_50 < manual_sma_200
    ):
        manual_signal = -1

    else:
        manual_signal = 0

    # --------------------------------------------------
    # Manual result
    # --------------------------------------------------

    print("\n===== MANUAL CALCULATION =====")

    print(f"Latest date:       {latest_date}")
    print(f"Latest price:      {latest_price}")
    print(f"Manual SMA50:      {manual_sma_50}")
    print(f"Manual SMA200:     {manual_sma_200}")
    print(
        f"Manual price/SMA50:  "
        f"{manual_price_to_sma_50}"
    )
    print(
        f"Manual price/SMA200: "
        f"{manual_price_to_sma_200}"
    )
    print(f"Manual trend signal: {manual_signal}")

    # --------------------------------------------------
    # Factor engine
    # --------------------------------------------------

    factor_engine = TrendFactor()

    result = factor_engine.calculate(prices)

    engine_latest = (
        result
        .filter(pl.col("date") == latest_date)
        .row(0, named=True)
    )

    engine_sma_50 = engine_latest["sma_50"]
    engine_sma_200 = engine_latest["sma_200"]

    engine_price_to_sma_50 = (
        engine_latest["price_to_sma_50"]
    )

    engine_price_to_sma_200 = (
        engine_latest["price_to_sma_200"]
    )

    engine_signal = engine_latest["trend_signal"]

    # --------------------------------------------------
    # Compare
    # --------------------------------------------------

    print("\n===== FACTOR ENGINE =====")

    print(f"Engine SMA50:       {engine_sma_50}")
    print(f"Engine SMA200:      {engine_sma_200}")
    print(
        f"Engine price/SMA50:  "
        f"{engine_price_to_sma_50}"
    )
    print(
        f"Engine price/SMA200: "
        f"{engine_price_to_sma_200}"
    )
    print(f"Engine trend signal: {engine_signal}")

    # --------------------------------------------------
    # Validation
    # --------------------------------------------------

    sma50_diff = abs(
        manual_sma_50 - engine_sma_50
    )

    sma200_diff = abs(
        manual_sma_200 - engine_sma_200
    )

    price_sma50_diff = abs(
        manual_price_to_sma_50
        - engine_price_to_sma_50
    )

    price_sma200_diff = abs(
        manual_price_to_sma_200
        - engine_price_to_sma_200
    )

    print("\n===== VALIDATION =====")

    print(f"SMA50 difference:        {sma50_diff}")
    print(f"SMA200 difference:       {sma200_diff}")
    print(
        f"Price/SMA50 difference:  "
        f"{price_sma50_diff}"
    )
    print(
        f"Price/SMA200 difference: "
        f"{price_sma200_diff}"
    )

    assert sma50_diff < 1e-9
    assert sma200_diff < 1e-9
    assert price_sma50_diff < 1e-9
    assert price_sma200_diff < 1e-9

    assert manual_signal == engine_signal

    print("PASS: SMA50 matches manual calculation.")
    print("PASS: SMA200 matches manual calculation.")
    print("PASS: Price/SMA ratios match.")
    print("PASS: Trend signal matches.")

    print("\n===== TREND MANUAL VALIDATION SUCCESS =====")


if __name__ == "__main__":
    main()