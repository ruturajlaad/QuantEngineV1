from providers.yahoo import YahooProvider


def main():
    provider = YahooProvider()

    df = provider.download_price_history(
        symbol="TCS.NS",
        start_date="2020-01-01",
    )

    print("\n===== DATAFRAME INFO =====")
    print(df)

    print("\n===== SCHEMA =====")
    print(df.schema)

    print("\n===== SHAPE =====")
    print(df.shape)

    print("\n===== FIRST 5 ROWS =====")
    print(df.head())

    print("\n===== LAST 5 ROWS =====")
    print(df.tail())


if __name__ == "__main__":
    main()