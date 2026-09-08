import polars as pl


class EqualWeightPortfolio:
    def build(self, selected: pl.DataFrame) -> pl.DataFrame:
        required_columns = {
            "date",
            "ticker",
            "composite_score",
        }

        missing = required_columns - set(selected.columns)

        if missing:
            raise ValueError(
                f"Missing required columns: {sorted(missing)}"
            )

        if selected.is_empty():
            raise ValueError("Selected dataframe is empty")

        weight = 1.0 / selected.height

        return selected.select([
            "date",
            "ticker",
            "composite_score",
        ]).with_columns(
            pl.lit(weight).alias("weight")
        )