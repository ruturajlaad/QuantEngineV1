from datetime import date

import polars as pl
import pytest

from backtest.analytics import PerformanceAnalyzer
from backtest.benchmark import Benchmark
from backtest.portfolio_state import PortfolioState
from backtest.result import BacktestResult
from research.datasets import ResearchDatasets


def make_result():
    equity_curve = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
            date(2026, 1, 2),
            date(2026, 1, 3),
        ],
        "cash": [
            0.0,
            0.0,
            0.0,
        ],
        "market_value": [
            1000.0,
            1100.0,
            1210.0,
        ],
        "equity": [
            1000.0,
            1100.0,
            1210.0,
        ],
    })

    result = BacktestResult(
        equity_curve=equity_curve,
        trades=[],
        final_state=None,
    )

    benchmark = Benchmark(
        name="TEST",
        data=pl.DataFrame({
            "date": [
                date(2026, 1, 1),
                date(2026, 1, 2),
                date(2026, 1, 3),
            ],
            "value": [
                100.0,
                102.0,
                104.04,
            ],
        }),
    )

    return result, benchmark


def make_portfolio_history():
    return pl.DataFrame({
        "date": [
            date(2026, 1, 2),
            date(2026, 1, 2),
            date(2026, 1, 5),
        ],
        "ticker": [
            "TCS",
            "INFY",
            "TCS",
        ],
        "shares": [
            100.0,
            200.0,
            100.0,
        ],
        "price": [
            110.0,
            50.0,
            120.0,
        ],
        "market_value": [
            11_000.0,
            10_000.0,
            12_000.0,
        ],
        "portfolio_equity": [
            21_000.0,
            21_000.0,
            22_000.0,
        ],
        "weight": [
            11_000.0 / 21_000.0,
            10_000.0 / 21_000.0,
            12_000.0 / 22_000.0,
        ],
    })


def make_portfolio_analyzer():
    portfolio_history = make_portfolio_history()

    result = BacktestResult(
        equity_curve=pl.DataFrame({
            "date": [
                date(2026, 1, 2),
                date(2026, 1, 5),
            ],
            "equity": [
                21_000.0,
                22_000.0,
            ],
        }),
        trades=[],
        final_state=PortfolioState(
            cash=1210.0,
            positions={},
        ),
        portfolio_history=portfolio_history,
    )

    return PerformanceAnalyzer(result)


def test_normalized_equity_curve():
    result, benchmark = make_result()

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    datasets = ResearchDatasets(analyzer)

    normalized = datasets.normalized_equity_curve()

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
        normalized["normalized_equity"][2] - 1.21
    ) < 1e-12


def test_strategy_vs_benchmark():
    result, benchmark = make_result()

    analyzer = PerformanceAnalyzer(
        result,
        benchmark=benchmark,
    )

    datasets = ResearchDatasets(analyzer)

    comparison = datasets.strategy_vs_benchmark()

    assert comparison.columns == [
        "date",
        "strategy",
        "benchmark",
    ]

    assert comparison.height == 2

    assert abs(
        comparison["strategy"][0] - 1.1
    ) < 1e-12

    assert abs(
        comparison["strategy"][1] - 1.21
    ) < 1e-12

    assert abs(
        comparison["benchmark"][0] - 1.02
    ) < 1e-12

    assert abs(
        comparison["benchmark"][1] - 1.0404
    ) < 1e-12


def test_drawdown_series():
    equity_curve = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
            date(2026, 1, 2),
            date(2026, 1, 3),
            date(2026, 1, 4),
        ],
        "cash": [
            1000.0,
            0.0,
            0.0,
            0.0,
        ],
        "market_value": [
            0.0,
            1200.0,
            900.0,
            1100.0,
        ],
        "equity": [
            1000.0,
            1200.0,
            900.0,
            1100.0,
        ],
    })

    result = BacktestResult(
        equity_curve=equity_curve,
        trades=[],
        final_state=None,
    )

    analyzer = PerformanceAnalyzer(result)

    datasets = ResearchDatasets(analyzer)

    drawdown = datasets.drawdown_series()

    assert drawdown.columns == [
        "date",
        "drawdown",
    ]

    assert drawdown.height == 4

    assert abs(
        drawdown["drawdown"][0] - 0.0
    ) < 1e-12

    assert abs(
        drawdown["drawdown"][1] - 0.0
    ) < 1e-12

    assert abs(
        drawdown["drawdown"][2] - (-0.25)
    ) < 1e-12

    assert abs(
        drawdown["drawdown"][3] - (
            1100.0 / 1200.0 - 1.0
        )
    ) < 1e-12


