import polars as pl


class FactorNormalizer:
    """
    Cross-sectional factor normalization.

    Converts raw factor values into percentile scores
    between 0 and 1 for each date.
    """

    @staticmethod
    def percentile_rank(
        df: pl.DataFrame,
        factor_column: str,
        direction: str = "higher",
    ) -> pl.DataFrame:
        """
        Calculate cross-sectional percentile ranks.

        Parameters
        ----------
        df:
            Dataframe containing date, ticker, and factor column.

        factor_column:
            Column containing raw factor values.

        direction:
            "higher" -> higher raw values receive higher scores.
            "lower"  -> lower raw values receive higher scores.

        Returns
        -------
        pl.DataFrame
            Original dataframe with an additional
            '<factor_column>_score' column.
        """

        required_columns = {
            "date",
            "ticker",
            factor_column,
        }

        missing = required_columns - set(df.columns)

        if missing:
            raise ValueError(
                f"Missing required columns: {missing}"
            )

        if direction not in {"higher", "lower"}:
            raise ValueError(
                "direction must be 'higher' or 'lower'"
            )

        if df.is_empty():
            raise ValueError(
                "Factor dataframe is empty"
            )

        score_column = f"{factor_column}_score"

        rank = (
            pl.col(factor_column)
            .rank(method="average")
            .over("date")
        )

        count = (
            pl.col(factor_column)
            .count()
            .over("date")
        )

        score = (
            pl.when(pl.col(factor_column).is_null())
            .then(None)
            .when(count == 1)
            .then(1.0)
            .otherwise(
                (rank - 1) / (count - 1)
            )
        )

        if direction == "lower":
            score = 1.0 - score 

        return df.with_columns(
            score.alias(score_column)
        )