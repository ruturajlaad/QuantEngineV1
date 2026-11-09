
import argparse
from pathlib import Path

import polars as pl

from backtest.benchmark import Benchmark
from config.settings import (
    BENCHMARK_CONFIG,
    DEFAULT_PRICE_START_DATE,
)
from providers.yahoo_benchmark import YahooBenchmarkProvider


def fetch_benchmark(
    benchmark_id: str,
    start_date: str = DEFAULT_PRICE_START_DATE,
    end_date: str | None = None,
) -> pl.DataFrame:
    """
    Download historical data for a registered benchmark.
    """

    benchmark_id = benchmark_id.strip().lower()

    if benchmark_id not in BENCHMARK_CONFIG:
        raise ValueError(
            f"Unknown benchmark: {benchmark_id}. "
            f"Supported: {list(BENCHMARK_CONFIG)}"
        )

    config = BENCHMARK_CONFIG[benchmark_id]

    print(f"Downloading {config['name']}...")
    print(f"Yahoo symbol: {config['symbol']}")

    provider = YahooBenchmarkProvider()

    df = provider.download(
        symbol=config["symbol"],
        start_date=start_date,
        end_date=end_date,
    )

    # Validate using the common benchmark model.
    Benchmark(
        name=config["name"],
        data=df,
    )

    print(f"Downloaded rows: {df.height:,}")
    print(
        f"Date range: "
        f"{df['date'].min()} -> {df['date'].max()}"
    )

    return df


def save_benchmark(
    benchmark_id: str,
    df: pl.DataFrame,
) -> None:
    """
    Validate and persist a benchmark dataset.
    """

    benchmark_id = benchmark_id.strip().lower()

    if benchmark_id not in BENCHMARK_CONFIG:
        raise ValueError(
            f"Unknown benchmark: {benchmark_id}"
        )

    config = BENCHMARK_CONFIG[benchmark_id]

    Benchmark(
        name=config["name"],
        data=df,
    )

    output_path = Path(config["file"])

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df = (
        df
        .sort("date")
        .unique(
            subset=["date"],
            keep="last",
        )
    )

    df.write_parquet(output_path)

    print(f"Saved {config['name']} to: {output_path}")
    print(f"Rows saved: {df.height:,}")


# ---------------------------------------------------------
# Backward-compatible NIFTY 50 functions
# ---------------------------------------------------------

def fetch_nifty50(
    start_date: str = DEFAULT_PRICE_START_DATE,
) -> pl.DataFrame:

    return fetch_benchmark(
        benchmark_id="nifty50",
        start_date=start_date,
    )


def save_nifty50(df: pl.DataFrame) -> None:

    save_benchmark(
        benchmark_id="nifty50",
        df=df,
    )


def main():

    parser = argparse.ArgumentParser(
        description="Download historical benchmark data."
    )

    parser.add_argument(
        "benchmark",
        nargs="?",
        default="nifty50",
        choices=list(BENCHMARK_CONFIG),
        help="Benchmark identifier (default: nifty50)",
    )

    parser.add_argument(
        "--start-date",
        default=DEFAULT_PRICE_START_DATE,
        help="Historical start date (YYYY-MM-DD)",
    )

    args = parser.parse_args()

    df = fetch_benchmark(
        benchmark_id=args.benchmark,
        start_date=args.start_date,
    )

    save_benchmark(
        benchmark_id=args.benchmark,
        df=df,
    )

    print(
        f"\n{BENCHMARK_CONFIG[args.benchmark]['name']} "
        "benchmark pipeline completed."
    )


if __name__ == "__main__":
    main()
