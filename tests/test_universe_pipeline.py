import polars as pl

from config.settings import COMPANIES_FILE


def main():

    df = pl.read_parquet(COMPANIES_FILE)

    print("\n===== SHAPE =====")
    print(df.shape)

    print("\n===== SCHEMA =====")
    print(df.schema)

    print("\n===== FIRST 5 ROWS =====")
    print(df.head())

    print("\n===== LAST 5 ROWS =====")
    print(df.tail())


if __name__ == "__main__":
    main()