import polars as pl

from config.settings import (
    MOMENTUM_FILE,
    RISK_FILE,
    TREND_FILE,
    SCORES_FILE,
)

from factors.assembler import FactorAssembler
from factors.default_scoring import DEFAULT_SCORE_CONFIG
from factors.normalizer import FactorNormalizer
from utils.logger import get_logger


logger = get_logger(__name__)


def load_factors() -> pl.DataFrame:
    """
    Load and assemble all built-in factor datasets.
    """

    momentum = pl.read_parquet(MOMENTUM_FILE)
    risk = pl.read_parquet(RISK_FILE)
    trend = pl.read_parquet(TREND_FILE)

    return FactorAssembler.combine(
        momentum,
        risk,
        trend,
    )


def normalize_factors(
    df: pl.DataFrame,
) -> pl.DataFrame:
    """
    Normalize every scoreable metric.
    """

    result = df

    for factor_column, config in DEFAULT_SCORE_CONFIG.items():

        logger.info(
            f"Normalizing {factor_column} "
            f"({config['direction']})"
        )

        result = FactorNormalizer.percentile_rank(
            result,
            factor_column=factor_column,
            direction=config["direction"],
        )

    return result


def calculate_composite_score(df):
    weighted_scores = []
    available_weights = []

    for factor_column, config in DEFAULT_SCORE_CONFIG.items():
        score_column = f"{factor_column}_score"
        weight = config["weight"]

        weighted_scores.append(
            pl.col(score_column).fill_null(0.0) * weight
        )

        available_weights.append(
            pl.when(pl.col(score_column).is_not_null())
            .then(weight)
            .otherwise(0.0)
        )

    numerator = pl.sum_horizontal(weighted_scores)
    denominator = pl.sum_horizontal(available_weights)

    composite_score = (
        pl.when(pl.col("momentum_12_1_score").is_null())
        .then(None)
        .when(denominator > 0)
        .then(numerator / denominator)
        .otherwise(None)
    )

    return df.with_columns(
        composite_score.alias("composite_score")
    )


def main():

    logger.info("=" * 60)
    logger.info("Starting Factor Scoring Pipeline")
    logger.info("=" * 60)

    factors = load_factors()

    logger.info(
        f"Assembled {factors.height:,} factor rows"
    )

    factors = normalize_factors(factors)

    factors = calculate_composite_score(factors)

    SCORES_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    factors.write_parquet(
        SCORES_FILE
    )

    logger.info(
        f"Saved {factors.height:,} scored rows "
        f"to {SCORES_FILE}"
    )

    logger.info(
        "Factor scoring completed"
    )

    logger.info(
        f"Final columns: {factors.columns}"
    )

    latest_date = factors["date"].max()

    latest = (
        factors
        .filter(pl.col("date") == latest_date)
        .select(
            [
                "date",
                "ticker",
                "momentum_12_1_score",
                "volatility_252_score",
                "max_drawdown_252_score",
                "price_to_sma_50_score",
                "price_to_sma_200_score",
                "composite_score",
            ]
        )
        .sort(
            "composite_score",
            descending=True,
            nulls_last=True,
        )
    )

    logger.info(
        f"Latest date: {latest_date}"
    )

    print(latest.head(20))

    logger.info("=" * 60)
    logger.info("Factor Scoring Pipeline Completed")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()