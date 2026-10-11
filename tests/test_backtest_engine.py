from datetime import date

import polars as pl

from backtest.config import BacktestConfig
from backtest.engine import BacktestEngine
from portfolio.equal_weight import EqualWeightPortfolio
from strategy.top_n import TopNStrategy


def create_strategy():
    return TopNStrategy(n=2)


def create_portfolio_builder():
    return EqualWeightPortfolio()


def test_engine_tracks_dates():
    prices = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
            date(2026, 1, 1),
            date(2026, 1, 2),
            date(2026, 1, 2),
            date(2026, 1, 5),
            date(2026, 1, 5),
        ],
        "ticker": [
            "TCS",
            "INFY",
            "TCS",
            "INFY",
            "TCS",
            "INFY",
        ],
        "adj_close": [
            3000.0,
            1500.0,
            3100.0,
            1550.0,
            3200.0,
            1600.0,
        ],
    })

    scores = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
            date(2026, 1, 1),
            date(2026, 1, 2),
            date(2026, 1, 2),
            date(2026, 1, 5),
            date(2026, 1, 5),
        ],
        "ticker": [
            "TCS",
            "INFY",
            "TCS",
            "INFY",
            "TCS",
            "INFY",
        ],
        "composite_score": [
            0.9,
            0.8,
            0.9,
            0.8,
            0.9,
            0.8,
        ],
    })

    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
        initial_capital=1_000_000.0,
        execution_delay=1,
    )

    engine = BacktestEngine(
        config=config,
        prices=prices,
        scores=scores,
        strategy=create_strategy(),
        portfolio_builder=create_portfolio_builder(),
    )

    result = engine.run()

    assert result.equity_curve.height == 3

    assert result.equity_curve["date"].to_list() == [
        date(2026, 1, 1),
        date(2026, 1, 2),
        date(2026, 1, 5),
    ]


def test_engine_executes_initial_rebalance():
    prices = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
            date(2026, 1, 1),
            date(2026, 1, 2),
            date(2026, 1, 2),
            date(2026, 1, 5),
            date(2026, 1, 5),
        ],
        "ticker": [
            "TCS",
            "INFY",
            "TCS",
            "INFY",
            "TCS",
            "INFY",
        ],
        "adj_close": [
            3000.0,
            1500.0,
            3100.0,
            1550.0,
            3200.0,
            1600.0,
        ],
    })

    scores = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
            date(2026, 1, 1),
        ],
        "ticker": [
            "TCS",
            "INFY",
        ],
        "composite_score": [
            0.9,
            0.8,
        ],
    })

    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
        initial_capital=1_000_000.0,
        execution_delay=1,
    )

    engine = BacktestEngine(
        config=config,
        prices=prices,
        scores=scores,
        strategy=create_strategy(),
        portfolio_builder=create_portfolio_builder(),
    )

    result = engine.run()

    expected_tcs_shares = 1_000_000.0 / 2 / 3100.0
    expected_infy_shares = 1_000_000.0 / 2 / 1550.0

    assert abs(
        result.final_state.positions["TCS"] - expected_tcs_shares
    ) < 1e-6

    assert abs(
        result.final_state.positions["INFY"] - expected_infy_shares
    ) < 1e-6

    assert abs(result.final_state.cash) < 1e-6

    assert len(result.trades) == 2


def test_engine_rejects_missing_price_columns():
    prices = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
        ],
        "ticker": [
            "TCS",
        ],
    })

    scores = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
        ],
        "ticker": [
            "TCS",
        ],
        "composite_score": [
            0.9,
        ],
    })

    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 2),
        initial_capital=500_000.0,
    )

    try:
        BacktestEngine(
            config=config,
            prices=prices,
            scores=scores,
            strategy=create_strategy(),
            portfolio_builder=create_portfolio_builder(),
        )

        assert False, "Expected ValueError"

    except ValueError as e:
        assert "adj_close" in str(e)


def test_engine_rejects_missing_score_columns():
    prices = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
        ],
        "ticker": [
            "TCS",
        ],
        "adj_close": [
            3000.0,
        ],
    })

    scores = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
        ],
        "ticker": [
            "TCS",
        ],
    })

    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 2),
        initial_capital=500_000.0,
    )

    try:
        BacktestEngine(
            config=config,
            prices=prices,
            scores=scores,
            strategy=create_strategy(),
            portfolio_builder=create_portfolio_builder(),
        )

        assert False, "Expected ValueError"

    except ValueError as e:
        assert "composite_score" in str(e)


