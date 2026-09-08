import polars as pl

from config.settings import (
    MOMENTUM_FILE,
    RISK_FILE,
    TREND_FILE,
)

from factors.assembler import FactorAssembler
from utils.logger import get_logger


logger = get_logger(__name__)


def main():

    logger.info("Loading factor datasets")

    momentum = pl.read_parquet(MOMENTUM_FILE)
    risk = pl.read_parquet(RISK_FILE)
    trend = pl.read_parquet(TREND_FILE)

    logger.info("Assembling factor dataset")

    factors = FactorAssembler.combine(
        momentum,
        risk,
        trend,
    )

    logger.info(
        f"Combined factor dataset: "
        f"{factors.height:,} rows"
    )

    logger.info(
        f"Columns: {factors.columns}"
    )


if __name__ == "__main__":
    main()