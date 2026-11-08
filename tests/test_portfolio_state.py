
import pytest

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


def test_fractional_shares_rejected():
    with pytest.raises(TypeError, match="must be an integer"):
        PortfolioState(
            cash=10_000,
            positions={"TCS": 2.5},
        )


def test_float_shares_rejected():
    with pytest.raises(TypeError, match="must be an integer"):
        PortfolioState(
            cash=10_000,
            positions={"TCS": 10.0},
        )


def test_missing_price():
    state = PortfolioState(
        cash=10_000,
        positions={"TCS": 5},
    )

    with pytest.raises(ValueError, match="TCS"):
        state.market_value({})


def test_negative_cash():
    with pytest.raises(ValueError, match="cash cannot be negative"):
        PortfolioState(cash=-1)


def test_negative_shares():
    with pytest.raises(ValueError, match="cannot be negative"):
        PortfolioState(
            cash=10_000,
            positions={"TCS": -5},
        )


def test_invalid_positions_type():
    with pytest.raises(TypeError, match="positions must be a dictionary"):
        PortfolioState(
            cash=10_000,
            positions=[],
        )


def test_boolean_shares_rejected():
    with pytest.raises(TypeError, match="must be an integer"):
        PortfolioState(
            cash=10_000,
            positions={"TCS": True},
        )
