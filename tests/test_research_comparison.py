
from datetime import date, timedelta

import polars as pl
import pytest

from backtest.analytics import PerformanceAnalyzer
from backtest.benchmark import Benchmark
from backtest.result import BacktestResult

from research.comparison import (
    get_completed_strategies,
    build_strategy_leaderboard,
    build_strategy_equity_comparison,
)


def make_strategy(name, equity_values, benchmark_values, status="completed"):
    dates = [
        date(2024, 1, 1) + timedelta(days=i)
        for i in range(len(equity_values))
    ]

    equity_curve = pl.DataFrame({
        "date": dates,
        "equity": equity_values,
    })

    benchmark_data = pl.DataFrame({
        "date": dates,
        "value": benchmark_values,
    })

    benchmark = Benchmark(
        name="Test Benchmark",
        data=benchmark_data,
    )

    result = BacktestResult(
        equity_curve=equity_curve,
        trades=[],
        final_state=None,
    )

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    return {
        "id": name,
        "name": name,
        "status": status,
        "config": {},
        "last_run_config": {
            "start_date": dates[0],
            "end_date": dates[-1],
        },
        "output": {
            "result": result,
            "analyzer": analyzer,
            "benchmark_name": "Test Benchmark",
        },
        "error": None,
    }


def test_get_completed_strategies_excludes_incomplete():
    strategies = {
        "a": make_strategy("A", [100, 110, 120], [100, 105, 110]),
        "b": make_strategy(
            "B",
            [100, 110, 120],
            [100, 105, 110],
            status="draft",
        ),
    }

    completed = get_completed_strategies(strategies)

    assert list(completed.keys()) == ["a"]


def test_leaderboard_ranks_by_cagr():
    strategies = {
        "a": make_strategy("A", [100, 110, 120], [100, 105, 110]),
        "b": make_strategy("B", [100, 120, 150], [100, 105, 110]),
    }

    leaderboard = build_strategy_leaderboard(strategies)

    assert leaderboard.height == 2
    assert leaderboard["strategy"][0] == "B"
    assert leaderboard["cagr"][0] > leaderboard["cagr"][1]


def test_leaderboard_contains_required_metrics():
    strategies = {
        "a": make_strategy(
            "A",
            [100, 110, 120, 115],
            [100, 105, 110, 112],
        ),
    }

    leaderboard = build_strategy_leaderboard(strategies)

    expected = {
        "strategy_id",
        "strategy",
        "benchmark",
        "total_return",
        "cagr",
        "sharpe_ratio",
        "annualized_volatility",
        "maximum_drawdown",
        "calmar_ratio",
        "benchmark_cagr",
        "excess_cagr",
    }

    assert expected.issubset(set(leaderboard.columns))


def test_empty_leaderboard_without_completed_strategies():
    strategies = {
        "a": make_strategy(
            "A",
            [100, 110],
            [100, 105],
            status="draft",
        )
    }

    leaderboard = build_strategy_leaderboard(strategies)

    assert leaderboard.is_empty()


def test_equity_comparison_normalizes_strategies():
    strategies = {
        "a": make_strategy("A", [100, 110, 120], [100, 105, 110]),
        "b": make_strategy("B", [200, 220, 300], [100, 105, 110]),
    }

    comparison = build_strategy_equity_comparison(strategies)

    assert comparison.height == 3

    assert comparison["A"].to_list() == pytest.approx(
        [1.0, 1.1, 1.2]
    )

    assert comparison["B"].to_list() == pytest.approx(
        [1.0, 1.1, 1.5]
    )


def test_equity_comparison_uses_common_dates():
    strategy_a = make_strategy(
        "A",
        [100, 110, 120],
        [100, 105, 110],
    )

    strategy_b = make_strategy(
        "B",
        [200, 240, 300],
        [100, 105, 110],
    )

    # Remove the first date from Strategy B.
    strategy_b["output"]["result"].equity_curve = (
        strategy_b["output"]["result"].equity_curve
        .filter(pl.col("date") != date(2024, 1, 1))
    )

    strategies = {
        "a": strategy_a,
        "b": strategy_b,
    }

    comparison = build_strategy_equity_comparison(strategies)

    assert comparison.height == 2
    assert comparison["date"][0] == date(2024, 1, 2)


def test_equity_comparison_requires_two_strategies():
    strategies = {
        "a": make_strategy("A", [100, 110, 120], [100, 105, 110]),
    }

    comparison = build_strategy_equity_comparison(strategies)

    assert comparison.is_empty()


def test_equity_comparison_handles_duplicate_strategy_names():
    strategies = {
        "a": make_strategy(
            "Momentum",
            [100, 110, 120],
            [100, 105, 110],
        ),
        "b": make_strategy(
            "Momentum",
            [200, 220, 240],
            [100, 105, 110],
        ),
    }

    comparison = build_strategy_equity_comparison(strategies)

    assert "Momentum" in comparison.columns
    assert "Momentum (2)" in comparison.columns
