import polars as pl

from backtest.analytics import PerformanceAnalyzer


class ResearchDatasets:
    """
    Build chart-ready datasets from backtest analytics.
    """

    def __init__(
        self,
        analyzer: PerformanceAnalyzer,
    ):
        if not isinstance(analyzer, PerformanceAnalyzer):
            raise TypeError(
                "analyzer must be a PerformanceAnalyzer"
            )

        self.analyzer = analyzer

    def normalized_equity_curve(self) -> pl.DataFrame:
        """
        Return strategy equity normalized to 1.0
        at the beginning of the backtest.
        """

        return self.analyzer.normalized_equity_curve()

    def strategy_vs_benchmark(self) -> pl.DataFrame:
        """
        Return normalized strategy and benchmark
        equity curves aligned by date.

        Both series start from 1.0.
        """

        strategy = (
            self.analyzer
            .normalized_equity_curve()
            .rename({
                "normalized_equity": "strategy"
            })
        )

        benchmark_returns = self.analyzer.benchmark_returns()

        if benchmark_returns.is_empty():
            raise ValueError(
                "Benchmark data is required"
            )

        benchmark = (
            benchmark_returns
            .sort("date")
            .with_columns(
                (
                    (pl.col("benchmark_return") + 1.0)
                    .cum_prod()
                ).alias("benchmark")
            )
            .select([
                "date",
                "benchmark",
            ])
        )

        return (
            strategy
            .join(
                benchmark,
                on="date",
                how="inner",
            )
            .sort("date")
            .select([
                "date",
                "strategy",
                "benchmark",
            ])
        )
    def drawdown_series(self) -> pl.DataFrame:
        """
        Return the portfolio drawdown series
        in a chart-ready format.
        """

        return (
            self.analyzer
            .drawdown_series()
            .select([
                "date",
                "drawdown",
            ])
            .sort("date")
        )

    def monthly_returns(self) -> pl.DataFrame:
        """
        Calculates compounded monthly portfolio returns.

        Returns:
            Polars DataFrame with:
                date
                year
                month
                monthly_return
        """

        equity = (
            self.analyzer.equity_curve
            .select(["date", "equity"])
            .sort("date")
        )

        initial_equity = equity["equity"][0]

        if initial_equity <= 0:
            raise ValueError(
                "Initial equity must be positive"
            )

        month_end_equity = (
            equity
            .with_columns(
                pl.col("date").dt.year().alias("year"),
                pl.col("date").dt.month().alias("month"),
            )
            .group_by(["year", "month"])
            .agg(
                pl.col("date").max().alias("date"),
                pl.col("equity").last().alias("month_end_equity"),
            )
            .sort(["year", "month"])
        )

        return (
            month_end_equity
            .with_columns(
                pl.col("month_end_equity")
                .shift(1)
                .alias("previous_month_end_equity")
            )
            .with_columns(
                pl.when(pl.col("previous_month_end_equity").is_null())
                .then(
                    pl.col("month_end_equity")
                    / initial_equity
                    - 1.0
                )
                .otherwise(
                    pl.col("month_end_equity")
                    / pl.col("previous_month_end_equity")
                    - 1.0
                )
                .alias("monthly_return")
            )
            .select([
                "date",
                "year",
                "month",
                "monthly_return",
            ])
        )

    def portfolio_history(self) -> pl.DataFrame:
        if self.analyzer.result.portfolio_history is None:
            raise ValueError("Portfolio history is required")

        return (
            self.analyzer.result.portfolio_history
            .select([
                "date",
                "ticker",
                "shares",
                "price",
                "market_value",
                "portfolio_equity",
                "weight",
            ])
            .sort(["date", "ticker"])
        )

    def portfolio_exposure(self) -> pl.DataFrame:
        history = self.portfolio_history()

        return (
            history
            .select([
                "date",
                "ticker",
                "weight",
            ])
            .sort(["date", "ticker"])
        )


    def top_holdings(self, n: int = 5) -> pl.DataFrame:
        if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
            raise ValueError("n must be a positive integer")

        exposure = self.portfolio_exposure()

        return (
            exposure
            .with_columns(
                pl.col("weight")
                .rank(
                    method="ordinal",
                    descending=True,
                )
                .over("date")
                .alias("rank")
            )
            .filter(pl.col("rank") <= n)
            .sort(["date", "rank", "ticker"])
        )

    def concentration(self) -> pl.DataFrame:
        exposure = self.portfolio_exposure()

        return (
            exposure
            .group_by("date")
            .agg(
                pl.col("weight")
                .pow(2)
                .sum()
                .alias("hhi")
            )
            .sort("date")
        )   