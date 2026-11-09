
import polars as pl
import pytest

from backtest.benchmark import Benchmark


def create_benchmark_data(values=None, dates=None):
    if values is None:
        values = [100.0, 101.0, 102.0]

    if dates is None:
        dates = [
            "2024-01-01",
            "2024-01-02",
            "2024-01-03",
        ]

    return pl.DataFrame({
        "date": dates,
        "value": values,
    }).with_columns(
        pl.col("date").str.to_date()
    )


def test_valid_benchmark():
    data = create_benchmark_data()

    benchmark = Benchmark(
        name="Test Benchmark",
        data=data,
    )

    assert benchmark.name == "Test Benchmark"
    assert benchmark.start_date.isoformat() == "2024-01-01"
    assert benchmark.end_date.isoformat() == "2024-01-03"


def test_empty_benchmark_rejected():
    data = pl.DataFrame(
        schema={
            "date": pl.Date,
            "value": pl.Float64,
        }
    )

    with pytest.raises(ValueError):
        Benchmark("Test Benchmark", data)


def test_missing_column_rejected():
    data = pl.DataFrame({
        "date": ["2024-01-01"],
    }).with_columns(
        pl.col("date").str.to_date()
    )

    with pytest.raises(ValueError):
        Benchmark("Test Benchmark", data)


def test_duplicate_dates_rejected():
    data = create_benchmark_data(
        values=[100.0, 101.0],
        dates=["2024-01-01", "2024-01-01"],
    )

    with pytest.raises(ValueError):
        Benchmark("Test Benchmark", data)


@pytest.mark.parametrize("value", [0.0, -10.0])
def test_non_positive_values_rejected(value):
    data = create_benchmark_data(
        values=[100.0, value, 102.0],
    )

    with pytest.raises(ValueError):
        Benchmark("Test Benchmark", data)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_values_rejected(value):
    data = create_benchmark_data(
        values=[100.0, value, 102.0],
    )

    with pytest.raises(ValueError):
        Benchmark("Test Benchmark", data)


def test_null_values_rejected():
    data = pl.DataFrame({
        "date": [
            "2024-01-01",
            "2024-01-02",
        ],
        "value": [100.0, None],
    }).with_columns(
        pl.col("date").str.to_date()
    )

    with pytest.raises(ValueError):
        Benchmark("Test Benchmark", data)


def test_non_numeric_values_rejected():
    data = pl.DataFrame({
        "date": ["2024-01-01"],
        "value": ["100"],
    }).with_columns(
        pl.col("date").str.to_date()
    )

    with pytest.raises(TypeError):
        Benchmark("Test Benchmark", data)


def test_invalid_date_type_rejected():
    data = pl.DataFrame({
        "date": ["2024-01-01"],
        "value": [100.0],
    })

    with pytest.raises(TypeError):
        Benchmark("Test Benchmark", data)


def test_unsorted_dates_are_sorted():
    data = create_benchmark_data(
        values=[102.0, 100.0, 101.0],
        dates=[
            "2024-01-03",
            "2024-01-01",
            "2024-01-02",
        ],
    )

    benchmark = Benchmark("Test Benchmark", data)

    assert benchmark.data["value"].to_list() == [
        100.0,
        101.0,
        102.0,
    ]


def test_empty_name_rejected():
    data = create_benchmark_data()

    with pytest.raises(ValueError):
        Benchmark("", data)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
