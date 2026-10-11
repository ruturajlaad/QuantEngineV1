import polars as pl


class PriceDataValidator:
    """
    Validates the integrity and coverage of a price dataset.

    The validator is intentionally read-only.
    It does not modify, fill, or delete any data.
    """

    REQUIRED_COLUMNS = {
        "date",
        "ticker",
        "open",
        "high",
        "low",
        "close",
        "adj_close",
        "volume",
    }

    def __init__(self, prices: pl.DataFrame):
        if not isinstance(prices, pl.DataFrame):
            raise TypeError(
                "prices must be a Polars DataFrame"
            )

        self.prices = prices

    def validate_schema(self) -> None:
        """Validate that all required columns exist."""

        missing = (
            self.REQUIRED_COLUMNS
            - set(self.prices.columns)
        )

        if missing:
            raise ValueError(
                f"Missing required columns: "
                f"{sorted(missing)}"
            )

    def duplicate_rows(self) -> pl.DataFrame:
        """
        Find duplicate date/ticker combinations.
        """

        return (
            self.prices
            .group_by(["date", "ticker"])
            .agg(
                pl.len().alias("row_count")
            )
            .filter(
                pl.col("row_count") > 1
            )
            .sort(["date", "ticker"])
        )

    def null_rows(self) -> pl.DataFrame:
        """
        Find rows containing null values in important
        market-data columns.
        """

        columns = [
            "date",
            "ticker",
            "open",
            "high",
            "low",
            "close",
            "adj_close",
            "volume",
        ]

        return self.prices.filter(
            pl.any_horizontal(
                [
                    pl.col(column).is_null()
                    for column in columns
                ]
            )
        )

    def invalid_price_rows(self) -> pl.DataFrame:
        """
        Find rows containing zero or negative prices.
        """

        return self.prices.filter(
            (pl.col("open") <= 0)
            | (pl.col("high") <= 0)
            | (pl.col("low") <= 0)
            | (pl.col("close") <= 0)
            | (pl.col("adj_close") <= 0)
        )

    def invalid_volume_rows(self) -> pl.DataFrame:
        """
        Find rows containing negative volume.
        """

        return self.prices.filter(
            pl.col("volume") < 0
        )

    def ticker_summary(self) -> pl.DataFrame:
        """
        Return one row per ticker showing its active
        date range and number of observations.
        """

        return (
            self.prices
            .group_by("ticker")
            .agg([
                pl.col("date").min().alias("first_date"),
                pl.col("date").max().alias("last_date"),
                pl.len().alias("row_count"),
                pl.col("date").n_unique().alias(
                    "unique_dates"
                ),
            ])
            .sort("ticker")
        )

    def daily_coverage(self) -> pl.DataFrame:
        """
        Return the number of securities available on
        each observed trading date.
        """

        return (
            self.prices
            .group_by("date")
            .agg(
                pl.col("ticker")
                .n_unique()
                .alias("security_count")
            )
            .sort("date")
        )

    def potential_internal_gaps(self) -> pl.DataFrame:
        """
        Find potential missing observations using the
        dataset's actual trading dates.

        The validator does not assume that every calendar
        day is a trading day.

        For each ticker, only dates that actually exist
        somewhere in the dataset are considered expected
        trading dates.

        A date is considered a potential gap when:

        1. The date is an observed trading date in the
           dataset.
        2. The date falls between the ticker's first and
           last observed dates.
        3. The ticker has no observation on that date.

        Dates before a ticker's first observation and after
        its last observation are intentionally ignored.
        """

        # Dates on which at least one security has data.
        # These represent the dataset's observed trading
        # calendar.
        trading_dates = (
            self.prices
            .select("date")
            .unique()
            .sort("date")
        )

        # Determine the active date range of every ticker.
        ticker_ranges = (
            self.prices
            .group_by("ticker")
            .agg([
                pl.col("date")
                .min()
                .alias("first_date"),

                pl.col("date")
                .max()
                .alias("last_date"),
            ])
        )

        # Create ticker/date combinations only for observed
        # trading dates inside each ticker's active range.
        expected_dates = (
           ticker_ranges
           .join(
               trading_dates,
               how="cross",
           )
           .filter(
               (pl.col("date") >= pl.col("first_date"))
               & (pl.col("date") <= pl.col("last_date"))
           )
           .select([
               "ticker",
               "date",
           ])
        )

        # Actual observations in the dataset.
        actual_dates = (
            self.prices
            .select([
                "ticker",
                "date",
            ])
            .unique()
        )

        # Anything expected but not actually present is a
        # potential internal gap.
        return (
            expected_dates
            .join(
                actual_dates,
                on=[
                    "ticker",
                    "date",
                ],
                how="anti",
            )
            .sort([
                "ticker",
                "date",
            ])
        )

    def report(self) -> dict:
        """
        Run all validation checks and return the results.
        """

        self.validate_schema()

        duplicates = self.duplicate_rows()
        nulls = self.null_rows()
        invalid_prices = self.invalid_price_rows()
        invalid_volume = self.invalid_volume_rows()
        ticker_summary = self.ticker_summary()
        coverage = self.daily_coverage()
        potential_gaps = self.potential_internal_gaps()

        return {
            "duplicates": duplicates,
            "nulls": nulls,
            "invalid_prices": invalid_prices,
            "invalid_volume": invalid_volume,
            "ticker_summary": ticker_summary,
            "daily_coverage": coverage,
            "potential_gaps": potential_gaps,
        }

    def print_report(self) -> None:
        """
        Print a human-readable validation report.
        """

        results = self.report()

        duplicates = results["duplicates"]
        nulls = results["nulls"]
        invalid_prices = results["invalid_prices"]
        invalid_volume = results["invalid_volume"]
        ticker_summary = results["ticker_summary"]
        coverage = results["daily_coverage"]
        potential_gaps = results["potential_gaps"]

        print("=" * 70)
        print("QUANT ENGINE PRICE DATA QUALITY REPORT")
        print("=" * 70)

        print("\nDATASET")
        print("-" * 70)

        print(
            f"Rows:              "
            f"{self.prices.height:,}"
        )

        print(
            f"Columns:           "
            f"{self.prices.width}"
        )

        print(
            f"Unique securities: "
            f"{self.prices['ticker'].n_unique():,}"
        )

        print(
            f"First date:        "
            f"{self.prices['date'].min()}"
        )

        print(
            f"Last date:         "
            f"{self.prices['date'].max()}"
        )

        print("\nINTEGRITY")
        print("-" * 70)

        print(
            f"Duplicate date/ticker rows: "
            f"{duplicates.height:,}"
        )

        print(
            f"Rows with null values:       "
            f"{nulls.height:,}"
        )

        print(
            f"Rows with invalid prices:    "
            f"{invalid_prices.height:,}"
        )

        print(
            f"Rows with invalid volume:    "
            f"{invalid_volume.height:,}"
        )

        print("\nCOVERAGE")
        print("-" * 70)

        if not coverage.is_empty():

            print(
                f"Minimum securities/day: "
                f"{coverage['security_count'].min():,}"
            )

            print(
                f"Maximum securities/day: "
                f"{coverage['security_count'].max():,}"
            )

            print(
                f"Average securities/day: "
                f"{coverage['security_count'].mean():.2f}"
            )

        print(
            f"\nPotential internal gaps: "
            f"{potential_gaps.height:,}"
        )

        print("\nTICKER SUMMARY")
        print("-" * 70)

        print(
            ticker_summary.head(10)
        )

        if not potential_gaps.is_empty():

            print("\nPOTENTIAL DATA GAPS")
            print("-" * 70)

            print(
                potential_gaps.head(50)
            )

            if potential_gaps.height > 50:

                print(
                    f"\nShowing first 50 of "
                    f"{potential_gaps.height:,} "
                    f"potential gaps."
                )

        print(
            "\n" + "=" * 70
        )

        print(
            "VALIDATION COMPLETE"
        )

        print(
            "=" * 70
        )


def validate_price_file(
    path: str = "data/processed/prices.parquet",
) -> PriceDataValidator:
    """
    Load a price parquet file, validate it, and print
    the resulting report.
    """

    prices = pl.read_parquet(path)

    validator = PriceDataValidator(prices)

    validator.print_report()

    return validator


if __name__ == "__main__":
    validate_price_file()