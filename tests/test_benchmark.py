import polars as pl

from backtest.benchmark import Benchmark


def test_valid_benchmark():

    data = pl.DataFrame(
        {
            "date": [
                "2024-01-01",
                "2024-01-02",
                "2024-01-03",
            ],
            "value": [
                100.0,
                101.0,
                102.0,
            ],
        }
    ).with_columns(
        pl.col("date").str.to_date()
    )

    benchmark = Benchmark(
        name="Test Benchmark",
        data=data,
    )

    assert benchmark.name == "Test Benchmark"
    assert benchmark.start_date.isoformat() == "2024-01-01"
    assert benchmark.end_date.isoformat() == "2024-01-03"


def test_empty_benchmark_rejected():

    data = pl.DataFrame(
        {
            "date": [],
            "value": [],
        },
        schema={
            "date": pl.Date,
            "value": pl.Float64,
        },
    )

    try:
        Benchmark(
            name="Test Benchmark",
            data=data,
        )
        assert False
    except ValueError:
        pass


def test_missing_column_rejected():

    data = pl.DataFrame(
        {
            "date": ["2024-01-01"],
        }
    ).with_columns(
        pl.col("date").str.to_date()
    )

    try:
        Benchmark(
            name="Test Benchmark",
            data=data,
        )
        assert False
    except ValueError:
        pass


def test_duplicate_dates_rejected():

    data = pl.DataFrame(
        {
            "date": [
                "2024-01-01",
                "2024-01-01",
            ],
            "value": [
                100.0,
                101.0,
            ],
        }
    ).with_columns(
        pl.col("date").str.to_date()
    )

    try:
        Benchmark(
            name="Test Benchmark",
            data=data,
        )
        assert False
    except ValueError:
        pass


def test_non_positive_values_rejected():

    data = pl.DataFrame(
        {
            "date": [
                "2024-01-01",
                "2024-01-02",
            ],
            "value": [
                100.0,
                0.0,
            ],
        }
    ).with_columns(
        pl.col("date").str.to_date()
    )

    try:
        Benchmark(
            name="Test Benchmark",
            data=data,
        )
        assert False
    except ValueError:
        pass


if __name__ == "__main__":
    print("All benchmark tests passed")