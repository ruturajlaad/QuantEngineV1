from datetime import date

import polars as pl

from backtest.analytics import PerformanceAnalyzer
from backtest.result import BacktestResult


def make_result(
    equities: list[float],
) -> BacktestResult:

    dates = [
        date(2025, 1, index + 1)
        for index in range(len(equities))
    ]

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


if __name__ == "__main__":
    test_total_return()
    test_daily_returns()
    test_maximum_drawdown()
    test_best_and_worst_day()
    test_summary()
    test_normalized_equity_curve()

    print("All analytics tests passed")