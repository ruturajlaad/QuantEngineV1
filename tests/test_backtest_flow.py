
import polars as pl

from backtest.portfolio_state import PortfolioState
from backtest.execution import ExecutionEngine
from portfolio.rebalancer import PortfolioRebalancer


def test_complete_transaction_flow():
    # ---------------------------------------------------------
    # 1. Initial portfolio
    #
    # Total equity: ₹10,00,000
    # Cash:         ₹2,00,000
    # TCS:          100 shares @ ₹8,000
    # ---------------------------------------------------------

    state = PortfolioState(
        cash=200_000.0,
        positions={
            "TCS": 100,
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

    current = pl.DataFrame({
        "ticker": ["TCS"],
        "shares": [100],
        "price": [8_000.0],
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
    # 4. Generate Trade objects
    # ---------------------------------------------------------

    trades = rebalancer.generate_trade_objects(
        current=current,
        target=target,
        cash=state.cash,
    )

    # ---------------------------------------------------------
    # 5. Verify expected trades
    #
    # Target TCS:
    # ₹5,00,000 / ₹8,000 = 62 whole shares
    #
    # Target RELIANCE:
    # ₹5,00,000 / ₹2,000 = 250 shares
    #
    # TCS SELL: 100 - 62 = 38 shares
    # ---------------------------------------------------------

    trade_map = {
        trade.ticker: trade
        for trade in trades
    }

    assert trade_map["TCS"].action == "SELL"
    assert trade_map["TCS"].shares == 38

    assert trade_map["RELIANCE"].action == "BUY"
    assert trade_map["RELIANCE"].shares == 250

    assert all(
        isinstance(trade.shares, int)
        for trade in trades
    )

    # Confirm the calculated DataFrame also contains
    # whole-share quantities.
    assert trades_df["target_shares"].to_list() == [62, 250]
    assert trades_df["trade_shares"].to_list() == [-38, 250]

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
    #
    # TCS:       62 shares
    # RELIANCE: 250 shares
    # Cash:      ₹4,000
    # ---------------------------------------------------------

    assert new_state.cash == 4_000.0

    assert new_state.positions["TCS"] == 62
    assert new_state.positions["RELIANCE"] == 250

    # ---------------------------------------------------------
    # 8. Verify total equity is preserved
    # ---------------------------------------------------------

    assert new_state.total_equity(prices) == 1_000_000.0


if __name__ == "__main__":
    test_complete_transaction_flow()
    print("All backtest flow tests passed")
