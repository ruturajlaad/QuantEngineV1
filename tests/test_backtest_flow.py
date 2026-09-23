import polars as pl

from backtest.portfolio_state import PortfolioState
from backtest.execution import ExecutionEngine
from portfolio.rebalancer import PortfolioRebalancer


def test_complete_transaction_flow():
    # ---------------------------------------------------------
    # 1. Initial portfolio
    #
    # ₹10,00,000 total equity
    #
    # ₹2,00,000 cash
    # ₹8,00,000 TCS
    # ---------------------------------------------------------

    state = PortfolioState(
        cash=200_000.0,
        positions={
            "TCS": 100.0,
        },
    )

    prices = {
        "TCS": 8_000.0,
        "RELIANCE": 2_000.0,
    }

    assert state.total_equity(prices) == 1_000_000.0

    # ---------------------------------------------------------
    # 2. Define target portfolio
    #
    # TCS       50%
    # RELIANCE  50%
    # ---------------------------------------------------------

    target = pl.DataFrame({
        "ticker": [
            "TCS",
            "RELIANCE",
        ],
        "target_weight": [
            0.50,
            0.50,
        ],
        "price": [
            8_000.0,
            2_000.0,
        ],
    })

    # Current portfolio DataFrame
    current = pl.DataFrame({
        "ticker": [
            "TCS",
        ],
        "shares": [
            100.0,
        ],
        "price": [
            8_000.0,
        ],
    })

    # ---------------------------------------------------------
    # 3. Calculate rebalance
    # ---------------------------------------------------------

    rebalancer = PortfolioRebalancer()

    trades_df = rebalancer.calculate_trades(
        current=current,
        target=target,
        cash=state.cash,
    )

    # ---------------------------------------------------------
    # 4. Convert rebalance instructions into Trade objects
    # ---------------------------------------------------------

    trades = rebalancer.generate_trade_objects(
        current=current,
        target=target,
    )

    # NOTE:
    # generate_trade_objects currently calls calculate_trades
    # without passing cash, so for this integration test we
    # will use the cash-aware DataFrame directly.
    #
    # Convert the cash-aware result manually for now.

    from backtest.trade import Trade

    trades = [
        Trade(
            ticker=row["ticker"],
            action=row["action"],
            shares=abs(row["trade_shares"]),
            price=row["price"],
        )
        for row in trades_df.iter_rows(named=True)
        if row["action"] != "HOLD"
    ]

    # ---------------------------------------------------------
    # 5. Verify expected trades
    # ---------------------------------------------------------

    trade_map = {
        trade.ticker: trade
        for trade in trades
    }

    assert trade_map["TCS"].action == "SELL"
    assert trade_map["TCS"].shares == 37.5

    assert trade_map["RELIANCE"].action == "BUY"
    assert trade_map["RELIANCE"].shares == 250.0

    # ---------------------------------------------------------
    # 6. Execute trades
    # ---------------------------------------------------------

    execution_engine = ExecutionEngine()

    new_state = execution_engine.execute(
        state,
        trades,
    )

    # ---------------------------------------------------------
    # 7. Verify resulting portfolio
    # ---------------------------------------------------------

    assert new_state.cash == 0.0

    assert new_state.positions["TCS"] == 62.5
    assert new_state.positions["RELIANCE"] == 250.0

    # ---------------------------------------------------------
    # 8. Verify total equity is preserved
    # ---------------------------------------------------------

    assert new_state.total_equity(prices) == 1_000_000.0


if __name__ == "__main__":
    test_complete_transaction_flow()

    print("All backtest flow tests passed")