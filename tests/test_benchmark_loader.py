
import polars as pl
import pytest

from backtest.benchmark_loader import (
    available_benchmarks,
    load_benchmark,
    load_nifty50,
)
from config.settings import BENCHMARK_CONFIG


def test_available_benchmarks():
    available = available_benchmarks()

    assert isinstance(available, list)
    assert any(item["id"] == "nifty50" for item in available)


def test_load_nifty50():
    benchmark = load_nifty50()

    assert benchmark.name == "NIFTY 50"
    assert isinstance(benchmark.data, pl.DataFrame)


def test_generic_loader_loads_nifty50():
    benchmark = load_benchmark("nifty50")

    assert benchmark.name == "NIFTY 50"


def test_loader_is_case_insensitive():
    benchmark = load_benchmark("NIFTY50")

    assert benchmark.name == "NIFTY 50"


def test_unknown_benchmark_rejected():
    with pytest.raises(ValueError):
        load_benchmark("unknown_index")


@pytest.mark.parametrize(
    "benchmark_id",
    ["nifty500", "sensex", "nifty_midcap150"],
)
def test_missing_benchmark_file_rejected(benchmark_id):
    if BENCHMARK_CONFIG[benchmark_id]["file"].is_file():
        pytest.skip("Dataset already exists locally")

    with pytest.raises(FileNotFoundError):
        load_benchmark(benchmark_id)


def test_non_string_identifier_rejected():
    with pytest.raises(TypeError):
        load_benchmark(None)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
