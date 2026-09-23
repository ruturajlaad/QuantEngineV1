from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class BacktestConfig:
    start_date: date
    end_date: date
    initial_capital: float
    top_n: int = 20
    rebalance_frequency: str = "monthly"
    execution_delay: int = 1

    def __post_init__(self):
        if not isinstance(self.start_date, date):
            raise TypeError("start_date must be a date")

        if not isinstance(self.end_date, date):
            raise TypeError("end_date must be a date")

        if self.start_date >= self.end_date:
            raise ValueError(
                "start_date must be before end_date"
            )

        if not isinstance(self.initial_capital, (int, float)):
            raise TypeError(
                "initial_capital must be a number"
            )

        if self.initial_capital <= 0:
            raise ValueError(
                "initial_capital must be greater than 0"
            )

        if not isinstance(self.top_n, int):
            raise TypeError("top_n must be an integer")

        if self.top_n <= 0:
            raise ValueError(
                "top_n must be greater than 0"
            )

        allowed_frequencies = {
            "daily",
            "weekly",
            "monthly",
            "quarterly",
        }

        if self.rebalance_frequency not in allowed_frequencies:
            raise ValueError(
                f"rebalance_frequency must be one of "
                f"{sorted(allowed_frequencies)}"
            )

        if not isinstance(self.execution_delay, int):
            raise TypeError(
                "execution_delay must be an integer"
            )

        if self.execution_delay < 0:
            raise ValueError(
                "execution_delay cannot be negative"
            )