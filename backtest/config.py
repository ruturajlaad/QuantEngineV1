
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
    factor_weights: dict[str, float] | None = None
    required_factors: list[str] | None = None
    benchmark_id: str = "nifty50"

    VALID_FREQUENCIES = {
        "daily",
        "weekly",
        "monthly",
        "quarterly",
    }

    def __post_init__(self):
        if not isinstance(self.start_date, date):
            raise TypeError("start_date must be a date")

        if not isinstance(self.end_date, date):
            raise TypeError("end_date must be a date")

        if self.start_date >= self.end_date:
            raise ValueError(
                "start_date must be before end_date"
            )

        if (
            not isinstance(self.initial_capital, (int, float))
            or isinstance(self.initial_capital, bool)
            or self.initial_capital <= 0
        ):
            raise ValueError(
                "initial_capital must be positive"
            )

        if (
            not isinstance(self.top_n, int)
            or isinstance(self.top_n, bool)
            or self.top_n <= 0
        ):
            raise ValueError(
                "top_n must be a positive integer"
            )

        if self.rebalance_frequency not in self.VALID_FREQUENCIES:
            raise ValueError(
                f"Invalid rebalance_frequency: "
                f"{self.rebalance_frequency}"
            )

        if (
            not isinstance(self.execution_delay, int)
            or isinstance(self.execution_delay, bool)
            or self.execution_delay < 0
        ):
            raise ValueError(
                "execution_delay must be a non-negative integer"
            )

        if (
            not isinstance(self.benchmark_id, str)
            or not self.benchmark_id.strip()
        ):
            raise ValueError(
                "benchmark_id must be a non-empty string"
            )

        object.__setattr__(
            self,
            "benchmark_id",
            self.benchmark_id.strip().lower(),
        )

        if self.factor_weights is not None:
            self._validate_factor_weights()

        if self.required_factors is not None:
            self._validate_required_factors()

    def _validate_factor_weights(self):
        if not isinstance(self.factor_weights, dict):
            raise TypeError(
                "factor_weights must be a dictionary"
            )

        if not self.factor_weights:
            raise ValueError(
                "factor_weights cannot be empty"
            )

        total_weight = 0.0

        for factor, weight in self.factor_weights.items():
            if not isinstance(factor, str) or not factor.strip():
                raise ValueError(
                    "Factor names must be non-empty strings"
                )

            if (
                not isinstance(weight, (int, float))
                or isinstance(weight, bool)
            ):
                raise TypeError(
                    f"Weight for {factor} must be numeric"
                )

            if weight < 0:
                raise ValueError(
                    f"Weight for {factor} cannot be negative"
                )

            total_weight += weight

        if total_weight <= 0:
            raise ValueError(
                "At least one factor weight must be greater than zero"
            )

    def _validate_required_factors(self):
        if not isinstance(self.required_factors, list):
            raise TypeError(
                "required_factors must be a list"
            )

        if not self.required_factors:
            raise ValueError(
                "required_factors cannot be empty"
            )

        if len(self.required_factors) != len(
            set(self.required_factors)
        ):
            raise ValueError(
                "required_factors cannot contain duplicates"
            )

        for factor in self.required_factors:
            if not isinstance(factor, str) or not factor.strip():
                raise ValueError(
                    "Required factor names must be non-empty strings"
                )

            if self.factor_weights is None:
                raise ValueError(
                    "required_factors requires factor_weights"
                )

            if factor not in self.factor_weights:
                raise ValueError(
                    f"Required factor '{factor}' "
                    f"must exist in factor_weights"
                )
