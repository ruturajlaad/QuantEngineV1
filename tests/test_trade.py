
import pytest

from backtest.trade import Trade


def test_valid_buy_trade():
    trade = Trade(
        ticker="RELIANCE",
        action="BUY",
        shares=10,
        price=2500.0,
    )

    assert trade.value == 25000.0


def test_valid_sell_trade():
    trade = Trade(
        ticker="TCS",
        action="SELL",
        shares=5,
        price=4000.0,
    )

    assert trade.value == 20000.0


def test_zero_shares_allowed():
    trade = Trade(
        ticker="INFY",
        action="HOLD",
        shares=0,
        price=1500.0,
    )

    assert trade.value == 0.0


def test_fractional_shares_rejected():
    with pytest.raises(TypeError, match="shares must be an integer"):
        Trade(
            ticker="RELIANCE",
            action="BUY",
            shares=2.5,
            price=2500.0,
        )


def test_negative_shares_rejected():
    with pytest.raises(ValueError, match="shares cannot be negative"):
        Trade(
            ticker="RELIANCE",
            action="BUY",
            shares=-2,
            price=2500.0,
        )


def test_invalid_action_rejected():
    with pytest.raises(ValueError, match="action must be"):
        Trade(
            ticker="RELIANCE",
            action="INVALID",
            shares=2,
            price=2500.0,
        )


def test_negative_price_rejected():
    with pytest.raises(ValueError, match="price cannot be negative"):
        Trade(
            ticker="RELIANCE",
            action="BUY",
            shares=2,
            price=-100.0,
        )
