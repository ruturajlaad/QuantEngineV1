import polars as pl


class CompositeFactorScorer:
    """
    Combines normalized factor scores into a single
    composite score using configurable factor weights.

    Weights may be expressed as arbitrary positive values
    such as:

        {
            "momentum_12_1": 50,
            "volatility_252": 40,
            "price_to_sma_200": 10,
        }

    or:

        {
            "momentum_12_1": 0.5,
            "volatility_252": 0.4,
            "price_to_sma_200": 0.1,
        }

    The actual magnitude of the weights does not matter.
    Only their relative proportions matter.
    """

    def __init__(self, weights: dict[str, float]):
        if not isinstance(weights, dict):
            raise TypeError(
                "Factor weights must be a dictionary"
            )

        if not weights:
            raise ValueError(
                "Factor weights cannot be empty"
            )

        for factor, weight in weights.items():

            if not isinstance(factor, str) or not factor.strip():
                raise ValueError(
                    "Factor names must be non-empty strings"
                )

            if (
                not isinstance(weight, (int, float))
                or isinstance(weight, bool)
            ):
                raise TypeError(
                    f"Weight for {factor} must be numeric"
                )

            if weight < 0:
                raise ValueError(
                    f"Weight for {factor} cannot be negative"
                )

        total_weight = sum(weights.values())

        if total_weight <= 0:
            raise ValueError(
                "At least one factor weight must be greater than zero"
            )

        self.weights = weights
        self.total_weight = total_weight

    def calculate(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Calculate the weighted composite score.

        The input dataframe must contain normalized score
        columns named '<factor>_score'.

        Missing factor values are ignored and the remaining
        weights are renormalized for that row.

        If none of the selected factors are available,
        composite_score is null.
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

        weighted_scores = [
            pl.col(f"{factor}_score").fill_null(0.0) * weight
            for factor, weight in self.weights.items()
        ]

        available_weights = [
            pl.when(pl.col(f"{factor}_score").is_not_null())
            .then(weight)
            .otherwise(0.0)
            for factor, weight in self.weights.items()
        ]

        numerator = pl.sum_horizontal(weighted_scores)

        denominator = pl.sum_horizontal(
            available_weights
        )

        composite_score = (
            pl.when(denominator > 0)
            .then(numerator / denominator)
            .otherwise(None)
        )

        return df.with_columns(
            composite_score.alias("composite_score")
        )