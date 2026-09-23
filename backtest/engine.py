import polars as pl

from backtest.config import BacktestConfig
from backtest.execution import ExecutionEngine
from backtest.portfolio_state import PortfolioState
from backtest.result import BacktestResult
from portfolio.rebalancer import PortfolioRebalancer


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

    def _price_map(self, current_date):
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

    def _score_data(self, current_date):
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
        

    def _execute_rebalance(
        self,
        state: PortfolioState,
        signal_date,
        execution_date,
    ):
        signal_scores = self._score_data(signal_date)

        if signal_scores.is_empty():
            raise ValueError(
                f"No scores available for signal date "
                f"{signal_date}"
            )

        selected = self.strategy.select(
            signal_scores
        )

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
            state,
            execution_prices,
        )

        trades = self.rebalancer.generate_trade_objects(
            current=current,
            target=target,
            cash=state.cash,
        )

        new_state = self.execution_engine.execute(
            state,
            trades,
        )

        return new_state, trades

    def run(self) -> BacktestResult:
        trading_dates = (
            self.prices
            .filter(
                (pl.col("date") >= self.config.start_date)
                & (pl.col("date") <= self.config.end_date)
            )
            .select("date")
            .unique()
            .sort("date")
            .get_column("date")
            .to_list()
        )  

        if not trading_dates:
            raise ValueError("No trading dates available in backtest period")

        state = PortfolioState(
            cash=self.config.initial_capital,
            positions={},
        )

        all_trades: list[Trade] = []
        pending_trades: dict[date, list[Trade]] = {}

        equity_records = []

        for current_date in trading_dates:

        # ---------------------------------------------------------
        # 1. Execute trades scheduled for today
        # ---------------------------------------------------------
            if current_date in pending_trades:
                trades = pending_trades.pop(current_date)

                state = self.execution_engine.execute(
                    state=state,
                    trades=trades,
                )

                all_trades.extend(trades)

            # ---------------------------------------------------------
            # 2. Generate today's signal
            # ---------------------------------------------------------
            score_data = self._score_data(current_date)

            if not score_data.is_empty():

                selected = self.strategy.select(score_data)

                if not selected.is_empty():

                    target = self.portfolio_builder.build(selected)

                    execution_index = (
                        trading_dates.index(current_date)
                        + self.config.execution_delay
                    )

                    if execution_index < len(trading_dates):
                        execution_date = trading_dates[execution_index]

                        execution_prices = self._price_map(
                            execution_date
                        )

                        target = target.with_columns(
                            pl.col("weight").alias("target_weight")
                        )

                        target = target.with_columns(
                            pl.col("ticker")
                            .replace(execution_prices)
                            .cast(pl.Float64)
                            .alias("price")
                        )

                        target = target.filter(
                            pl.col("price").is_not_null()
                        )

                        current = self._current_positions(
                            state=state,
                            price_map=execution_prices,
                        )

                        trades = self.rebalancer.generate_trade_objects(
                            current=current,
                            target=target,
                            cash=state.cash,
                        )

                        pending_trades.setdefault(
                            execution_date,
                            []
                        ).extend(trades)

            # ---------------------------------------------------------
            # 3. Value portfolio at today's prices
            # ---------------------------------------------------------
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

        equity_curve = pl.DataFrame(equity_records)

        return BacktestResult(
            equity_curve=equity_curve,
            trades=all_trades,
            final_state=state,
        )