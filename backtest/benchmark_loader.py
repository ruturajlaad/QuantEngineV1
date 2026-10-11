import polars as pl

from backtest.benchmark import Benchmark
from config.settings import NIFTY50_FILE


def load_nifty50() -> Benchmark:
    """
    Load the persisted NIFTY 50 benchmark dataset.
    """

    data = pl.read_parquet(NIFTY50_FILE)

    return Benchmark(
        name="NIFTY 50",
        data=data,
    )