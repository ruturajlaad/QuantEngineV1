from backtest.portfolio_state import PortfolioState
from backtest.trade import Trade


class ExecutionEngine:
    def execute(
        self,
        state: PortfolioState,
        trades: list[Trade],
    ) -> PortfolioState:
        if not isinstance(state, PortfolioState):
            raise TypeError("state must be a PortfolioState")

        if not isinstance(trades, list):
            raise TypeError("trades must be a list")

        new_cash = state.cash
        new_positions = state.positions.copy()

        for trade in trades:
            if not isinstance(trade, Trade):
                raise TypeError("all trades must be Trade objects")

            trade_value = trade.value

            if trade.action == "BUY":
                if trade_value > new_cash:
                    raise ValueError(
                        f"Insufficient cash for BUY of {trade.ticker}"
                    )

                new_cash -= trade_value

                new_positions[trade.ticker] = (
                    new_positions.get(trade.ticker, 0.0)
                    + trade.shares
                )

            elif trade.action == "SELL":
                current_shares = new_positions.get(
                    trade.ticker,
                    0.0,
                )

                if trade.shares > current_shares:
                    raise ValueError(
                        f"Cannot sell {trade.shares} shares of "
                        f"{trade.ticker}; "
                        f"only {current_shares} available"
                    )

                new_cash += trade_value

                remaining_shares = current_shares - trade.shares

                if remaining_shares == 0:
                    new_positions.pop(trade.ticker, None)
                else:
                    new_positions[trade.ticker] = remaining_shares

            elif trade.action == "HOLD":
                continue

        return PortfolioState(
            cash=new_cash,
            positions=new_positions,
        )