def test_monthly_returns():
    result = BacktestResult(
        equity_curve=pl.DataFrame({
            "date": [
                date(2026, 1, 2),
                date(2026, 1, 30),
                date(2026, 2, 2),
                date(2026, 2, 27),
            ],
            "equity": [
                1000.0,
                1100.0,
                1100.0,
                1210.0,
            ],
        }),
        trades=[],
        final_state=PortfolioState(
            cash=1210.0,
            positions={},
        ),
    )

    analyzer = PerformanceAnalyzer(result)

    datasets = ResearchDatasets(analyzer)

    monthly = datasets.monthly_returns()

    assert monthly.columns == [
        "date",
        "year",
        "month",
        "monthly_return",
    ]

    assert monthly.height == 2

    assert monthly["monthly_return"].to_list() == [
        pytest.approx(0.10),
        pytest.approx(0.10),
    ]


def test_portfolio_history():
    analyzer = make_portfolio_analyzer()

    datasets = ResearchDatasets(analyzer)

    history = datasets.portfolio_history()

    assert history.columns == [
        "date",
        "ticker",
        "shares",
        "price",
        "market_value",
        "portfolio_equity",
        "weight",
    ]

    assert history.height == 3

    # Sorted by date, then ticker.
    assert history["ticker"].to_list() == [
        "INFY",
        "TCS",
        "TCS",
    ]

    assert history["market_value"].to_list() == [
        10_000.0,
        11_000.0,
        12_000.0,
    ]

    assert history["weight"][0] == pytest.approx(
        10_000.0 / 21_000.0
    )

    assert history["weight"][1] == pytest.approx(
        11_000.0 / 21_000.0
    )

    assert history["weight"][2] == pytest.approx(
        12_000.0 / 22_000.0
    )


def test_portfolio_exposure():
    analyzer = make_portfolio_analyzer()

    datasets = ResearchDatasets(analyzer)

    exposure = datasets.portfolio_exposure()

    assert exposure.columns == [
        "date",
        "ticker",
        "weight",
    ]

    assert exposure.height == 3

    assert exposure["ticker"].to_list() == [
        "INFY",
        "TCS",
        "TCS",
    ]

    assert exposure["weight"][0] == pytest.approx(
        10_000.0 / 21_000.0
    )

    assert exposure["weight"][1] == pytest.approx(
        11_000.0 / 21_000.0
    )

    assert exposure["weight"][2] == pytest.approx(
        12_000.0 / 22_000.0
    )


def test_top_holdings():
    analyzer = make_portfolio_analyzer()

    datasets = ResearchDatasets(analyzer)

    result = datasets.top_holdings(n=1)

    assert result.columns == [
        "date",
        "ticker",
        "weight",
        "rank",
    ]

    assert result.height == 2

    assert result["ticker"].to_list() == [
        "TCS",
        "TCS",
    ]

    assert result["rank"].to_list() == [
        1,
        1,
    ]

    assert result["weight"][0] == pytest.approx(
        11_000.0 / 21_000.0
    )

    assert result["weight"][1] == pytest.approx(
        12_000.0 / 22_000.0
    )


def test_top_holdings_returns_multiple_holdings():
    analyzer = make_portfolio_analyzer()

    datasets = ResearchDatasets(analyzer)

    result = datasets.top_holdings(n=2)

    assert result.height == 3

    first_date = result.filter(
        pl.col("date") == date(2026, 1, 2)
    )

    assert first_date["ticker"].to_list() == [
        "TCS",
        "INFY",
    ]

    assert first_date["rank"].to_list() == [
        1,
        2,
    ]


def test_top_holdings_requires_positive_integer():
    analyzer = make_portfolio_analyzer()

    datasets = ResearchDatasets(analyzer)

    with pytest.raises(ValueError):
        datasets.top_holdings(n=0)

    with pytest.raises(ValueError):
        datasets.top_holdings(n=-1)

    with pytest.raises(ValueError):
        datasets.top_holdings(n=1.5)

    with pytest.raises(ValueError):
        datasets.top_holdings(n=True)


def test_concentration():
    analyzer = make_portfolio_analyzer()

    datasets = ResearchDatasets(analyzer)

    result = datasets.concentration()

    assert result.columns == [
        "date",
        "hhi",
    ]

    assert result.height == 2

    expected_first_hhi = (
        (11_000.0 / 21_000.0) ** 2
        + (10_000.0 / 21_000.0) ** 2
    )

    expected_second_hhi = (
        (12_000.0 / 22_000.0) ** 2
    )

    assert result["hhi"][0] == pytest.approx(
        expected_first_hhi
    )

    assert result["hhi"][1] == pytest.approx(
        expected_second_hhi
    )