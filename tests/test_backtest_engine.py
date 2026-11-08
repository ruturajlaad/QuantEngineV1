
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

    # Execution takes place on Jan 2.
    # TCS: floor(500,000 / 3,100) = 161
    # INFY: floor(500,000 / 1,550) = 322

    assert result.final_state.positions["TCS"] == 161
    assert result.final_state.positions["INFY"] == 322

    # Each position costs ₹4,99,100.
    # Total invested = ₹9,98,200.
    # Remaining cash = ₹1,800.

    assert result.final_state.cash == 1_800.0

    assert len(result.trades) == 2

    assert all(
        isinstance(trade.shares, int)
        for trade in result.trades
    )


def test_engine_rejects_missing_price_columns():
    prices = pl.DataFrame({
        "date": [date(2026, 1, 1)],
        "ticker": ["TCS"],
    })

    scores = pl.DataFrame({
        "date": [date(2026, 1, 1)],
        "ticker": ["TCS"],
        "composite_score": [0.9],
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
        "date": [date(2026, 1, 1)],
        "ticker": ["TCS"],
        "adj_close": [3000.0],
    })

    scores = pl.DataFrame({
        "date": [date(2026, 1, 1)],
        "ticker": ["TCS"],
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
        "date": [date(2026, 1, 1)],
        "ticker": ["TCS"],
        "composite_score": [1.0],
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

    # Signal date: Jan 1
    # No trade should execute on the signal date.

    assert result.equity_curve["cash"][0] == 1_000_000.0
    assert result.equity_curve["market_value"][0] == 0.0
    assert result.equity_curve["equity"][0] == 1_000_000.0

    # Execution date: Jan 2
    # 9,090 shares x ₹110 = ₹9,99,900.
    # ₹100 remains as cash.

    assert result.equity_curve["cash"][1] == 100.0
    assert result.equity_curve["market_value"][1] == 999_900.0
    assert result.equity_curve["equity"][1] == 1_000_000.0

    assert result.final_state.positions["TCS"] == 9_090
    assert result.final_state.cash == 100.0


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
        "date": [date(2026, 1, 1)],
        "ticker": ["TCS"],
        "composite_score": [1.0],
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

    assert portfolio.schema["shares"] == pl.Int64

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
    assert jan_2["shares"][0] == 9_090
    assert jan_2["price"][0] == 110.0

    assert jan_2["market_value"][0] == 999_900.0
    assert jan_2["portfolio_equity"][0] == 1_000_000.0

    expected_jan_2_weight = 999_900.0 / 1_000_000.0

    assert abs(
        jan_2["weight"][0] - expected_jan_2_weight
    ) < 1e-12

    # Position is marked to market on Jan 5.
    jan_5 = portfolio.filter(
        pl.col("date") == date(2026, 1, 5)
    )

    assert jan_5.height == 1
    assert jan_5["shares"][0] == 9_090
    assert jan_5["price"][0] == 120.0

    expected_market_value = 9_090 * 120.0
    expected_equity = expected_market_value + 100.0

    assert jan_5["market_value"][0] == expected_market_value
    assert jan_5["portfolio_equity"][0] == expected_equity

    expected_jan_5_weight = expected_market_value / expected_equity

    assert abs(
        jan_5["weight"][0] - expected_jan_5_weight
    ) < 1e-12


if __name__ == "__main__":
    test_engine_tracks_dates()
    test_engine_executes_initial_rebalance()
    test_engine_rejects_missing_price_columns()
    test_engine_rejects_missing_score_columns()
    test_execution_delay_does_not_execute_on_signal_date()
    test_engine_records_portfolio_history()

    print("All backtest engine tests passed")
