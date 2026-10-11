import math

import polars as pl

from backtest.benchmark import Benchmark
from backtest.result import BacktestResult


class PerformanceAnalyzer:
    """
    Calculates performance statistics from a backtest result.

    Supports:
    - Portfolio performance analytics
    - Optional benchmark comparison
    """

    def __init__(
        self,
        result: BacktestResult,
        benchmark: Benchmark | None = None,
    ):
        if not isinstance(result, BacktestResult):
            raise TypeError(
                "result must be a BacktestResult"
            )

        if result.equity_curve.is_empty():
            raise ValueError(
                "Backtest result equity curve cannot be empty"
            )

        required_columns = {
            "date",
            "equity",
        }

        missing = (
            required_columns
            - set(result.equity_curve.columns)
        )

        if missing:
            raise ValueError(
                f"Equity curve is missing required columns: "
                f"{missing}"
            )

        if benchmark is not None and not isinstance(
            benchmark,
            Benchmark,
        ):
            raise TypeError(
                "benchmark must be a Benchmark"
            )

        self.result = result
        self.benchmark = benchmark

        self.equity_curve = (
            result.equity_curve
            .sort("date")
        )

    # ==========================================================
    # PORTFOLIO RETURNS
    # ==========================================================

    def total_return(self) -> float:
        """
        Calculates total portfolio return.
        """

        initial_equity = self.equity_curve["equity"][0]
        final_equity = self.equity_curve["equity"][-1]

        if initial_equity <= 0:
            raise ValueError(
                "Initial equity must be positive"
            )

        return (
            final_equity / initial_equity
        ) - 1.0

    def cagr(self) -> float:
        """
        Calculates compound annual growth rate.
        """

        initial_equity = self.equity_curve["equity"][0]
        final_equity = self.equity_curve["equity"][-1]

        if initial_equity <= 0:
            raise ValueError(
                "Initial equity must be positive"
            )

        start_date = self.equity_curve["date"][0]
        end_date = self.equity_curve["date"][-1]

        days = (
            end_date - start_date
        ).days

        if days <= 0:
            raise ValueError(
                "Equity curve must span more than one day"
            )

        years = days / 365.25

        return (
            final_equity / initial_equity
        ) ** (1.0 / years) - 1.0

    def daily_returns(self) -> pl.DataFrame:
        """
        Calculates daily portfolio returns.
        """

        return (
            self.equity_curve
            .with_columns(
                (
                    pl.col("equity")
                    / pl.col("equity").shift(1)
                    - 1.0
                ).alias("daily_return")
            )
            .drop_nulls("daily_return")
            .select(
                [
                    "date",
                    "daily_return",
                ]
            )
        )

    def normalized_equity_curve(self) -> pl.DataFrame:
        """
        Return the portfolio equity curve normalized to 1.0
        at the beginning of the backtest.

        Returns:
            Polars DataFrame with:
                date
                normalized_equity
        """
        equity_curve = self.equity_curve.select([
            "date",
            "equity",
        ])

        initial_equity = equity_curve["equity"][0]

        if initial_equity <= 0:
            raise ValueError(
                "Initial equity must be positive"
            )

        return equity_curve.with_columns(
            (
                pl.col("equity") / initial_equity
            ).alias("normalized_equity")
        ).select([
            "date",
            "normalized_equity",
        ])

    # ==========================================================
    # BENCHMARK ALIGNMENT
    # ==========================================================

    def _aligned_benchmark(self) -> pl.DataFrame:
        """
        Return benchmark observations aligned to the
        actual backtest equity curve period.

        The benchmark dataset may contain observations
        before or after the backtest. Only observations
        inside the actual backtest period are retained.
        """

        if self.benchmark is None:
            raise ValueError(
                "Benchmark is not configured"
            )

        equity_dates = (
            self.equity_curve
            .select("date")
            .sort("date")
        )

        if equity_dates.is_empty():
            raise ValueError(
                "Equity curve cannot be empty"
            )

        start_date = equity_dates["date"][0]
        end_date = equity_dates["date"][-1]

        benchmark_data = (
            self.benchmark.data
            .filter(
                (pl.col("date") >= start_date)
                & (pl.col("date") <= end_date)
            )
            .sort("date")
        )

        if benchmark_data.is_empty():
            raise ValueError(
                "No benchmark data overlaps with equity curve"
            )

        return benchmark_data

    # ==========================================================
    # BENCHMARK RETURNS
    # ==========================================================

    def benchmark_total_return(self) -> float:
        """
        Calculates benchmark price return over the
        actual backtest period.

        This uses the first and last benchmark observations
        within the actual equity curve period.

        Note:
            This is benchmark price return, not total
            shareholder return. Dividends are not included
            in a standard index price series.
        """

        benchmark_data = self._aligned_benchmark()

        start_value = benchmark_data["value"][0]
        end_value = benchmark_data["value"][-1]

        if start_value <= 0:
            raise ValueError(
                "Benchmark start value must be positive"
            )

        return (
            end_value / start_value
        ) - 1.0

    def benchmark_cagr(self) -> float:
        """
        Calculates benchmark CAGR over the actual
        backtest period.
        """

        benchmark_data = self._aligned_benchmark()

        start_value = benchmark_data["value"][0]
        end_value = benchmark_data["value"][-1]

        if start_value <= 0:
            raise ValueError(
                "Benchmark start value must be positive"
            )

        start_date = benchmark_data["date"][0]
        end_date = benchmark_data["date"][-1]

        days = (
            end_date - start_date
        ).days

        if days <= 0:
            raise ValueError(
                "Benchmark period must span more than one day"
            )

        years = days / 365.25

        return (
            end_value / start_value
        ) ** (1.0 / years) - 1.0

    def benchmark_returns(self) -> pl.DataFrame:
        """
        Calculates daily benchmark returns aligned
        with the portfolio equity curve dates.

        The benchmark is first restricted to the actual
        backtest period before returns are calculated.
        """

        benchmark_data = self._aligned_benchmark()

        benchmark_returns = (
            benchmark_data
            .sort("date")
            .with_columns(
                (
                    pl.col("value")
                    / pl.col("value").shift(1)
                    - 1.0
                ).alias("benchmark_return")
            )
            .drop_nulls("benchmark_return")
        )

        equity_dates = (
            self.equity_curve
            .select("date")
        )

        return (
            benchmark_returns
            .select(
                [
                    "date",
                    "benchmark_return",
                ]
            )
            .join(
                equity_dates,
                on="date",
                how="inner",
            )
            .sort("date")
        )

    # ==========================================================
    # PORTFOLIO RISK
    # ==========================================================

    def annualized_volatility(self) -> float:
        """
        Calculates annualized volatility from daily returns.
        """

        returns = self.daily_returns()

        if returns.height < 2:
            raise ValueError(
                "At least two daily returns are required"
            )

        daily_std = returns["daily_return"].std()

        if daily_std is None:
            raise ValueError(
                "Unable to calculate daily return volatility"
            )

        return daily_std * math.sqrt(252)

    def sharpe_ratio(
        self,
        risk_free_rate: float = 0.0,
    ) -> float:
        """
        Calculates annualized Sharpe ratio.

        risk_free_rate is expressed as an annual rate.
        """

        returns = self.daily_returns()

        if returns.height < 2:
            raise ValueError(
                "At least two daily returns are required"
            )

        daily_mean = returns["daily_return"].mean()
        daily_std = returns["daily_return"].std()

        if daily_std is None:
            raise ValueError(
                "Unable to calculate daily return volatility"
            )

        if daily_std == 0:
            return 0.0

        daily_risk_free = (
            (1.0 + risk_free_rate)
            ** (1.0 / 252.0)
            - 1.0
        )

        excess_daily_return = (
            daily_mean
            - daily_risk_free
        )

        return (
            excess_daily_return
            / daily_std
        ) * math.sqrt(252)

    def drawdown_series(self) -> pl.DataFrame:
        """
        Calculates portfolio drawdown from its running peak.
        """

        return (
            self.equity_curve
            .with_columns(
                pl.col("equity")
                .cum_max()
                .alias("running_peak")
            )
            .with_columns(
                (
                    pl.col("equity")
                    / pl.col("running_peak")
                    - 1.0
                ).alias("drawdown")
            )
            .select(
                [
                    "date",
                    "drawdown",
                ]
            )
        )

    def maximum_drawdown(self) -> float:
        """
        Calculates maximum portfolio drawdown.
        """

        drawdowns = self.drawdown_series()

        return drawdowns["drawdown"].min()

    def calmar_ratio(self) -> float:
        """
        Calculates Calmar ratio as CAGR divided by
        absolute maximum drawdown.
        """

        max_drawdown = self.maximum_drawdown()

        if max_drawdown == 0:
            return 0.0

        return (
            self.cagr()
            / abs(max_drawdown)
        )

    # ==========================================================
    # BENCHMARK RISK
    # ==========================================================

    def benchmark_annualized_volatility(self) -> float:
        """
        Calculates annualized benchmark volatility
        from daily benchmark returns.
        """

        returns = self.benchmark_returns()

        if returns.height < 2:
            raise ValueError(
                "At least two benchmark returns are required"
            )

        daily_std = returns["benchmark_return"].std()

        if daily_std is None:
            raise ValueError(
                "Unable to calculate benchmark return volatility"
            )

        if daily_std == 0:
            return 0.0

        return daily_std * math.sqrt(252)

    def benchmark_sharpe_ratio(
        self,
        risk_free_rate: float = 0.0,
    ) -> float:
        """
        Calculates annualized benchmark Sharpe ratio.

        risk_free_rate is expressed as an annual rate.
        """

        returns = self.benchmark_returns()

        if returns.height < 2:
            raise ValueError(
                "At least two benchmark returns are required"
            )

        daily_returns = returns["benchmark_return"]

        daily_risk_free = (
            (1.0 + risk_free_rate)
            ** (1.0 / 252.0)
            - 1.0
        )

        excess_returns = (
            daily_returns
            - daily_risk_free
        )

        daily_std = excess_returns.std()

        if daily_std is None:
            raise ValueError(
                "Unable to calculate benchmark return volatility"
            )

        if daily_std == 0:
            return 0.0

        daily_mean = excess_returns.mean()

        return (
            daily_mean
            / daily_std
        ) * math.sqrt(252)

    def benchmark_drawdown_series(self) -> pl.DataFrame:
        """
        Calculates benchmark drawdown from its running peak.
        """

        benchmark_data = self._aligned_benchmark()

        return (
            benchmark_data
            .sort("date")
            .with_columns(
                pl.col("value")
                .cum_max()
                .alias("running_peak")
            )
            .with_columns(
                (
                    pl.col("value")
                    / pl.col("running_peak")
                    - 1.0
                ).alias("drawdown")
            )
            .select(
                [
                    "date",
                    "value",
                    "drawdown",
                ]
            )
        )

    def benchmark_maximum_drawdown(self) -> float:
        """
        Calculates maximum benchmark drawdown.
        """

        drawdowns = (
            self.benchmark_drawdown_series()
        )

        maximum_drawdown = (
            drawdowns["drawdown"].min()
        )

        if maximum_drawdown is None:
            raise ValueError(
                "Unable to calculate benchmark maximum drawdown"
            )

        return maximum_drawdown

    def benchmark_calmar_ratio(self) -> float:
        """
        Calculates benchmark Calmar ratio as CAGR
        divided by absolute maximum drawdown.
        """

        cagr = self.benchmark_cagr()
        maximum_drawdown = (
            self.benchmark_maximum_drawdown()
        )

        if maximum_drawdown == 0:
            return 0.0

        return (
            cagr
            / abs(maximum_drawdown)
        )

    # ==========================================================
    # STRATEGY VS BENCHMARK
    # ==========================================================

    def excess_total_return(self) -> float:
        """
        Calculates strategy total return minus
        benchmark total return.
        """

        return (
            self.total_return()
            - self.benchmark_total_return()
        )

    def excess_cagr(self) -> float:
        """
        Calculates strategy CAGR minus benchmark CAGR.
        """

        return (
            self.cagr()
            - self.benchmark_cagr()
        )

    # ==========================================================
    # DAILY EXTREMES
    # ==========================================================

    def best_day(self) -> float:
        """
        Returns the best daily portfolio return.
        """

        returns = self.daily_returns()

        return returns["daily_return"].max()

    def worst_day(self) -> float:
        """
        Returns the worst daily portfolio return.
        """

        returns = self.daily_returns()

        return returns["daily_return"].min()

    # ==========================================================
    # SUMMARY
    # ==========================================================

    def summary(self) -> dict[str, float]:
        """
        Returns a summary of portfolio performance metrics.
        """

        return {
            "total_return": self.total_return(),
            "cagr": self.cagr(),
            "annualized_volatility": (
                self.annualized_volatility()
            ),
            "sharpe_ratio": self.sharpe_ratio(),
            "maximum_drawdown": (
                self.maximum_drawdown()
            ),
            "calmar_ratio": self.calmar_ratio(),
            "best_day": self.best_day(),
            "worst_day": self.worst_day(),
        }

    def benchmark_summary(self) -> dict[str, float]:
        """
        Returns a summary of benchmark performance metrics.
        """

        if self.benchmark is None:
            raise ValueError(
                "Benchmark is not configured"
            )

        return {
            "total_return": (
                self.benchmark_total_return()
            ),
            "cagr": (
                self.benchmark_cagr()
            ),
            "annualized_volatility": (
                self.benchmark_annualized_volatility()
            ),
            "sharpe_ratio": (
                self.benchmark_sharpe_ratio()
            ),
            "maximum_drawdown": (
                self.benchmark_maximum_drawdown()
            ),
            "calmar_ratio": (
                self.benchmark_calmar_ratio()
            ),
        }