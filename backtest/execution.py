
from .portfolio_state import PortfolioState
from .trade import Trade


class ExecutionEngine:
    """
    Executes portfolio trades against a portfolio state.

    Execution rules:
    - SELL trades execute before BUY trades.
    - HOLD trades have no effect.
    - Trades are validated before execution.
    - The original PortfolioState is never mutated.
    - Cash calculations use a small numerical tolerance.
    - All executed share quantities remain integers.
    """

    CASH_ABSOLUTE_EPSILON = 1e-9
    CASH_RELATIVE_EPSILON = 1e-12

    def execute(
        self,
        state: PortfolioState,
        trades: list[Trade],
    ) -> PortfolioState:

        if not isinstance(state, PortfolioState):
            raise TypeError("state must be a PortfolioState")

        new_cash = state.cash
        new_positions = state.positions.copy()

        # Validate all trades before executing anything.
        for trade in trades:
            if not isinstance(trade, Trade):
                raise TypeError(
                    "All trades must be Trade instances"
                )

        # Execute sells first so their proceeds can fund buys.
        sell_trades = [
            trade for trade in trades
            if trade.action == "SELL"
        ]

        buy_trades = [
            trade for trade in trades
            if trade.action == "BUY"
        ]

        hold_trades = [
            trade for trade in trades
            if trade.action == "HOLD"
        ]

        ordered_trades = (
            sell_trades + buy_trades + hold_trades
        )

        for trade in ordered_trades:

            trade_value = trade.value

            if trade.action == "BUY":

                cash_tolerance = max(
                    self.CASH_ABSOLUTE_EPSILON,
                    abs(trade_value)
                    * self.CASH_RELATIVE_EPSILON,
                )

                if trade_value > new_cash:
                    difference = trade_value - new_cash

                    if difference > cash_tolerance:
                        raise ValueError(
                            f"Insufficient cash for BUY of "
                            f"{trade.ticker}"
                        )

                new_cash -= trade_value

                if new_cash < 0:
                    if abs(new_cash) <= cash_tolerance:
                        new_cash = 0.0

                elif abs(new_cash) <= self.CASH_ABSOLUTE_EPSILON:
                    new_cash = 0.0

                new_positions[trade.ticker] = (
                    new_positions.get(trade.ticker, 0)
                    + trade.shares
                )

            elif trade.action == "SELL":

                current_shares = new_positions.get(
                    trade.ticker,
                    0,
                )

                if trade.shares > current_shares:
                    raise ValueError(
                        f"Insufficient shares for SELL of "
                        f"{trade.ticker}: "
                        f"requested {trade.shares}, "
                        f"only {current_shares} available"
                    )

                new_cash += trade_value

                remaining_shares = (
                    current_shares - trade.shares
                )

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
