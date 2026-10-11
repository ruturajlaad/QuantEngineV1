from dataclasses import dataclass
from datetime import date

from backtest.trade import Trade


@dataclass(frozen=True)
class ExecutedTrade:
    date: date
    trade: Trade

    def __post_init__(self):
        if not isinstance(self.date, date):
            raise TypeError("date must be a date")

        if not isinstance(self.trade, Trade):
            raise TypeError("trade must be a Trade")