
import polars as pl

from backtest.trade import Trade
from portfolio.rebalancer import PortfolioRebalancer


def test_rebalancer():

    current = pl.DataFrame({
        "ticker": ["AAA", "BBB", "DDD"],
        "shares": [10.0, 20.0, 5.0],
        "price": [100.0, 50.0, 100.0],
    })

    target = pl.DataFrame({
        "ticker": ["AAA", "BBB", "CCC"],
        "target_weight": [0.30, 0.30, 0.40],
        "price": [100.0, 50.0, 100.0],
    })

    rebalancer = PortfolioRebalancer()

    trades = rebalancer.calculate_trades(
        current=current,
        target=target,
    )

    aaa = trades.filter(pl.col("ticker") == "AAA").row(0)
    bbb = trades.filter(pl.col("ticker") == "BBB").row(0)
    ccc = trades.filter(pl.col("ticker") == "CCC").row(0)
    ddd = trades.filter(pl.col("ticker") == "DDD").row(0)

    # Total portfolio value = 2500

    # AAA target = 30% × 2500 = 750
    # 750 / 100 = 7.5 → 7 shares
    assert aaa[2] == 10.0
    assert aaa[5] == 7
    assert aaa[6] == -3
    assert aaa[7] == "SELL"

    # BBB target = 30% × 2500 = 750
    # 750 / 50 = 15 shares
    assert bbb[2] == 20.0
    assert bbb[5] == 15
    assert bbb[6] == -5
    assert bbb[7] == "SELL"

    # CCC target = 40% × 2500 = 1000
    # 1000 / 100 = 10 shares
    assert ccc[2] == 0.0
    assert ccc[5] == 10
    assert ccc[6] == 10
    assert ccc[7] == "BUY"

    # DDD is no longer in the target portfolio.
    assert ddd[2] == 5.0
    assert ddd[4] == 0.0
    assert ddd[5] == 0
    assert ddd[6] == -5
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
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_generate_trade_objects():

    current = pl.DataFrame({
        "ticker": ["AAA", "BBB", "DDD"],
        "shares": [10.0, 20.0, 5.0],
        "price": [100.0, 50.0, 100.0],
    })

    target = pl.DataFrame({
        "ticker": ["AAA", "BBB", "CCC"],
        "target_weight": [0.30, 0.30, 0.40],
        "price": [100.0, 50.0, 100.0],
    })

    rebalancer = PortfolioRebalancer()

    trades = rebalancer.generate_trade_objects(
        current,
        target,
    )

    assert all(isinstance(trade, Trade) for trade in trades)

    trade_map = {
        trade.ticker: trade
        for trade in trades
    }

    assert trade_map["AAA"].action == "SELL"
    assert trade_map["AAA"].shares == 3

    assert trade_map["BBB"].action == "SELL"
    assert trade_map["BBB"].shares == 5

    assert trade_map["CCC"].action == "BUY"
    assert trade_map["CCC"].shares == 10

    assert trade_map["DDD"].action == "SELL"
    assert trade_map["DDD"].shares == 5


def test_rebalancer_includes_cash():

    current = pl.DataFrame({
        "ticker": ["TCS"],
        "shares": [100.0],
        "price": [8_000.0],
    })

    target = pl.DataFrame({
        "ticker": ["TCS", "RELIANCE"],
        "target_weight": [0.50, 0.50],
        "price": [8_000.0, 2_000.0],
    })

    rebalancer = PortfolioRebalancer()

    result = rebalancer.calculate_trades(
        current=current,
        target=target,
        cash=200_000.0,
    )

    result_map = {
        row["ticker"]: row
        for row in result.iter_rows(named=True)
    }

    # Total portfolio = ₹10,00,000
    assert result_map["TCS"]["target_value"] == 500_000.0
    assert result_map["RELIANCE"]["target_value"] == 500_000.0

    # TCS: 500000 / 8000 = 62.5 → 62 shares
    assert result_map["TCS"]["target_shares"] == 62

    # RELIANCE: 500000 / 2000 = 250 shares
    assert result_map["RELIANCE"]["target_shares"] == 250


def test_generate_trade_objects_with_cash():

    current = pl.DataFrame({
        "ticker": ["TCS"],
        "shares": [100.0],
        "price": [8_000.0],
    })

    target = pl.DataFrame({
        "ticker": ["TCS", "RELIANCE"],
        "target_weight": [0.50, 0.50],
        "price": [8_000.0, 2_000.0],
    })

    rebalancer = PortfolioRebalancer()

    trades = rebalancer.generate_trade_objects(
        current=current,
        target=target,
        cash=200_000.0,
    )

    trade_map = {
        trade.ticker: trade
        for trade in trades
    }

    assert trade_map["TCS"].action == "SELL"
    assert trade_map["TCS"].shares == 38

    assert trade_map["RELIANCE"].action == "BUY"
    assert trade_map["RELIANCE"].shares == 250


def test_rebalancer_with_empty_current_portfolio():

    current = pl.DataFrame({
        "ticker": pl.Series([], dtype=pl.String),
        "shares": pl.Series([], dtype=pl.Float64),
        "price": pl.Series([], dtype=pl.Float64),
    })

    target = pl.DataFrame({
        "ticker": ["TCS", "INFY"],
        "target_weight": [0.50, 0.50],
        "price": [3000.0, 1500.0],
    })

    rebalancer = PortfolioRebalancer()

    trades = rebalancer.generate_trade_objects(
        current=current,
        target=target,
        cash=1_000_000.0,
    )

    trade_map = {
        trade.ticker: trade
        for trade in trades
    }

    assert trade_map["TCS"].action == "BUY"
    assert trade_map["TCS"].shares == 166

    assert trade_map["INFY"].action == "BUY"
    assert trade_map["INFY"].shares == 333


def test_all_trade_quantities_are_whole_numbers():

    current = pl.DataFrame({
        "ticker": ["TCS"],
        "shares": [10.0],
        "price": [1300.0],
    })

    target = pl.DataFrame({
        "ticker": ["TCS", "INFY"],
        "target_weight": [0.50, 0.50],
        "price": [1300.0, 300.0],
    })

    rebalancer = PortfolioRebalancer()

    trades = rebalancer.generate_trade_objects(
        current=current,
        target=target,
        cash=100_000.0,
    )

    assert all(
        trade.shares == int(trade.shares)
        for trade in trades
    )


if __name__ == "__main__":
    test_rebalancer()
    test_missing_columns()
    test_generate_trade_objects()
    test_rebalancer_includes_cash()
    test_generate_trade_objects_with_cash()
    test_rebalancer_with_empty_current_portfolio()
    test_all_trade_quantities_are_whole_numbers()

    print("All rebalancer tests passed")
