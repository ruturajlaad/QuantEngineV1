import polars as pl

from factors.assembler import FactorAssembler


def test_combine_factor_dataframes():

    momentum = pl.DataFrame(
        {
            "date": ["2026-01-01", "2026-01-01"],
            "ticker": ["AAA", "BBB"],
            "momentum_12_1": [0.20, 0.10],
        }
    )

    risk = pl.DataFrame(
        {
            "date": ["2026-01-01", "2026-01-01"],
            "ticker": ["AAA", "BBB"],
            "volatility_252": [0.20, 0.30],
        }
    )

    trend = pl.DataFrame(
        {
            "date": ["2026-01-01", "2026-01-01"],
            "ticker": ["AAA", "BBB"],
            "price_to_sma_50": [0.10, -0.05],
        }
    )

    result = FactorAssembler.combine(
        momentum,
        risk,
        trend,
    )

    assert result.height == 2

    assert "momentum_12_1" in result.columns
    assert "volatility_252" in result.columns
    assert "price_to_sma_50" in result.columns


def test_missing_key_column():

    momentum = pl.DataFrame(
        {
            "date": ["2026-01-01"],
            "ticker": ["AAA"],
            "momentum_12_1": [0.20],
        }
    )

    risk = pl.DataFrame(
        {
            "date": ["2026-01-01"],
            "volatility_252": [0.20],
        }
    )

    trend = pl.DataFrame(
        {
            "date": ["2026-01-01"],
            "ticker": ["AAA"],
            "price_to_sma_50": [0.10],
        }
    )

    try:
        FactorAssembler.combine(
            momentum,
            risk,
            trend,
        )
        assert False

    except ValueError:
        assert True

if __name__ == "__main__":
    test_combine_factor_dataframes()
    test_missing_key_column()
    print("All factor assembler tests passed")