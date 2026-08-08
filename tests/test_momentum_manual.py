import polars as pl

from config.settings import PRICES_FILE
from factors.momentum import MomentumFactor


TICKER_SEARCH = "ATHER"


def main():

    # ---------------------------------------------
    # Load prices
    # ---------------------------------------------

    all_prices = pl.read_parquet(PRICES_FILE)

    # Find matching tickers
    matches = (
        all_prices
        .filter(
            pl.col("ticker")
            .str.contains(TICKER_SEARCH, literal=False)
        )
        .select("ticker")
        .unique()
        .sort("ticker")
    )

    print("\n===== MATCHING TICKERS =====")
    print(matches)

    if matches.height == 0:
        print("No matching ticker found.")
        return

    # Use the first matching ticker
    ticker = matches["ticker"][0]

    print(f"\nUsing ticker: {ticker}")

    # ---------------------------------------------
    # Get stock data
    # ---------------------------------------------

    prices = (
        all_prices
        .filter(pl.col("ticker") == ticker)
        .sort("date")
    )

    print(f"\n===== {ticker} PRICE DATA =====")

    print(f"Rows: {prices.height}")
    print(f"First date: {prices['date'].min()}")
    print(f"Last date: {prices['date'].max()}")

    # Make sure we have enough history
    if prices.height < 253:
        print("Not enough historical data for 12-1 momentum.")
        return

    # ---------------------------------------------
    # Latest observation
    # ---------------------------------------------

    latest_idx = prices.height - 1

    latest_date = prices["date"][latest_idx]

    # 21 trading observations ago
    idx_21 = latest_idx - 21

    price_21_days_ago = prices["adj_close"][idx_21]
    date_21_days_ago = prices["date"][idx_21]

    # 252 trading observations ago
    idx_252 = latest_idx - 252

    price_252_days_ago = prices["adj_close"][idx_252]
    date_252_days_ago = prices["date"][idx_252]

    # ---------------------------------------------
    # Manual calculation
    # ---------------------------------------------

    manual_momentum = (
        price_21_days_ago / price_252_days_ago
    ) - 1

    print("\n===== RAW VALUES =====")

    print(f"Latest date:        {latest_date}")
    print(
        f"Price 21 days ago:  "
        f"{date_21_days_ago} -> {price_21_days_ago}"
    )
    print(
        f"Price 252 days ago: "
        f"{date_252_days_ago} -> {price_252_days_ago}"
    )

    print("\n===== MANUAL CALCULATION =====")

    print(
        f"({price_21_days_ago} / "
        f"{price_252_days_ago}) - 1"
    )

    print(
        f"Manual 12-1 momentum: "
        f"{manual_momentum}"
    )

    # ---------------------------------------------
    # Calculate using our factor engine
    # ---------------------------------------------

    momentum = MomentumFactor()

    result = momentum.calculate(prices)

    calculated = (
        result
        .filter(
            pl.col("date") == latest_date
        )
        .select("momentum_12_1")
        .item()
    )

    print("\n===== FACTOR ENGINE =====")

    print(
        f"Engine 12-1 momentum: "
        f"{calculated}"
    )

    # ---------------------------------------------
    # Compare
    # ---------------------------------------------

    difference = abs(
        manual_momentum - calculated
    )

    print("\n===== VALIDATION =====")

    print(f"Difference: {difference}")

    if difference < 1e-10:
        print(
            "PASS: Manual calculation "
            "matches factor engine."
        )
    else:
        print(
            "FAIL: Manual calculation "
            "does not match."
        )


if __name__ == "__main__":
    main()