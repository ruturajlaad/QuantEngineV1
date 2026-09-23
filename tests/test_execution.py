from backtest.portfolio_state import PortfolioState
from backtest.execution import ExecutionEngine
from backtest.trade import Trade


def test_buy():
    state = PortfolioState(
        cash=100_000,
        positions={},
    )

    trades = [
        Trade(
            ticker="TCS",
            action="BUY",
            shares=10,
            price=3_000,
        )
    ]

    engine = ExecutionEngine()
    new_state = engine.execute(state, trades)

    assert new_state.cash == 70_000
    assert new_state.positions == {
        "TCS": 10
    }


def test_sell():
    state = PortfolioState(
        cash=50_000,
        positions={
            "TCS": 20,
        },
    )

    trades = [
        Trade(
            ticker="TCS",
            action="SELL",
            shares=5,
            price=3_000,
        )
    ]

    engine = ExecutionEngine()
    new_state = engine.execute(state, trades)

    assert new_state.cash == 65_000
    assert new_state.positions == {
        "TCS": 15
    }


def test_buy_existing_position():
    state = PortfolioState(
        cash=50_000,
        positions={
            "TCS": 10,
        },
    )

    trades = [
        Trade(
            ticker="TCS",
            action="BUY",
            shares=5,
            price=3_000,
        )
    ]

    engine = ExecutionEngine()
    new_state = engine.execute(state, trades)

    assert new_state.cash == 35_000
    assert new_state.positions["TCS"] == 15


def test_sell_entire_position():
    state = PortfolioState(
        cash=10_000,
        positions={
            "TCS": 5,
        },
    )

    trades = [
        Trade(
            ticker="TCS",
            action="SELL",
            shares=5,
            price=3_000,
        )
    ]

    engine = ExecutionEngine()
    new_state = engine.execute(state, trades)

    assert new_state.cash == 25_000
    assert new_state.positions == {}


def test_insufficient_cash():
    state = PortfolioState(
        cash=10_000,
        positions={},
    )

    trades = [
        Trade(
            ticker="TCS",
            action="BUY",
            shares=5,
            price=3_000,
        )
    ]

    engine = ExecutionEngine()

    try:
        engine.execute(state, trades)
        assert False, "Expected ValueError"
    except ValueError as e:
        assert "Insufficient cash" in str(e)


def test_overselling():
    state = PortfolioState(
        cash=10_000,
        positions={
            "TCS": 5,
        },
    )

    trades = [
        Trade(
            ticker="TCS",
            action="SELL",
            shares=10,
            price=3_000,
        )
    ]

    engine = ExecutionEngine()

    try:
        engine.execute(state, trades)
        assert False, "Expected ValueError"
    except ValueError as e:
        assert "only 5" in str(e)


def test_hold():
    state = PortfolioState(
        cash=10_000,
        positions={
            "TCS": 5,
        },
    )

    trades = [
        Trade(
            ticker="TCS",
            action="HOLD",
            shares=0,
            price=3_000,
        )
    ]

    engine = ExecutionEngine()
    new_state = engine.execute(state, trades)

    assert new_state.cash == 10_000
    assert new_state.positions == {
        "TCS": 5
    }


def test_invalid_trade_type():
    state = PortfolioState(
        cash=100_000,
        positions={},
    )

    trades = [
        {
            "ticker": "TCS",
            "action": "BUY",
            "shares": 10,
            "price": 3_000,
        }
    ]

    engine = ExecutionEngine()

    try:
        engine.execute(state, trades)
        assert False, "Expected TypeError"
    except TypeError:
        pass


if __name__ == "__main__":
    test_buy()
    test_sell()
    test_buy_existing_position()
    test_sell_entire_position()
    test_insufficient_cash()
    test_overselling()
    test_hold()
    test_invalid_trade_type()

    print("All execution tests passed")