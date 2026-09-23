from backtest.portfolio_state import PortfolioState


def test_empty_portfolio():
    state = PortfolioState(cash=100_000)

    assert state.cash == 100_000
    assert state.positions == {}

    assert state.market_value({}) == 0.0
    assert state.total_equity({}) == 100_000


def test_market_value():
    state = PortfolioState(
        cash=50_000,
        positions={
            "TCS": 5,
            "RELIANCE": 10,
        },
    )

    prices = {
        "TCS": 3_000,
        "RELIANCE": 1_500,
    }

    assert state.market_value(prices) == 30_000
    assert state.total_equity(prices) == 80_000


def test_fractional_shares():
    state = PortfolioState(
        cash=10_000,
        positions={
            "TCS": 2.5,
        },
    )

    prices = {
        "TCS": 3_000,
    }

    assert state.market_value(prices) == 7_500
    assert state.total_equity(prices) == 17_500


def test_missing_price():
    state = PortfolioState(
        cash=10_000,
        positions={
            "TCS": 5,
        },
    )

    try:
        state.market_value({})
        assert False, "Expected ValueError"
    except ValueError as e:
        assert "TCS" in str(e)


def test_negative_cash():
    try:
        PortfolioState(cash=-1)
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_negative_shares():
    try:
        PortfolioState(
            cash=10_000,
            positions={"TCS": -5},
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_invalid_positions_type():
    try:
        PortfolioState(
            cash=10_000,
            positions=[],
        )
        assert False, "Expected TypeError"
    except TypeError:
        pass


if __name__ == "__main__":
    test_empty_portfolio()
    test_market_value()
    test_fractional_shares()
    test_missing_price()
    test_negative_cash()
    test_negative_shares()
    test_invalid_positions_type()

    print("All portfolio state tests passed")