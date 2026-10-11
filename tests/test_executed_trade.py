from datetime import date

import pytest

from backtest.executed_trade import ExecutedTrade
from backtest.trade import Trade


def test_executed_trade():
    trade = Trade(
        ticker="TCS",
        action="BUY",
        shares=10,
        price=3000,
    )

    executed = ExecutedTrade(
        date=date(2026, 1, 5),
        trade=trade,
    )

    assert executed.date == date(2026, 1, 5)
    assert executed.trade == trade


def test_invalid_date():
    trade = Trade(
        ticker="TCS",
        action="BUY",
        shares=10,
        price=3000,
    )

    with pytest.raises(TypeError):
        ExecutedTrade(
            date="2026-01-05",
            trade=trade,
        )


def test_invalid_trade():
    with pytest.raises(TypeError):
        ExecutedTrade(
            date=date(2026, 1, 5),
            trade="not a trade",
        )