from datetime import date

from backtest.config import BacktestConfig


def test_factor_weights_are_valid():
    config = BacktestConfig(
        start_date=date(2020, 1, 1),
        end_date=date(2026, 9, 7),
        initial_capital=1_000_000,
        factor_weights={
            "momentum_12_1": 0.40,
            "volatility_252": 0.20,
            "max_drawdown_252": 0.20,
            "price_to_sma_50": 0.10,
            "price_to_sma_200": 0.10,
        },
    )

    assert config.factor_weights["momentum_12_1"] == 0.40


def test_factor_weights_do_not_need_to_sum_to_one():
    config = BacktestConfig(
        start_date=date(2020, 1, 1),
        end_date=date(2026, 9, 7),
        initial_capital=1_000_000,
        factor_weights={
            "momentum_12_1": 50,
            "volatility_252": 40,
            "price_to_sma_200": 10,
        },
    )

    assert config.factor_weights["momentum_12_1"] == 50


def test_negative_factor_weight_rejected():
    try:
        BacktestConfig(
            start_date=date(2020, 1, 1),
            end_date=date(2026, 9, 7),
            initial_capital=1_000_000,
            factor_weights={
                "momentum_12_1": 0.5,
                "volatility_252": -0.5,
            },
        )
    except ValueError:
        return

    raise AssertionError(
        "Negative factor weight should raise ValueError"
    )


def test_empty_factor_weights_rejected():
    try:
        BacktestConfig(
            start_date=date(2020, 1, 1),
            end_date=date(2026, 9, 7),
            initial_capital=1_000_000,
            factor_weights={},
        )
    except ValueError:
        return

    raise AssertionError(
        "Empty factor_weights should raise ValueError"
    )


def test_all_zero_factor_weights_rejected():
    try:
        BacktestConfig(
            start_date=date(2020, 1, 1),
            end_date=date(2026, 9, 7),
            initial_capital=1_000_000,
            factor_weights={
                "momentum_12_1": 0,
                "volatility_252": 0,
            },
        )
    except ValueError:
        return

    raise AssertionError(
        "All-zero factor weights should raise ValueError"
    )

def test_default_benchmark_is_nifty50():
    config = BacktestConfig(
        start_date=date(2020, 1, 1),
        end_date=date(2026, 9, 7),
        initial_capital=1_000_000,
    )

    assert config.benchmark_id == "nifty50"


def test_benchmark_id_is_normalized():
    config = BacktestConfig(
        start_date=date(2020, 1, 1),
        end_date=date(2026, 9, 7),
        initial_capital=1_000_000,
        benchmark_id="  SENSEX  ",
    )

    assert config.benchmark_id == "sensex"


def test_empty_benchmark_id_rejected():
    import pytest

    with pytest.raises(ValueError):
        BacktestConfig(
            start_date=date(2020, 1, 1),
            end_date=date(2026, 9, 7),
            initial_capital=1_000_000,
            benchmark_id=" ",
        )


def test_non_string_benchmark_id_rejected():
    import pytest

    with pytest.raises(ValueError):
        BacktestConfig(
            start_date=date(2020, 1, 1),
            end_date=date(2026, 9, 7),
            initial_capital=1_000_000,
            benchmark_id=None,
        )