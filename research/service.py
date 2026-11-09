
from datetime import date

from backtest.analytics import PerformanceAnalyzer
from backtest.benchmark_loader import load_benchmark
from backtest.config import BacktestConfig
from backtest.engine import BacktestEngine

from portfolio.equal_weight import EqualWeightPortfolio
from research.datasets import ResearchDatasets
from run_backtest import build_scores, load_prices
from strategy.top_n import TopNStrategy


DEFAULT_FACTOR_WEIGHTS = {
    "momentum_12_1": 0.50,
    "volatility_252": 0.30,
    "price_to_sma_200": 0.20,
}

# Momentum remains an eligibility requirement in V1.
REQUIRED_FACTORS = ["momentum_12_1"]


def validate_factor_weights(
    factor_weights: dict[str, float],
) -> None:
    """Validate factor weights for the V1 research interface."""

    if not isinstance(factor_weights, dict) or not factor_weights:
        raise ValueError("Factor weights must be a non-empty dictionary.")

    if any(
        not isinstance(weight, (int, float)) or isinstance(weight, bool)
        or weight < 0
        for weight in factor_weights.values()
    ):
        raise ValueError("Factor weights must be non-negative numbers.")

    if not all(
        isinstance(name, str) and name.strip()
        for name in factor_weights
    ):
        raise ValueError("Factor names must be non-empty strings.")

    total = sum(factor_weights.values())

    if abs(total - 1.0) > 1e-6:
        raise ValueError(
            f"Factor weights must sum to 100%. Current total: {total:.2%}"
        )

    if factor_weights.get("momentum_12_1", 0) <= 0:
        raise ValueError(
            "Momentum must have a positive weight because it is "
            "required for portfolio eligibility in V1."
        )


def run_research_backtest(
    start_date: date,
    end_date: date,
    initial_capital: float = 1_000_000.0,
    top_n: int = 20,
    rebalance_frequency: str = "monthly",
    execution_delay: int = 1,
    factor_weights: dict[str, float] | None = None,
    benchmark_id: str = "nifty50",
) -> dict:
    """
    Execute a configurable Quant Engine V1 backtest.

    Returns the backtest result, performance analyzer,
    research datasets, and configuration.
    """

    if factor_weights is None:
        factor_weights = DEFAULT_FACTOR_WEIGHTS.copy()

    validate_factor_weights(factor_weights)

    if not isinstance(start_date, date) or not isinstance(end_date, date):
        raise TypeError("Backtest dates must be datetime.date objects.")

    if start_date >= end_date:
        raise ValueError("Start date must be before end date.")

    # Load historical data and construct factor scores.
    prices = load_prices()

    scores = build_scores(
        factor_weights=factor_weights,
        required_factors=REQUIRED_FACTORS,
    )

    # Validate requested period against available data.
    available_start = max(
        prices["date"].min(),
        scores["date"].min(),
    )
    available_end = min(
        prices["date"].max(),
        scores["date"].max(),
    )

    if start_date < available_start or end_date > available_end:
        raise ValueError(
            f"Requested period must be within available data: "
            f"{available_start} to {available_end}"
        )

    # Build backtest configuration.
    config = BacktestConfig(
        start_date=start_date,
        end_date=end_date,
        initial_capital=initial_capital,
        top_n=top_n,
        rebalance_frequency=rebalance_frequency,
        execution_delay=execution_delay,
        factor_weights=factor_weights,
        required_factors=REQUIRED_FACTORS,
        benchmark_id=benchmark_id,
    )

    strategy = TopNStrategy(n=config.top_n)
    portfolio_builder = EqualWeightPortfolio()

    # Execute backtest.
    engine = BacktestEngine(
        config=config,
        prices=prices,
        scores=scores,
        strategy=strategy,
        portfolio_builder=portfolio_builder,
    )

    result = engine.run()

    # Load the selected benchmark.
    benchmark = load_benchmark(config.benchmark_id)

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    datasets = ResearchDatasets(analyzer)

    return {
        "config": config,
        "result": result,
        "analyzer": analyzer,
        "datasets": datasets,
        "benchmark_id": config.benchmark_id,
        "benchmark_name": benchmark.name,
    }
