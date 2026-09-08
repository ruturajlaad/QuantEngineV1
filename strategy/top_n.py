import polars as pl


class TopNStrategy:
    def __init__(self, n: int = 20):
        if not isinstance(n, int):
            raise TypeError("n must be an integer")

        if n <= 0:
            raise ValueError("n must be greater than 0")

        self.n = n

    def select(self, df: pl.DataFrame) -> pl.DataFrame:
        required_columns = {
            "date",
            "ticker",
            "composite_score",
        }

        missing = required_columns - set(df.columns)

        if missing:
            raise ValueError(
                f"Missing required columns: {sorted(missing)}"
            )

        if df.is_empty():
            raise ValueError("Input dataframe is empty")

        return (
            df.filter(pl.col("composite_score").is_not_null())
            .sort("composite_score", descending=True)
            .head(self.n)
            .select([
                "date",
                "ticker",
                "composite_score",
            ])
        )