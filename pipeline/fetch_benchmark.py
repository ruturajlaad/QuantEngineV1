from pathlib import Path

import polars as pl

from config.settings import (
    DEFAULT_PRICE_START_DATE,
    NIFTY50_FILE,
    NIFTY50_SYMBOL,
)
from providers.yahoo_benchmark import YahooBenchmarkProvider


def fetch_nifty50(
    start_date: str = DEFAULT_PRICE_START_DATE,
) -> pl.DataFrame:

    print("Downloading NIFTY 50 benchmark...")

    provider = YahooBenchmarkProvider()

    df = provider.download(
        symbol=NIFTY50_SYMBOL,
        start_date=start_date,
    )

    print(f"Downloaded rows: {df.height:,}")
    print(
        f"Date range: "
        f"{df['date'].min()} -> {df['date'].max()}"
    )

    return df


def save_nifty50(
    df: pl.DataFrame,
) -> None:

    output_path = Path(NIFTY50_FILE)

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

    print(f"Saved NIFTY 50 benchmark to: {output_path}")
    print(f"Rows saved: {df.height:,}")


def main():

    df = fetch_nifty50()

    save_nifty50(df)

    print("\nNIFTY 50 benchmark pipeline completed.")


if __name__ == "__main__":
    main()