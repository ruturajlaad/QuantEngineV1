from datetime import date

from backtest.scheduler import RebalanceScheduler


def test_daily_scheduler():
    scheduler = RebalanceScheduler("daily")

    dates = [
        date(2026, 1, 5),
        date(2026, 1, 6),
        date(2026, 1, 7),
    ]

    assert scheduler.get_rebalance_dates(dates) == dates


def test_weekly_scheduler():
    scheduler = RebalanceScheduler("weekly")

    dates = [
        date(2026, 1, 5),   # Monday
        date(2026, 1, 6),
        date(2026, 1, 7),
        date(2026, 1, 9),
        date(2026, 1, 12),  # Next Monday
        date(2026, 1, 13),
    ]

    assert scheduler.get_rebalance_dates(dates) == [
        date(2026, 1, 5),
        date(2026, 1, 12),
    ]


def test_monthly_scheduler():
    scheduler = RebalanceScheduler("monthly")

    dates = [
        date(2026, 1, 29),
        date(2026, 1, 30),
        date(2026, 2, 2),
        date(2026, 2, 3),
        date(2026, 3, 2),
        date(2026, 3, 3),
    ]

    assert scheduler.get_rebalance_dates(dates) == [
        date(2026, 1, 29),
        date(2026, 2, 2),
        date(2026, 3, 2),
    ]


def test_quarterly_scheduler():
    scheduler = RebalanceScheduler("quarterly")

    dates = [
        date(2026, 1, 2),
        date(2026, 1, 5),
        date(2026, 3, 31),
        date(2026, 4, 1),
        date(2026, 4, 2),
        date(2026, 6, 30),
        date(2026, 7, 1),
        date(2026, 10, 1),
    ]

    assert scheduler.get_rebalance_dates(dates) == [
        date(2026, 1, 2),
        date(2026, 4, 1),
        date(2026, 7, 1),
        date(2026, 10, 1),
    ]


def test_first_trading_date_always_rebalances():
    scheduler = RebalanceScheduler("monthly")

    dates = [
        date(2026, 1, 15),
        date(2026, 1, 16),
        date(2026, 2, 2),
    ]

    assert scheduler.get_rebalance_dates(dates) == [
        date(2026, 1, 15),
        date(2026, 2, 2),
    ]


def test_empty_trading_dates():
    scheduler = RebalanceScheduler("monthly")

    assert scheduler.get_rebalance_dates([]) == []


def test_invalid_frequency():
    try:
        RebalanceScheduler("yearly")

        assert False, "Expected ValueError"

    except ValueError as e:
        assert "Unsupported rebalance frequency" in str(e)


def test_is_rebalance_date():
    scheduler = RebalanceScheduler("monthly")

    assert scheduler.is_rebalance_date(
        current_date=date(2026, 1, 5),
        previous_date=None,
    )

    assert not scheduler.is_rebalance_date(
        current_date=date(2026, 1, 6),
        previous_date=date(2026, 1, 5),
    )

    assert scheduler.is_rebalance_date(
        current_date=date(2026, 2, 2),
        previous_date=date(2026, 1, 30),
    )


if __name__ == "__main__":
    test_daily_scheduler()
    test_weekly_scheduler()
    test_monthly_scheduler()
    test_quarterly_scheduler()
    test_first_trading_date_always_rebalances()
    test_empty_trading_dates()
    test_invalid_frequency()
    test_is_rebalance_date()

    print("All scheduler tests passed")