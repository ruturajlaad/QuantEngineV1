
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
        Return benchmark observations aligned to the actual
        backtest equity curve dates.

        Only dates present in both datasets are retained.
        At least two common observations are required.
        """

        if self.benchmark is None:
            raise ValueError(
                "Benchmark is not configured"
            )

        equity_dates = (
            self.equity_curve
            .select("date")
            .unique()
        )

        if equity_dates.is_empty():
            raise ValueError(
                "Equity curve cannot be empty"
            )

        benchmark_data = (
            self.benchmark.data
            .join(
                equity_dates,
                on="date",
                how="inner",
            )
            .sort("date")
        )

        if benchmark_data.is_empty():
            raise ValueError(
                "No benchmark data overlaps with equity curve"
            )

        if benchmark_data.height < 2:
            raise ValueError(
                "At least two common dates are required "
                "for benchmark comparison"
            )

        return benchmark_data


    def comparison_returns(self) -> pl.DataFrame:
        """
        Build strategy and benchmark comparison data using
        identical dates and return intervals.

        Both series are normalized to 1.0 at the first
        common observation.

        Returns:
            date
            strategy_equity
            benchmark_value
            normalized_strategy
            normalized_benchmark
            strategy_return
            benchmark_return
            calendar_days
        """

        if self.benchmark is None:
            raise ValueError("benchmark is not configured")

        strategy_data = (
            self.equity_curve
            .select([
                "date",
                pl.col("equity").alias("strategy_equity"),
            ])
        )

        benchmark_data = (
            self.benchmark.data
            .select([
                "date",
                pl.col("value").alias("benchmark_value"),
            ])
        )

        comparison = (
            strategy_data
            .join(
                benchmark_data,
                on="date",
                how="inner",
            )
            .sort("date")
        )

        if comparison.height < 2:
            raise ValueError(
                "At least two common dates are required "
                "for strategy and benchmark comparison"
            )

        strategy_start = comparison["strategy_equity"][0]
        benchmark_start = comparison["benchmark_value"][0]

        if strategy_start <= 0:
            raise ValueError(
                "Strategy equity must be positive "
                "on the first common date"
            )

        if benchmark_start <= 0:
            raise ValueError(
                "Benchmark value must be positive "
                "on the first common date"
            )

        comparison = comparison.with_columns([
            (
                pl.col("strategy_equity") / strategy_start
            ).alias("normalized_strategy"),

            (
                pl.col("benchmark_value") / benchmark_start
            ).alias("normalized_benchmark"),

            (
                pl.col("strategy_equity")
                / pl.col("strategy_equity").shift(1)
                - 1.0
            ).alias("strategy_return"),

            (
                pl.col("benchmark_value")
                / pl.col("benchmark_value").shift(1)
                - 1.0
            ).alias("benchmark_return"),

            (
                pl.col("date") - pl.col("date").shift(1)
            ).dt.total_days().alias("calendar_days"),
        ])

        return comparison

    def comparison_daily_returns(self) -> pl.DataFrame:
        """
        Calculate paired daily strategy and benchmark returns.

        A return is included only when benchmark values exist
        for both the current and immediately preceding
        strategy trading sessions.

        Missing benchmark observations are never forward-filled.
        """

        if self.benchmark is None:
            raise ValueError("benchmark is not configured")

        strategy_data = (
            self.equity_curve
            .select([
                "date",
                pl.col("equity").alias("strategy_equity"),
            ])
            .sort("date")
            .with_columns(
                pl.col("strategy_equity")
                .shift(1)
                .alias("previous_strategy_equity")
            )
        )

        benchmark_data = (
            self.benchmark.data
            .select([
                "date",
                pl.col("value").alias("benchmark_value"),
            ])
        )

        comparison = (
            strategy_data
            .join(
                benchmark_data,
                on="date",
                how="left",
            )
            .sort("date")
            .with_columns([
                pl.col("benchmark_value")
                .shift(1)
                .alias("previous_benchmark_value"),

                pl.col("date")
                .shift(1)
                .alias("previous_date"),
            ])
        )

        comparison = comparison.filter(
            pl.col("strategy_equity").is_not_null()
            & pl.col("previous_strategy_equity").is_not_null()
            & pl.col("benchmark_value").is_not_null()
            & pl.col("previous_benchmark_value").is_not_null()
        )

        comparison = comparison.with_columns([
            (
                pl.col("strategy_equity")
                / pl.col("previous_strategy_equity")
                - 1.0
            ).alias("strategy_return"),

            (
                pl.col("benchmark_value")
                / pl.col("previous_benchmark_value")
                - 1.0
            ).alias("benchmark_return"),

            (
                pl.col("date") - pl.col("previous_date")
            ).dt.total_days().alias("calendar_days"),
        ])

        return comparison.select([
            "date",
            "strategy_return",
            "benchmark_return",
            "calendar_days",
        ])
    def comparison_coverage(self) -> dict:
        """
        Report the coverage of paired strategy and benchmark returns.

        Coverage is calculated as:

            paired daily returns
            --------------------  * 100
            possible strategy returns

        Possible strategy returns = strategy observations - 1.
        """

        if self.benchmark is None:
            raise ValueError("benchmark is not configured")

        strategy_observations = self.equity_curve.height

        possible_returns = max(strategy_observations - 1, 0)

        paired_returns = self.comparison_daily_returns()

        paired_count = paired_returns.height

        if possible_returns == 0:
            coverage_pct = 0.0
        else:
            coverage_pct = (
                paired_count / possible_returns
            ) * 100.0

        if paired_count > 0:
            first_date = paired_returns["date"][0]
            last_date = paired_returns["date"][-1]
        else:
            first_date = None
            last_date = None

        return {
            "strategy_observations": strategy_observations,
            "possible_returns": possible_returns,
            "paired_returns": paired_count,
            "coverage_pct": coverage_pct,
            "first_date": first_date,
            "last_date": last_date,
        }
    def comparison_sharpe_ratio(
        self,
        risk_free_rate: float = 0.0,
    ) -> dict[str, float]:
        """
        Calculate comparable annualized Sharpe ratios
        using identical paired daily returns.

        Parameters
        ----------
        risk_free_rate : float
            Annual effective risk-free rate.
            Example: 0.06 represents 6%.

        Returns
        -------
        dict[str, float]
            Strategy and benchmark Sharpe ratios.
        """

        if self.benchmark is None:
            raise ValueError("benchmark is not configured")

        if not isinstance(risk_free_rate, (int, float)):
            raise TypeError("risk_free_rate must be numeric")

        if not math.isfinite(risk_free_rate):
            raise ValueError("risk_free_rate must be finite")

        if risk_free_rate <= -1.0:
            raise ValueError("risk_free_rate must be greater than -1")

        returns = self.comparison_daily_returns()

        if returns.height < 2:
            raise ValueError(
                "At least two paired daily returns are required"
            )

        daily_risk_free_rate = (
            (1 + risk_free_rate) ** (1 / 252)
        ) - 1

        strategy_returns = (
            returns["strategy_return"] - daily_risk_free_rate
        )

        benchmark_returns = (
            returns["benchmark_return"] - daily_risk_free_rate
        )

        strategy_std = strategy_returns.std()
        benchmark_std = benchmark_returns.std()

        if strategy_std is None or benchmark_std is None:
            raise ValueError(
                "Unable to calculate comparative Sharpe ratio"
            )

        if strategy_std == 0 or benchmark_std == 0:
            raise ValueError(
                "Sharpe ratio cannot be calculated with zero volatility"
            )

        annualization_factor = 252 ** 0.5

        return {
            "strategy": (
                strategy_returns.mean()
                / strategy_std
                * annualization_factor
            ),
            "benchmark": (
                benchmark_returns.mean()
                / benchmark_std
                * annualization_factor
            ),
        }
        
    def comparison_annualized_volatility(self) -> dict[str, float]:
        """
        Calculate annualized volatility for strategy and
        benchmark using identical paired daily returns.

        Uses sample standard deviation and 252 trading
        sessions per year.
        """

        returns = self.comparison_daily_returns()

        if returns.height < 2:
            raise ValueError(
                "At least two paired daily returns are required"
            )

        strategy_std = (
            returns["strategy_return"].std()
        )

        benchmark_std = (
            returns["benchmark_return"].std()
        )

        if strategy_std is None or benchmark_std is None:
            raise ValueError(
                "Unable to calculate comparative volatility"
            )

        annualization_factor = 252 ** 0.5

        return {
            "strategy": strategy_std * annualization_factor,
            "benchmark": benchmark_std * annualization_factor,
        }
    
    def comparison_drawdown_series(self) -> pl.DataFrame:
        """
        Calculate strategy and benchmark drawdowns
        over the same common comparison period.

        Both drawdown series start from the first
        common strategy-benchmark observation.
        """

        comparison = self.comparison_returns()

        return (
            comparison
            .with_columns([
                pl.col("strategy_equity")
                .cum_max()
                .alias("strategy_running_peak"),

                pl.col("benchmark_value")
                .cum_max()
                .alias("benchmark_running_peak"),
            ])
            .with_columns([
                (
                    pl.col("strategy_equity")
                    / pl.col("strategy_running_peak")
                    - 1.0
                ).alias("strategy_drawdown"),

                (
                    pl.col("benchmark_value")
                    / pl.col("benchmark_running_peak")
                    - 1.0
                ).alias("benchmark_drawdown"),
            ])
            .select([
                "date",
                "strategy_drawdown",
                "benchmark_drawdown",
            ])
        )


    def comparison_maximum_drawdown(self) -> dict[str, float]:
        """
        Return maximum drawdown for strategy and benchmark
        over the same comparison period.
        """

        drawdowns = self.comparison_drawdown_series()

        strategy_mdd = drawdowns["strategy_drawdown"].min()
        benchmark_mdd = drawdowns["benchmark_drawdown"].min()

        if strategy_mdd is None or benchmark_mdd is None:
            raise ValueError(
                "Unable to calculate comparative maximum drawdown"
            )

        return {
            "strategy": strategy_mdd,
            "benchmark": benchmark_mdd,
        }

    def excess_maximum_drawdown(self) -> float:
        """
        Calculate strategy maximum drawdown minus
        benchmark maximum drawdown.

        Negative values mean the strategy experienced
        a deeper drawdown than the benchmark.
        Positive values mean the strategy experienced
        a smaller drawdown.
        """

        drawdowns = self.comparison_maximum_drawdown()

        return (
            drawdowns["strategy"]
            - drawdowns["benchmark"]
        )

    def comparison_calmar_ratio(self) -> dict[str, float]:
        """
        Calculate Calmar ratios for strategy and benchmark
        over the same comparison period.
        """

        cagr = {
            "strategy": self.comparison_cagr("strategy"),
            "benchmark": self.comparison_cagr("benchmark"),
        }

        drawdowns = self.comparison_maximum_drawdown()

        strategy_mdd = abs(drawdowns["strategy"])
        benchmark_mdd = abs(drawdowns["benchmark"])

        return {
            "strategy": (
                cagr["strategy"] / strategy_mdd
                if strategy_mdd != 0
                else 0.0
            ),
            "benchmark": (
                cagr["benchmark"] / benchmark_mdd
                if benchmark_mdd != 0
                else 0.0
            ),
        }

    

    def comparison_total_return(self, series: str) -> float:
        """
        Calculate total return over the common strategy
        and benchmark comparison period.
        """

        comparison = self.comparison_returns()

        if series == "strategy":
            column = "strategy_equity"
        elif series == "benchmark":
            column = "benchmark_value"
        else:
            raise ValueError(
                "series must be 'strategy' or 'benchmark'"
            )

        start_value = comparison[column][0]
        end_value = comparison[column][-1]

        if start_value <= 0:
            raise ValueError(
                f"{series} start value must be positive"
            )

        return (end_value / start_value) - 1.0

    def comparison_cagr(self, series: str) -> float:
        """
        Calculate CAGR over the common comparison period.
        """

        comparison = self.comparison_returns()

        if series == "strategy":
            column = "strategy_equity"
        elif series == "benchmark":
            column = "benchmark_value"
        else:
            raise ValueError(
                "series must be 'strategy' or 'benchmark'"
            )

        start_value = comparison[column][0]
        end_value = comparison[column][-1]

        if start_value <= 0:
            raise ValueError(
                f"{series} start value must be positive"
            )

        start_date = comparison["date"][0]
        end_date = comparison["date"][-1]

        days = (end_date - start_date).days

        if days <= 0:
            raise ValueError(
                "Comparison period must span more than one day"
            )

        years = days / 365.25

        return (end_value / start_value) ** (1.0 / years) - 1.0


    # ==========================================================
    # BENCHMARK RETURNS
    # ==========================================================

    def benchmark_total_return(self) -> float:
        """
        Calculates benchmark price return over the
        common backtest period.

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
        Calculates benchmark CAGR over the common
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
        Calculates benchmark returns aligned
        with the portfolio equity curve dates.

        Benchmark returns are calculated from the
        available benchmark observations.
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
        Strategy total return minus benchmark total return
        over the same comparison period.
        """

        return (
            self.comparison_total_return("strategy")
            - self.comparison_total_return("benchmark")
        )

    def excess_cagr(self) -> float:
        """
        Strategy CAGR minus benchmark CAGR
        over the same comparison period.
        """

        return (
            self.comparison_cagr("strategy")
            - self.comparison_cagr("benchmark")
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
