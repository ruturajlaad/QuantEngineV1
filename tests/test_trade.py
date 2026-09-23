from backtest.trade import Trade


def test_buy_trade():
    trade = Trade(
        ticker="TCS",
        action="BUY",
        shares=10,
        price=3_000,
    )

    assert trade.ticker == "TCS"
    assert trade.action == "BUY"
    assert trade.shares == 10
    assert trade.price == 3_000
    assert trade.value == 30_000


def test_sell_trade():
    trade = Trade(
        ticker="RELIANCE",
        action="SELL",
        shares=5,
        price=1_500,
    )

    assert trade.value == 7_500


def test_fractional_shares():
    trade = Trade(
        ticker="TCS",
        action="BUY",
        shares=2.5,
        price=3_000,
    )

    assert trade.value == 7_500


def test_invalid_action():
    try:
        Trade(
            ticker="TCS",
            action="INVALID",
            shares=10,
            price=3_000,
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_negative_shares():
    try:
        Trade(
            ticker="TCS",
            action="BUY",
            shares=-1,
            price=3_000,
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_negative_price():
    try:
        Trade(
            ticker="TCS",
            action="BUY",
            shares=10,
            price=-100,
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_empty_ticker():
    try:
        Trade(
            ticker="",
            action="BUY",
            shares=10,
            price=3_000,
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass


if __name__ == "__main__":
    test_buy_trade()
    test_sell_trade()
    test_fractional_shares()
    test_invalid_action()
    test_negative_shares()
    test_negative_price()
    test_empty_ticker()

    print("All trade tests passed")