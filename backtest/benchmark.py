
import math
from dataclasses import dataclass

import polars as pl


@dataclass(frozen=True)
class Benchmark:
    """
    Represents a benchmark time series.

    Required columns:
    - date: benchmark observation date
    - value: benchmark index level
    """

    name: str
    data: pl.DataFrame

    REQUIRED_COLUMNS = {"date", "value"}

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError(
                "Benchmark name must be a non-empty string"
            )

        if not isinstance(self.data, pl.DataFrame):
            raise TypeError(
                "Benchmark data must be a Polars DataFrame"
            )

        missing = self.REQUIRED_COLUMNS - set(self.data.columns)

        if missing:
            raise ValueError(
                f"Benchmark data is missing required columns: "
                f"{sorted(missing)}"
            )

        if self.data.is_empty():
            raise ValueError("Benchmark data cannot be empty")

        if self.data["date"].null_count() > 0:
            raise ValueError(
                "Benchmark dates cannot contain null values"
            )

        if self.data["date"].dtype not in (pl.Date, pl.Datetime):
            raise TypeError(
                "Benchmark dates must have Date or Datetime dtype"
            )

        if self.data["value"].null_count() > 0:
            raise ValueError(
                "Benchmark values cannot contain null values"
            )

        if not self.data["value"].dtype.is_numeric():
            raise TypeError(
                "Benchmark values must be numeric"
            )

        invalid_values = self.data.filter(
            ~pl.col("value").is_finite()
            | (pl.col("value") <= 0)
        )

        if not invalid_values.is_empty():
            raise ValueError(
                "Benchmark values must be finite and positive"
            )

        duplicate_dates = (
            self.data
            .group_by("date")
            .len()
            .filter(pl.col("len") > 1)
        )

        if not duplicate_dates.is_empty():
            raise ValueError(
                "Benchmark data cannot contain duplicate dates"
            )

        # Ensure observations are chronologically ordered.
        object.__setattr__(
            self,
            "data",
            self.data.sort("date"),
        )

    @property
    def start_date(self):
        return self.data["date"].min()

    @property
    def end_date(self):
        return self.data["date"].max()
