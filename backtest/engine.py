from datetime import date

import polars as pl

from backtest.executed_trade import ExecutedTrade
from backtest.config import BacktestConfig
from backtest.execution import ExecutionEngine
from backtest.portfolio_state import PortfolioState
from backtest.result import BacktestResult
from backtest.scheduler import RebalanceScheduler
from backtest.trade import Trade
from portfolio.rebalancer import PortfolioRebalancer
from backtest.calendar import MarketCalendar


class BacktestEngine:
    def __init__(
        self,
        config: BacktestConfig,
        prices: pl.DataFrame,
        scores: pl.DataFrame,
        strategy,
        portfolio_builder,
    ):
        if not isinstance(config, BacktestConfig):
            raise TypeError(
                "config must be a BacktestConfig"
            )

        if not isinstance(prices, pl.DataFrame):
            raise TypeError(
                "prices must be a Polars DataFrame"
            )

        if not isinstance(scores, pl.DataFrame):
            raise TypeError(
                "scores must be a Polars DataFrame"
            )

        required_price_columns = {
            "date",
            "ticker",
            "adj_close",
        }

        missing_prices = (
            required_price_columns
            - set(prices.columns)
        )

        if missing_prices:
            raise ValueError(
                f"Prices missing required columns: "
                f"{sorted(missing_prices)}"
            )

        required_score_columns = {
            "date",
            "ticker",
            "composite_score",
        }

        missing_scores = (
            required_score_columns
            - set(scores.columns)
        )

        if missing_scores:
            raise ValueError(
                f"Scores missing required columns: "
                f"{sorted(missing_scores)}"
            )

        if prices.is_empty():
            raise ValueError(
                "Prices dataframe cannot be empty"
            )

        if scores.is_empty():
            raise ValueError(
                "Scores dataframe cannot be empty"
            )

        self.config = config
        self.prices = prices
        self.scores = scores
        self.strategy = strategy
        self.portfolio_builder = portfolio_builder

        self.rebalancer = PortfolioRebalancer()
        self.execution_engine = ExecutionEngine()

        self.scheduler = RebalanceScheduler(
            config.rebalance_frequency
        )
        self.market_calendar = MarketCalendar(
            "NSE"
        )

    def _price_map(
        self,
        current_date: date,
    ) -> dict[str, float]:
        daily_prices = (
            self.prices
            .filter(
                pl.col("date") == current_date
            )
            .select([
                "ticker",
                "adj_close",
            ])
        )

        return {
            row["ticker"]: row["adj_close"]
            for row in daily_prices.iter_rows(
                named=True
            )
        }

    def _score_data(
        self,
        current_date: date,
    ) -> pl.DataFrame:
        return (
            self.scores
            .filter(
                pl.col("date") == current_date
            )
        )

    def _current_positions(
        self,
        state: PortfolioState,
        price_map: dict[str, float],
    ) -> pl.DataFrame:
        return pl.DataFrame(
            {
                "ticker": pl.Series(
                    list(state.positions.keys()),
                    dtype=pl.String,
                ),
                "shares": pl.Series(
                    list(state.positions.values()),
                    dtype=pl.Float64,
                ),
                "price": pl.Series(
                    [
                        price_map[ticker]
                        for ticker in state.positions
                    ],
                    dtype=pl.Float64,
                ),
            }
        )

    def _create_pending_trades(
        self,
        state: PortfolioState,
        signal_date: date,
        execution_date: date,
    ) -> list[Trade]:
        signal_scores = self._score_data(
            signal_date
        )

        if signal_scores.is_empty():
            return []

        selected = self.strategy.select(
            signal_scores
        )

        if selected.is_empty():
            return []

        target = self.portfolio_builder.build(
            selected
        )

        execution_prices = self._price_map(
            execution_date
        )

        target = (
            target
            .with_columns(
                pl.col("weight")
                .alias("target_weight")
            )
            .with_columns(
                pl.col("ticker")
                .replace(execution_prices)
                .cast(pl.Float64)
                .alias("price")
            )
            .select([
                "ticker",
                "target_weight",
                "price",
            ])
        )

        if target["price"].null_count() > 0:
            raise ValueError(
                "Missing execution price for "
                "target portfolio"
            )

        current = self._current_positions(
            state=state,
            price_map=execution_prices,
        )

        return self.rebalancer.generate_trade_objects(
            current=current,
            target=target,
            cash=state.cash,
        )

    def run(self) -> BacktestResult:
        calendar_dates = self.market_calendar.trading_dates(
            start_date=self.config.start_date,
            end_date=self.config.end_date,
        )

        price_dates = set(
            self.prices
            .filter(
                (pl.col("date") >= self.config.start_date)
                & (
                    pl.col("date")
                    <= self.config.end_date
                )
            )
            .select("date")
            .unique()
            .get_column("date")
            .to_list()
        )

        trading_dates = [
            trading_date
            for trading_date in calendar_dates
            if trading_date in price_dates
        ]

        if not trading_dates:
            raise ValueError(
                "No trading dates available "
                "in backtest period"
            )

        rebalance_dates = set(
            self.scheduler.get_rebalance_dates(
                trading_dates
            )
        )

        state = PortfolioState(
            cash=self.config.initial_capital,
            positions={},
        )

        all_trades: list[Trade] = []
        executed_trades: list[ExecutedTrade] = []

        pending_trades: dict[
            date,
            list[Trade],
        ] = {}

        equity_records = []
        portfolio_records = []

        date_to_index = {
            trading_date: index
            for index, trading_date
            in enumerate(trading_dates)
        }

        for current_date in trading_dates:

            # -------------------------------------------------
            # 1. Execute trades scheduled for today
            # -------------------------------------------------
            if current_date in pending_trades:
                trades = pending_trades.pop(
                    current_date
                )

                try:
                    state = self.execution_engine.execute(
                        state=state,
                        trades=trades,
                    )

                except ValueError as e:
                    print("\n" + "=" * 70)
                    print("BACKTEST EXECUTION FAILURE")
                    print("=" * 70)

                    print(f"Execution date: {current_date}")
                    print(f"Cash available: ₹{state.cash:,.2f}")

                    print("\nPositions:")
                    for ticker, shares in state.positions.items():
                        print(
                            f"  {ticker}: "
                            f"{shares:.4f} shares"
                        )

                    print("\nPending trades:")

                    total_buys = 0.0
                    total_sells = 0.0

                    for trade in trades:
                        print(
                            f"  {trade.action:4s} "
                            f"{trade.ticker:15s} "
                            f"shares={trade.shares:.4f} "
                            f"price=₹{trade.price:.2f} "
                            f"value=₹{trade.value:,.2f}"
                        )

                        if trade.action == "BUY":
                            total_buys += trade.value

                        elif trade.action == "SELL":
                            total_sells += trade.value

                    print(
                        f"\nTotal BUY value:  "
                        f"₹{total_buys:,.2f}"
                    )

                    print(
                        f"Total SELL value: "
                        f"₹{total_sells:,.2f}"
                    )

                    print(
                        f"Net required cash: "
                        f"₹{total_buys - total_sells:,.2f}"
                    )

                    print("\nOriginal error:")
                    print(e)

                    print("=" * 70)

                    raise

                all_trades.extend(trades)
                executed_trades.extend(
                ExecutedTrade(
                        date=current_date,
                        trade=trade,
                    )
                    for trade in trades
                )

            # -------------------------------------------------
            # 2. Generate signal only on rebalance dates
            # -------------------------------------------------
            if current_date in rebalance_dates:

                execution_index = (
                    date_to_index[current_date]
                    + self.config.execution_delay
                )

                if execution_index < len(
                    trading_dates
                ):
                    execution_date = (
                        trading_dates[
                            execution_index
                        ]
                    )

                    trades = (
                        self._create_pending_trades(
                            state=state,
                            signal_date=current_date,
                            execution_date=execution_date,
                        )
                    )

                    if trades:
                        pending_trades.setdefault(
                            execution_date,
                            [],
                        ).extend(trades)

            # -------------------------------------------------
            # 3. Value portfolio at today's prices
            # -------------------------------------------------
            price_map = self._price_map(current_date)
            market_value = state.market_value(price_map)
            equity = state.cash + market_value

            equity_records.append(
                {
                    "date": current_date,
                    "cash": state.cash,
                    "market_value": market_value,
                    "equity": equity,
                }
            )

            for ticker, shares in state.positions.items():
                price = price_map[ticker]
                position_market_value = shares * price
                weight = position_market_value / equity

                portfolio_records.append(
                    {
                        "date": current_date,
                        "ticker": ticker,
                        "shares": shares,
                        "price": price,
                        "market_value": position_market_value,
                        "portfolio_equity": equity,
                        "weight": weight,
                    }
                )

        equity_curve = pl.DataFrame(
            equity_records
        )


        portfolio_history = pl.DataFrame(
        portfolio_records,
        schema={
            "date": pl.Date,
            "ticker": pl.String,
            "shares": pl.Float64,
            "price": pl.Float64,
            "market_value": pl.Float64,
            "portfolio_equity": pl.Float64,
            "weight": pl.Float64,
        },
    )

        return BacktestResult(
            equity_curve=equity_curve,
            trades=all_trades,
            final_state=state,
            executed_trades=executed_trades,
            portfolio_history=portfolio_history,
        )