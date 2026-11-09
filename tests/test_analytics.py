
from datetime import date

import polars as pl
import pytest

from backtest.analytics import PerformanceAnalyzer
from backtest.benchmark import Benchmark
from backtest.result import BacktestResult


# ==========================================================
# TEST HELPERS
# ==========================================================

def make_result(
    equities: list[float],
) -> BacktestResult:

    dates = [
        date(2025, 1, index + 1)
        for index in range(len(equities))
    ]

    return make_result_with_dates(dates, equities)


def make_result_with_dates(
    dates: list[date],
    equities: list[float],
) -> BacktestResult:

    equity_curve = pl.DataFrame({
        "date": dates,
        "cash": equities,
        "market_value": [0.0] * len(equities),
        "equity": equities,
    })

    return BacktestResult(
        equity_curve=equity_curve,
        trades=[],
        final_state=None,
    )


def make_benchmark(
    dates: list[date],
    values: list[float],
) -> Benchmark:

    data = pl.DataFrame({
        "date": dates,
        "value": values,
    })

    return Benchmark(
        name="Test Benchmark",
        data=data,
    )


# ==========================================================
# PORTFOLIO ANALYTICS TESTS
# ==========================================================

def test_total_return():

    result = make_result([
        100.0,
        110.0,
        120.0,
    ])

    analyzer = PerformanceAnalyzer(result)

    assert abs(
        analyzer.total_return() - 0.20
    ) < 1e-12


def test_daily_returns():

    result = make_result([
        100.0,
        110.0,
        121.0,
    ])

    analyzer = PerformanceAnalyzer(result)

    returns = analyzer.daily_returns()

    assert returns.height == 2

    assert abs(
        returns["daily_return"][0] - 0.10
    ) < 1e-12

    assert abs(
        returns["daily_return"][1] - 0.10
    ) < 1e-12


def test_maximum_drawdown():

    result = make_result([
        100.0,
        120.0,
        90.0,
        110.0,
    ])

    analyzer = PerformanceAnalyzer(result)

    assert abs(
        analyzer.maximum_drawdown() - (-0.25)
    ) < 1e-12


def test_best_and_worst_day():

    result = make_result([
        100.0,
        110.0,
        88.0,
        96.8,
    ])

    analyzer = PerformanceAnalyzer(result)

    assert abs(
        analyzer.best_day() - 0.10
    ) < 1e-12

    assert abs(
        analyzer.worst_day() - (-0.20)
    ) < 1e-12


def test_summary():

    result = make_result([
        100.0,
        110.0,
        121.0,
    ])

    analyzer = PerformanceAnalyzer(result)

    summary = analyzer.summary()

    assert "total_return" in summary
    assert "cagr" in summary
    assert "annualized_volatility" in summary
    assert "sharpe_ratio" in summary
    assert "maximum_drawdown" in summary
    assert "calmar_ratio" in summary
    assert "best_day" in summary
    assert "worst_day" in summary


def test_normalized_equity_curve():

    result = make_result([
        1000.0,
        1100.0,
        1250.0,
    ])

    analyzer = PerformanceAnalyzer(result)

    normalized = analyzer.normalized_equity_curve()

    assert normalized.columns == [
        "date",
        "normalized_equity",
    ]

    assert abs(
        normalized["normalized_equity"][0] - 1.0
    ) < 1e-12

    assert abs(
        normalized["normalized_equity"][1] - 1.1
    ) < 1e-12

    assert abs(
        normalized["normalized_equity"][2] - 1.25
    ) < 1e-12


# ==========================================================
# BENCHMARK ALIGNMENT TESTS
# ==========================================================

def test_benchmark_alignment_uses_common_dates():

    equity_dates = [
        date(2025, 1, 1),
        date(2025, 1, 2),
        date(2025, 1, 3),
        date(2025, 1, 6),
    ]

    benchmark_dates = [
        date(2025, 1, 2),
        date(2025, 1, 3),
        date(2025, 1, 6),
    ]

    result = make_result_with_dates(
        equity_dates,
        [100.0, 110.0, 120.0, 130.0],
    )

    benchmark = make_benchmark(
        benchmark_dates,
        [200.0, 210.0, 220.0],
    )

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    aligned = analyzer._aligned_benchmark()

    assert aligned["date"].to_list() == benchmark_dates


def test_benchmark_alignment_excludes_dates_not_in_equity_curve():

    equity_dates = [
        date(2025, 1, 1),
        date(2025, 1, 2),
        date(2025, 1, 3),
    ]

    benchmark_dates = [
        date(2024, 12, 31),
        date(2025, 1, 1),
        date(2025, 1, 3),
        date(2025, 1, 4),
    ]

    result = make_result_with_dates(
        equity_dates,
        [100.0, 110.0, 120.0],
    )

    benchmark = make_benchmark(
        benchmark_dates,
        [190.0, 200.0, 220.0, 230.0],
    )

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    aligned = analyzer._aligned_benchmark()

    assert aligned["date"].to_list() == [
        date(2025, 1, 1),
        date(2025, 1, 3),
    ]