def test_execution_delay_does_not_execute_on_signal_date():
    prices = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
            date(2026, 1, 2),
            date(2026, 1, 5),
        ],
        "ticker": [
            "TCS",
            "TCS",
            "TCS",
        ],
        "adj_close": [
            100.0,
            110.0,
            120.0,
        ],
    })

    scores = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
        ],
        "ticker": [
            "TCS",
        ],
        "composite_score": [
            1.0,
        ],
    })

    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
        initial_capital=1_000_000.0,
        top_n=1,
        execution_delay=1,
    )

    strategy = TopNStrategy(n=1)
    portfolio_builder = EqualWeightPortfolio()

    engine = BacktestEngine(
        config=config,
        prices=prices,
        scores=scores,
        strategy=strategy,
        portfolio_builder=portfolio_builder,
    )

    result = engine.run()

    # ---------------------------------------------------------
    # Signal date: Jan 1
    # ---------------------------------------------------------
    # The trade must NOT execute on the signal date.
    assert abs(
        result.equity_curve["cash"][0] - 1_000_000.0
    ) < 1e-6

    assert abs(
        result.equity_curve["market_value"][0]
    ) < 1e-6

    assert abs(
        result.equity_curve["equity"][0] - 1_000_000.0
    ) < 1e-6

    # ---------------------------------------------------------
    # Execution date: Jan 2
    # ---------------------------------------------------------
    # The trade executes one trading day after the signal.
    assert abs(
        result.equity_curve["cash"][1]
    ) < 1e-6

    assert abs(
        result.equity_curve["market_value"][1] - 1_000_000.0
    ) < 1e-6

    assert abs(
        result.equity_curve["equity"][1] - 1_000_000.0
    ) < 1e-6

    # ---------------------------------------------------------
    # Final position
    # ---------------------------------------------------------
    expected_shares = 1_000_000.0 / 110.0

    assert abs(
        result.final_state.positions["TCS"] - expected_shares
    ) < 1e-6

def test_engine_records_portfolio_history():

    prices = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
            date(2026, 1, 2),
            date(2026, 1, 5),
        ],
        "ticker": [
            "TCS",
            "TCS",
            "TCS",
        ],
        "adj_close": [
            100.0,
            110.0,
            120.0,
        ],
    })

    scores = pl.DataFrame({
        "date": [
            date(2026, 1, 1),
        ],
        "ticker": [
            "TCS",
        ],
        "composite_score": [
            1.0,
        ],
    })

    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
        initial_capital=1_000_000.0,
        top_n=1,
        execution_delay=1,
    )

    engine = BacktestEngine(
        config=config,
        prices=prices,
        scores=scores,
        strategy=TopNStrategy(n=1),
        portfolio_builder=EqualWeightPortfolio(),
    )

    result = engine.run()

    portfolio = result.portfolio_history

    assert portfolio is not None

    assert portfolio.columns == [
        "date",
        "ticker",
        "shares",
        "price",
        "market_value",
        "portfolio_equity",
        "weight",
    ]

    # No position exists on the signal date.
    assert portfolio.filter(
        pl.col("date") == date(2026, 1, 1)
    ).height == 0

    # Position exists after execution on Jan 2.
    jan_2 = portfolio.filter(
        pl.col("date") == date(2026, 1, 2)
    )

    assert jan_2.height == 1
    assert jan_2["ticker"][0] == "TCS"

    expected_shares = 1_000_000.0 / 110.0

    assert abs(
        jan_2["shares"][0] - expected_shares
    ) < 1e-6

    assert abs(
        jan_2["price"][0] - 110.0
    ) < 1e-12

    assert abs(
        jan_2["market_value"][0] - 1_000_000.0
    ) < 1e-6

    assert abs(
        jan_2["portfolio_equity"][0] - 1_000_000.0
    ) < 1e-6

    assert abs(
        jan_2["weight"][0] - 1.0
    ) < 1e-12

    # Position is marked to market on Jan 5.
    jan_5 = portfolio.filter(
        pl.col("date") == date(2026, 1, 5)
    )

    assert jan_5.height == 1

    assert abs(
        jan_5["price"][0] - 120.0
    ) < 1e-12

    assert abs(
        jan_5["market_value"][0]
        - expected_shares * 120.0
    ) < 1e-6

    assert abs(
        jan_5["portfolio_equity"][0]
        - expected_shares * 120.0
    ) < 1e-6

    assert abs(
        jan_5["weight"][0] - 1.0
    ) < 1e-12
    
if __name__ == "__main__":
    test_engine_tracks_dates()
    test_engine_executes_initial_rebalance()
    test_engine_rejects_missing_price_columns()
    test_engine_rejects_missing_score_columns()
    test_execution_delay_does_not_execute_on_signal_date()

    print("All backtest engine tests passed")