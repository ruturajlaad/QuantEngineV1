from dataclasses import dataclass, field


@dataclass
class PortfolioState:
    cash: float
    positions: dict[str, float] = field(default_factory=dict)

    def __post_init__(self):
        if not isinstance(self.cash, (int, float)):
            raise TypeError("cash must be a number")

        if self.cash < 0:
            raise ValueError("cash cannot be negative")

        if not isinstance(self.positions, dict):
            raise TypeError("positions must be a dictionary")

        for ticker, shares in self.positions.items():
            if not isinstance(ticker, str):
                raise TypeError("position ticker must be a string")

            if not isinstance(shares, (int, float)):
                raise TypeError(
                    f"shares for {ticker} must be a number"
                )

            if shares < 0:
                raise ValueError(
                    f"shares for {ticker} cannot be negative"
                )

    def market_value(self, prices: dict[str, float]) -> float:
        """
        Calculate the market value of all current positions.

        prices:
            Mapping of ticker -> current price.
        """

        if not isinstance(prices, dict):
            raise TypeError("prices must be a dictionary")

        total = 0.0

        for ticker, shares in self.positions.items():
            if ticker not in prices:
                raise ValueError(
                    f"Missing price for held position: {ticker}"
                )

            price = prices[ticker]

            if not isinstance(price, (int, float)):
                raise TypeError(
                    f"Price for {ticker} must be a number"
                )

            if price < 0:
                raise ValueError(
                    f"Price for {ticker} cannot be negative"
                )

            total += shares * price

        return total

    def total_equity(self, prices: dict[str, float]) -> float:
        """
        Calculate total portfolio equity:

            cash + market value of positions
        """

        return self.cash + self.market_value(prices)