
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Trade:
    ticker: str
    action: str
    shares: int
    price: float

    def __post_init__(self):

        if not isinstance(self.ticker, str):
            raise TypeError("ticker must be a string")

        if not self.ticker:
            raise ValueError("ticker cannot be empty")

        if self.action not in {"BUY", "SELL", "HOLD"}:
            raise ValueError(
                "action must be BUY, SELL, or HOLD"
            )

        if isinstance(self.shares, bool) or not isinstance(
            self.shares, int
        ):
            raise TypeError("shares must be an integer")

        if self.shares < 0:
            raise ValueError("shares cannot be negative")

        if isinstance(self.price, bool) or not isinstance(
            self.price, (int, float)
        ):
            raise TypeError("price must be a number")

        if not math.isfinite(self.price):
            raise ValueError("price must be finite")

        if self.price < 0:
            raise ValueError("price cannot be negative")

    @property
    def value(self) -> float:
        return self.shares * self.price
