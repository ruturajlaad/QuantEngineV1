from datetime import date

import pandas_market_calendars as mcal


class MarketCalendar:
    """
    Provides exchange trading dates for the backtest.

    The exchange calendar determines whether the market
    was scheduled to trade. Price availability is handled
    separately by the backtest engine.
    """

    def __init__(
        self,
        exchange: str = "NSE",
    ):
        try:
            self.calendar = mcal.get_calendar(
                exchange
            )
        except Exception as exc:
            raise ValueError(
                f"Unable to load exchange calendar: "
                f"{exchange}"
            ) from exc

        self.exchange = exchange

    def trading_dates(
        self,
        start_date: date,
        end_date: date,
    ) -> list[date]:

        if start_date > end_date:
            raise ValueError(
                "start_date cannot be after end_date"
            )

        schedule = self.calendar.schedule(
            start_date=start_date,
            end_date=end_date,
        )

        return [
            trading_date.date()
            for trading_date in schedule.index
        ]