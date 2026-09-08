import polars as pl

from config.settings import (
    PRICES_FILE,
    MOMENTUM_FILE,
    RISK_FILE,
    TREND_FILE,
)

from factors.momentum import MomentumFactor
from factors.risk import RiskFactor
from factors.trend import TrendFactor
from utils.logger import get_logger


logger = get_logger(__name__)


def load_prices() -> pl.DataFrame:
    logger.info(f"Reading prices from {PRICES_FILE}")

    if not PRICES_FILE.exists():
        raise FileNotFoundError(
            f"Price file not found: {PRICES_FILE}"
        )

    return pl.read_parquet(PRICES_FILE)


def calculate_and_save(
    factor,
    prices: pl.DataFrame,
    output_file,
) -> None:

    logger.info(
        f"Calculating factor: {factor.name}"
    )

    result = factor.calculate(prices)

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.write_parquet(output_file)

    logger.info(
        f"Saved {result.height:,} rows "
        f"to {output_file}"
    )


def main():

    logger.info("=" * 60)
    logger.info("Starting Factor Calculation Pipeline")
    logger.info("=" * 60)

    prices = load_prices()

    calculate_and_save(
        MomentumFactor(),
        prices,
        MOMENTUM_FILE,
    )

    calculate_and_save(
        RiskFactor(),
        prices,
        RISK_FILE,
    )

    calculate_and_save(
        TrendFactor(),
        prices,
        TREND_FILE,
    )

    logger.info("=" * 60)
    logger.info("Factor Calculation Pipeline Completed")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()