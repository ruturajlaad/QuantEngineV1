import polars as pl

from backtest.benchmark_loader import load_nifty50
from backtest.analytics import PerformanceAnalyzer
from backtest.config import BacktestConfig
from backtest.engine import BacktestEngine

from config.settings import (
    MOMENTUM_FILE,
    RISK_FILE,
    TREND_FILE,
)

from factors.assembler import FactorAssembler
from factors.default_scoring import DEFAULT_SCORE_CONFIG
from factors.normalizer import FactorNormalizer
from factors.scorer import CompositeFactorScorer

from portfolio.equal_weight import EqualWeightPortfolio
from strategy.top_n import TopNStrategy


def load_factors() -> pl.DataFrame:
    """
    Load and assemble all factor datasets.
    """

    print("Loading factor datasets...")

    momentum = pl.read_parquet(MOMENTUM_FILE)
    risk = pl.read_parquet(RISK_FILE)
    trend = pl.read_parquet(TREND_FILE)

    print(f"Momentum: {momentum.shape}")
    print(f"Risk:     {risk.shape}")
    print(f"Trend:    {trend.shape}")

    print("Assembling factors...")

    return FactorAssembler.combine(
        momentum,
        risk,
        trend,
    )


def normalize_factors(
    df: pl.DataFrame,
    factor_weights: dict[str, float],
) -> pl.DataFrame:
    """
    Normalize configured factors using cross-sectional
    percentile ranking.
    """

    result = df

    for factor_column in factor_weights:

        if factor_column not in DEFAULT_SCORE_CONFIG:
            raise ValueError(
                f"Unknown factor: {factor_column}"
            )

        direction = DEFAULT_SCORE_CONFIG[
            factor_column
        ]["direction"]

        print(
            f"Normalizing {factor_column} "
            f"({direction})..."
        )

        result = FactorNormalizer.percentile_rank(
            result,
            factor_column=factor_column,
            direction=direction,
        )

    return result


def apply_required_factor_eligibility(
    df: pl.DataFrame,
    required_factors: list[str],
) -> pl.DataFrame:
    """
    Make rows ineligible when any required factor
    is unavailable.

    The composite scorer itself remains generic and may
    calculate a score from whatever factors are available.

    This function applies the separate portfolio eligibility
    rule defined by the backtest configuration.
    """

    if not required_factors:
        return df

    required_score_columns = [
        f"{factor}_score"
        for factor in required_factors
    ]

    missing = (
        set(required_score_columns)
        - set(df.columns)
    )

    if missing:
        raise ValueError(
            f"Missing normalized required factor scores: "
            f"{missing}"
        )

    eligibility_condition = pl.all_horizontal(
        [
            pl.col(column).is_not_null()
            for column in required_score_columns
        ]
    )

    return df.with_columns(
        pl.when(eligibility_condition)
        .then(pl.col("composite_score"))
        .otherwise(None)
        .alias("composite_score")
    )


def build_scores(
    factor_weights: dict[str, float],
    required_factors: list[str],
) -> pl.DataFrame:
    """
    Build composite factor scores from configured factors.
    """

    factors = load_factors()

    print(
        f"\nAssembled factor rows: "
        f"{factors.height:,}"
    )

    factors = normalize_factors(
        factors,
        factor_weights=factor_weights,
    )

    scorer = CompositeFactorScorer(
        weights=factor_weights
    )

    factors = scorer.calculate(
        factors
    )

    factors = apply_required_factor_eligibility(
        factors,
        required_factors=required_factors,
    )

    scores = (
        factors
        .select(
            [
                "date",
                "ticker",
                "composite_score",
            ]
        )
    )

    print(
        f"Final score rows: "
        f"{scores.height:,}"
    )

    print(
        f"Score date range: "
        f"{scores['date'].min()} "
        f"-> "
        f"{scores['date'].max()}"
    )

    return scores


def load_prices() -> pl.DataFrame:
    """
    Load processed price data.
    """

    print("\nLoading price data...")

    prices = pl.read_parquet(
        "data/processed/prices.parquet"
    )

    print(
        f"Prices: {prices.shape}"
    )

    print(
        f"Price date range: "
        f"{prices['date'].min()} "
        f"-> "
        f"{prices['date'].max()}"
    )

    return prices