def test_benchmark_total_return_uses_common_period():

    equity_dates = [
        date(2025, 1, 1),
        date(2025, 1, 2),
        date(2025, 1, 3),
    ]

    benchmark_dates = [
        date(2025, 1, 2),
        date(2025, 1, 3),
    ]

    result = make_result_with_dates(
        equity_dates,
        [100.0, 110.0, 120.0],
    )

    benchmark = make_benchmark(
        benchmark_dates,
        [200.0, 220.0],
    )

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    assert abs(
        analyzer.benchmark_total_return() - 0.10
    ) < 1e-12


def test_benchmark_without_overlapping_dates_raises_error():

    result = make_result_with_dates(
        [
            date(2025, 1, 1),
            date(2025, 1, 2),
        ],
        [100.0, 110.0],
    )

    benchmark = make_benchmark(
        [
            date(2025, 2, 1),
            date(2025, 2, 2),
        ],
        [200.0, 210.0],
    )

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    with pytest.raises(ValueError, match="overlap"):
        analyzer._aligned_benchmark()


def test_benchmark_with_only_one_common_date_is_rejected():

    result = make_result_with_dates(
        [
            date(2025, 1, 1),
            date(2025, 1, 2),
        ],
        [100.0, 110.0],
    )

    benchmark = make_benchmark(
        [date(2025, 1, 2)],
        [200.0],
    )

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    with pytest.raises(ValueError):
        analyzer.benchmark_total_return()


# ==========================================================
# COMMON-DATE COMPARISON TESTS
# ==========================================================

def test_comparison_returns_uses_common_dates():

    equity_dates = [
        date(2025, 1, 1),
        date(2025, 1, 2),
        date(2025, 1, 3),
        date(2025, 1, 6),
    ]

    benchmark_dates = [
        date(2025, 1, 2),
        date(2025, 1, 3),
        date(2025, 1, 6),
    ]

    result = make_result_with_dates(
        equity_dates,
        [100.0, 110.0, 120.0, 130.0],
    )

    benchmark = make_benchmark(
        benchmark_dates,
        [200.0, 210.0, 220.0],
    )

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    comparison = analyzer.comparison_returns()

    assert comparison["date"].to_list() == benchmark_dates

    assert comparison["strategy_equity"].to_list() == [
        110.0,
        120.0,
        130.0,
    ]

    assert comparison["benchmark_value"].to_list() == [
        200.0,
        210.0,
        220.0,
    ]


def test_comparison_returns_normalizes_both_series():

    dates = [
        date(2025, 1, 1),
        date(2025, 1, 2),
        date(2025, 1, 3),
    ]

    result = make_result_with_dates(
        dates,
        [100.0, 110.0, 121.0],
    )

    benchmark = make_benchmark(
        dates,
        [200.0, 220.0, 242.0],
    )

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    comparison = analyzer.comparison_returns()

    assert comparison["normalized_strategy"].to_list() == [
        1.0,
        1.1,
        1.21,
    ]

    assert comparison["normalized_benchmark"].to_list() == [
        1.0,
        1.1,
        1.21,
    ]


def test_comparison_returns_calculates_returns():

    dates = [
        date(2025, 1, 1),
        date(2025, 1, 2),
        date(2025, 1, 6),
    ]

    result = make_result_with_dates(
        dates,
        [100.0, 110.0, 121.0],
    )

    benchmark = make_benchmark(
        dates,
        [200.0, 210.0, 231.0],
    )

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    comparison = analyzer.comparison_returns()

    assert comparison["strategy_return"][0] is None
    assert comparison["benchmark_return"][0] is None

    assert comparison["strategy_return"][1] == pytest.approx(0.10)
    assert comparison["benchmark_return"][1] == pytest.approx(0.05)

    assert comparison["calendar_days"].to_list() == [
        None,
        1,
        4,
    ]


def test_comparison_returns_requires_benchmark():

    result = make_result_with_dates(
        [
            date(2025, 1, 1),
            date(2025, 1, 2),
        ],
        [100.0, 110.0],
    )

    analyzer = PerformanceAnalyzer(result)

    with pytest.raises(ValueError, match="benchmark"):
        analyzer.comparison_returns()


# ==========================================================
# MANUAL TEST EXECUTION
# ==========================================================

if __name__ == "__main__":
    print("Run tests using: pytest tests/test_analytics.py -q")
