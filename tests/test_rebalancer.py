import polars as pl

from portfolio.rebalancer import PortfolioRebalancer


def test_rebalancer():

    current = pl.DataFrame({
        "ticker": [
            "AAA",
            "BBB",
            "DDD",
        ],
        "shares": [
            10.0,
            20.0,
            5.0,
        ],
        "price": [
            100.0,
            50.0,
            100.0,
        ],
    })

    target = pl.DataFrame({
        "ticker": [
            "AAA",
            "BBB",
            "CCC",
        ],
        "target_weight": [
            0.30,
            0.30,
            0.40,
        ],
        "price": [
            100.0,
            50.0,
            100.0,
        ],
    })

    rebalancer = PortfolioRebalancer()

    trades = rebalancer.calculate_trades(
        current=current,
        target=target,
    )

    aaa = trades.filter(
        pl.col("ticker") == "AAA"
    ).row(0)

    bbb = trades.filter(
        pl.col("ticker") == "BBB"
    ).row(0)

    ccc = trades.filter(
        pl.col("ticker") == "CCC"
    ).row(0)

    ddd = trades.filter(
        pl.col("ticker") == "DDD"
    ).row(0)

    # Current portfolio value:
    # AAA = 10 × 100 = 1000
    # BBB = 20 × 50  = 1000
    # DDD = 5 × 100  = 500
    # Total = 2500

    # AAA target = 30% × 2500 = 750
    # Target shares = 750 / 100 = 7.5
    assert aaa[2] == 10.0
    assert aaa[5] == 7.5
    assert aaa[6] == -2.5
    assert aaa[7] == "SELL"

    # BBB target = 30% × 2500 = 750
    # Target shares = 750 / 50 = 15
    assert bbb[2] == 20.0
    assert bbb[5] == 15.0
    assert bbb[6] == -5.0
    assert bbb[7] == "SELL"

    # CCC is new.
    # Target = 40% × 2500 = 1000
    # Target shares = 1000 / 100 = 10
    assert ccc[2] == 0.0
    assert ccc[5] == 10.0
    assert ccc[6] == 10.0
    assert ccc[7] == "BUY"

    # DDD is no longer in the target.
    # Therefore target weight = 0
    # and all 5 shares must be sold.
    assert ddd[2] == 5.0
    assert ddd[4] == 0.0
    assert ddd[5] == 0.0
    assert ddd[6] == -5.0
    assert ddd[7] == "SELL"


def test_missing_columns():

    current = pl.DataFrame({
        "ticker": ["AAA"],
    })

    target = pl.DataFrame({
        "ticker": ["AAA"],
        "target_weight": [1.0],
        "price": [100.0],
    })

    rebalancer = PortfolioRebalancer()

    try:
        rebalancer.calculate_trades(
            current=current,
            target=target,
        )
        assert False
    except ValueError:
        pass


if __name__ == "__main__":
    test_rebalancer()
    test_missing_columns()

    print("All rebalancer tests passed")