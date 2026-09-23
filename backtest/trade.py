from dataclasses import dataclass


@dataclass(frozen=True)
class Trade:
    ticker: str
    action: str
    shares: float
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

        if not isinstance(self.shares, (int, float)):
            raise TypeError("shares must be a number")

        if self.shares < 0:
            raise ValueError("shares cannot be negative")

        if not isinstance(self.price, (int, float)):
            raise TypeError("price must be a number")

        if self.price < 0:
            raise ValueError("price cannot be negative")

    @property
    def value(self) -> float:
        return self.shares * self.price