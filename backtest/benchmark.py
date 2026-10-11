from dataclasses import dataclass

import polars as pl


@dataclass(frozen=True)
class Benchmark:
    """
    Represents a benchmark time series.

    The benchmark consists of:
    - name: human-readable benchmark name
    - data: date/value time series

    The value represents the benchmark level or price.
    """

    name: str
    data: pl.DataFrame

    REQUIRED_COLUMNS = {
        "date",
        "value",
    }

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError(
                "Benchmark name must be a non-empty string"
            )

        if not isinstance(self.data, pl.DataFrame):
            raise TypeError(
                "Benchmark data must be a Polars DataFrame"
            )

        missing = (
            self.REQUIRED_COLUMNS
            - set(self.data.columns)
        )

        if missing:
            raise ValueError(
                f"Benchmark data is missing required columns: "
                f"{missing}"
            )

        if self.data.is_empty():
            raise ValueError(
                "Benchmark data cannot be empty"
            )

        if self.data["date"].null_count() > 0:
            raise ValueError(
                "Benchmark dates cannot contain null values"
            )

        if self.data["value"].null_count() > 0:
            raise ValueError(
                "Benchmark values cannot contain null values"
            )

        if self.data["value"].dtype not in (
            pl.Int8,
            pl.Int16,
            pl.Int32,
            pl.Int64,
            pl.UInt8,
            pl.UInt16,
            pl.UInt32,
            pl.UInt64,
            pl.Float32,
            pl.Float64,
        ):
            raise TypeError(
                "Benchmark values must be numeric"
            )

        if (
            self.data
            .filter(pl.col("value") <= 0)
            .height
            > 0
        ):
            raise ValueError(
                "Benchmark values must be positive"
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

    @property
    def start_date(self):
        return self.data["date"].min()

    @property
    def end_date(self):
        return self.data["date"].max()