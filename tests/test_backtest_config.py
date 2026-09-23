from datetime import date

from backtest.config import BacktestConfig


def test_valid_config():
    config = BacktestConfig(
        start_date=date(2021, 1, 1),
        end_date=date(2026, 9, 7),
        initial_capital=1_000_000,
        top_n=20,
        rebalance_frequency="monthly",
        execution_delay=1,
    )

    assert config.start_date == date(2021, 1, 1)
    assert config.end_date == date(2026, 9, 7)
    assert config.initial_capital == 1_000_000
    assert config.top_n == 20
    assert config.rebalance_frequency == "monthly"
    assert config.execution_delay == 1


def test_start_date_must_be_before_end_date():
    try:
        BacktestConfig(
            start_date=date(2026, 9, 7),
            end_date=date(2021, 1, 1),
            initial_capital=1_000_000,
        )
        assert False
    except ValueError:
        pass


def test_initial_capital_must_be_positive():
    try:
        BacktestConfig(
            start_date=date(2021, 1, 1),
            end_date=date(2026, 9, 7),
            initial_capital=0,
        )
        assert False
    except ValueError:
        pass


def test_top_n_must_be_positive():
    try:
        BacktestConfig(
            start_date=date(2021, 1, 1),
            end_date=date(2026, 9, 7),
            initial_capital=1_000_000,
            top_n=0,
        )
        assert False
    except ValueError:
        pass


def test_rebalance_frequency():
    try:
        BacktestConfig(
            start_date=date(2021, 1, 1),
            end_date=date(2026, 9, 7),
            initial_capital=1_000_000,
            rebalance_frequency="yearly",
        )
        assert False
    except ValueError:
        pass


def test_execution_delay_cannot_be_negative():
    try:
        BacktestConfig(
            start_date=date(2021, 1, 1),
            end_date=date(2026, 9, 7),
            initial_capital=1_000_000,
            execution_delay=-1,
        )
        assert False
    except ValueError:
        pass


if __name__ == "__main__":
    test_valid_config()
    test_start_date_must_be_before_end_date()
    test_initial_capital_must_be_positive()
    test_top_n_must_be_positive()
    test_rebalance_frequency()
    test_execution_delay_cannot_be_negative()

    print("All backtest config tests passed")