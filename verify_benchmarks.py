import polars as pl
from config.settings import BENCHMARK_CONFIG

benchmarks = ["nifty50", "nifty500", "sensex"]

for benchmark_id in benchmarks:
    config = BENCHMARK_CONFIG[benchmark_id]
    file_path = config["file"]

    df = pl.read_parquet(file_path)

    print(f"\n{'=' * 50}")
    print(f"Benchmark: {config['name']}")
    print(f"Rows: {df.height}")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")

    print("\nNull counts:")
    print(df.null_count())

    duplicate_dates = df.select(
        pl.col("date").is_duplicated().sum()
    ).item()

    print(f"Duplicate dates: {duplicate_dates}")

    print("\nFirst 5 rows:")
    print(df.head(5))