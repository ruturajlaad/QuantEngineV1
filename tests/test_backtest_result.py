
import polars as pl

from backtest.result import BacktestResult
from backtest.portfolio_state import PortfolioState


def test_final_equity():
    equity_curve = pl.DataFrame({
        "date": [
            "2026-01-01",
            "2026-01-02",
            "2026-01-03",
        ],
        "equity": [
            1_000_000.0,
            1_010_000.0,
            1_025_000.0,
        ],
    })

    final_state = PortfolioState(
        cash=25_000.0,
        positions={
            "TCS": 100,
        },
    )

    result = BacktestResult(
        equity_curve=equity_curve,
        trades=[],
        final_state=final_state,
    )

    assert result.final_equity() == 1_025_000.0


def test_empty_equity_curve():
    equity_curve = pl.DataFrame({
        "date": [],
        "equity": [],
    })

    final_state = PortfolioState(
        cash=100_000.0,
        positions={},
    )

    result = BacktestResult(
        equity_curve=equity_curve,
        trades=[],
        final_state=final_state,
    )

    try:
        result.final_equity()
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_portfolio_history_is_optional():
    equity_curve = pl.DataFrame({
        "date": ["2026-01-01"],
        "equity": [1_000_000.0],
    })

    result = BacktestResult(
        equity_curve=equity_curve,
        trades=[],
        final_state=PortfolioState(
            cash=1_000_000.0,
            positions={},
        ),
    )

    assert result.portfolio_history is None


if __name__ == "__main__":
    test_final_equity()
    test_empty_equity_curve()
    test_portfolio_history_is_optional()

    print("All backtest result tests passed")
