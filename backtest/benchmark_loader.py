
import polars as pl

from backtest.benchmark import Benchmark
from config.settings import BENCHMARK_CONFIG


def available_benchmarks() -> list[dict]:
    """
    Return benchmarks whose processed datasets exist locally.
    """

    return [
        {
            "id": benchmark_id,
            "name": config["name"],
        }
        for benchmark_id, config in BENCHMARK_CONFIG.items()
        if config["file"].is_file()
    ]


def load_benchmark(benchmark_id: str = "nifty50") -> Benchmark:
    """
    Load a benchmark using its registered identifier.
    """

    if not isinstance(benchmark_id, str):
        raise TypeError("benchmark_id must be a string")

    benchmark_id = benchmark_id.strip().lower()

    if benchmark_id not in BENCHMARK_CONFIG:
        raise ValueError(
            f"Unknown benchmark: {benchmark_id}. "
            f"Available identifiers: {list(BENCHMARK_CONFIG)}"
        )

    config = BENCHMARK_CONFIG[benchmark_id]
    file_path = config["file"]

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Dataset for {config['name']} was not found: {file_path}"
        )

    data = pl.read_parquet(file_path)

    return Benchmark(
        name=config["name"],
        data=data,
    )


def load_nifty50() -> Benchmark:
    """
    Backward-compatible NIFTY 50 loader.
    """

    return load_benchmark("nifty50")
