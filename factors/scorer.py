import polars as pl


class CompositeFactorScorer:
    """
    Combines normalized factor scores into a single
    composite score using user-defined weights.
    """

    def __init__(self, weights: dict[str, float]):
        if not weights:
            raise ValueError("Factor weights cannot be empty")

        if any(not isinstance(weight, (int, float))
               for weight in weights.values()):
            raise TypeError(
                "Factor weights must be numeric"
            )

        total_weight = sum(weights.values())

        if total_weight == 0:
            raise ValueError(
                "Total factor weight cannot be zero"
            )

        self.weights = weights

    def calculate(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Calculate the weighted composite score.

        The input dataframe must contain normalized score
        columns named '<factor>_score'.

        Example:
            momentum_12_1_score
            volatility_252_score
            trend_signal_score
        """

        if df.is_empty():
            raise ValueError(
                "Factor dataframe is empty"
            )

        score_columns = [
            f"{factor}_score"
            for factor in self.weights
        ]

        missing = set(score_columns) - set(df.columns)

        if missing:
            raise ValueError(
                f"Missing normalized factor scores: {missing}"
            )

        expressions = [
            pl.col(f"{factor}_score") * weight
            for factor, weight in self.weights.items()
        ]

        return df.with_columns(
            pl.sum_horizontal(expressions)
            .alias("composite_score")
        )