def run_backtest(
    prices: pl.DataFrame,
    scores: pl.DataFrame,
    factor_weights: dict[str, float],
    required_factors: list[str],
) -> None:
    """
    Run the backtest and display portfolio,
    benchmark, and relative performance analytics.
    """

    start_date = scores["date"].min()
    end_date = scores["date"].max()

    config = BacktestConfig(
        start_date=start_date,
        end_date=end_date,
        initial_capital=1_000_000.0,
        top_n=20,
        rebalance_frequency="monthly",
        execution_delay=1,
        factor_weights=factor_weights,
        required_factors=required_factors,
    )

    strategy = TopNStrategy(
        n=config.top_n
    )

    portfolio_builder = EqualWeightPortfolio()

    print("\n" + "=" * 60)
    print("STARTING BACKTEST")
    print("=" * 60)

    print(
        f"Period:            "
        f"{config.start_date} -> {config.end_date}"
    )

    print(
        f"Initial capital:   "
        f"₹{config.initial_capital:,.2f}"
    )

    print(
        f"Portfolio size:    "
        f"Top {config.top_n}"
    )

    print(
        f"Rebalance:         "
        f"{config.rebalance_frequency}"
    )

    print(
        f"Execution delay:   "
        f"{config.execution_delay} trading day"
    )

    print(
        "Factor weights:    "
        f"{config.factor_weights}"
    )

    print(
        "Required factors:  "
        f"{config.required_factors}"
    )

    engine = BacktestEngine(
        config=config,
        prices=prices,
        scores=scores,
        strategy=strategy,
        portfolio_builder=portfolio_builder,
    )

    result = engine.run()

    # ----------------------------------------------------------
    # BENCHMARK
    # ----------------------------------------------------------

    benchmark = load_nifty50()

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    # ----------------------------------------------------------
    # PORTFOLIO ANALYTICS
    # ----------------------------------------------------------

    metrics = analyzer.summary()

    # ----------------------------------------------------------
    # BENCHMARK ANALYTICS
    # ----------------------------------------------------------

    benchmark_metrics = (
        analyzer.benchmark_summary()
    )

    # ----------------------------------------------------------
    # STRATEGY VS BENCHMARK
    # ----------------------------------------------------------

    excess_total_return = (
        analyzer.excess_total_return()
    )

    excess_cagr = (
        analyzer.excess_cagr()
    )

    # ----------------------------------------------------------
    # PORTFOLIO PERFORMANCE
    # ----------------------------------------------------------

    print("\n" + "=" * 60)
    print("PORTFOLIO PERFORMANCE")
    print("=" * 60)

    print(
        f"Total return:          "
        f"{metrics['total_return']:.2%}"
    )

    print(
        f"CAGR:                  "
        f"{metrics['cagr']:.2%}"
    )

    print(
        f"Annualized volatility: "
        f"{metrics['annualized_volatility']:.2%}"
    )

    print(
        f"Sharpe ratio:          "
        f"{metrics['sharpe_ratio']:.4f}"
    )

    print(
        f"Maximum drawdown:      "
        f"{metrics['maximum_drawdown']:.2%}"
    )

    print(
        f"Calmar ratio:          "
        f"{metrics['calmar_ratio']:.4f}"
    )

    print(
        f"Best day:              "
        f"{metrics['best_day']:.2%}"
    )

    print(
        f"Worst day:             "
        f"{metrics['worst_day']:.2%}"
    )

    # ----------------------------------------------------------
    # BENCHMARK PERFORMANCE
    # ----------------------------------------------------------

    print("\n" + "=" * 60)
    print("BENCHMARK PERFORMANCE — NIFTY 50")
    print("=" * 60)

    print(
        f"Total return:          "
        f"{benchmark_metrics['total_return']:.2%}"
    )

    print(
        f"CAGR:                  "
        f"{benchmark_metrics['cagr']:.2%}"
    )

    print(
        f"Annualized volatility: "
        f"{benchmark_metrics['annualized_volatility']:.2%}"
    )

    print(
        f"Sharpe ratio:          "
        f"{benchmark_metrics['sharpe_ratio']:.4f}"
    )

    print(
        f"Maximum drawdown:      "
        f"{benchmark_metrics['maximum_drawdown']:.2%}"
    )

    print(
        f"Calmar ratio:          "
        f"{benchmark_metrics['calmar_ratio']:.4f}"
    )

    # ----------------------------------------------------------
    # STRATEGY VS BENCHMARK
    # ----------------------------------------------------------

    print("\n" + "=" * 60)
    print("STRATEGY VS BENCHMARK")
    print("=" * 60)

    print(
        f"Strategy total return: "
        f"{metrics['total_return']:.2%}"
    )

    print(
        f"Benchmark total return:"
        f" {benchmark_metrics['total_return']:.2%}"
    )

    print(
        f"Excess total return:   "
        f"{excess_total_return:+.2%}"
    )

    print(
        f"Strategy CAGR:         "
        f"{metrics['cagr']:.2%}"
    )

    print(
        f"Benchmark CAGR:        "
        f"{benchmark_metrics['cagr']:.2%}"
    )

    print(
        f"Excess CAGR:           "
        f"{excess_cagr:+.2%}"
    )

    # ----------------------------------------------------------
    # BACKTEST SUMMARY
    # ----------------------------------------------------------

    print("\n" + "=" * 60)
    print("BACKTEST COMPLETE")
    print("=" * 60)

    print(
        f"\nFinal equity: "
        f"₹{result.final_equity():,.2f}"
    )

    print(
        f"Final cash: "
        f"₹{result.final_state.cash:,.2f}"
    )

    print(
        f"Total trades: "
        f"{len(result.trades)}"
    )

    print(
        f"Equity curve rows: "
        f"{result.equity_curve.height:,}"
    )

    print("\nFinal positions:")

    for ticker, shares in sorted(
        result.final_state.positions.items()
    ):
        print(
            f"  {ticker}: "
            f"{shares:.4f} shares"
        )

    print("\nFirst 10 equity observations:")

    print(
        result.equity_curve.head(10)
    )

    print("\nLast 10 equity observations:")

    print(
        result.equity_curve.tail(10)
    )


def main():

    factor_weights = {
        "momentum_12_1": 0.50,
        "volatility_252": 0.30,
        "price_to_sma_200": 0.20,
    }

    required_factors = [
        "momentum_12_1",
    ]

    scores = build_scores(
        factor_weights=factor_weights,
        required_factors=required_factors,
    )

    prices = load_prices()

    run_backtest(
        prices=prices,
        scores=scores,
        factor_weights=factor_weights,
        required_factors=required_factors,
    )


if __name__ == "__main__":
    main()