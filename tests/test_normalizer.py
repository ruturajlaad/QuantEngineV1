import polars as pl

from factors.normalizer import FactorNormalizer


def test_higher_is_better():
    df = pl.DataFrame(
        {
            "date": [
                "2026-01-01",
                "2026-01-01",
                "2026-01-01",
            ],
            "ticker": [
                "AAA",
                "BBB",
                "CCC",
            ],
            "momentum": [
                10.0,
                20.0,
                30.0,
            ],
        }
    )

    result = FactorNormalizer.percentile_rank(
        df,
        "momentum",
        direction="higher",
    )

    scores = result["momentum_score"].to_list()

    assert scores == [0.0, 0.5, 1.0]


def test_lower_is_better():
    df = pl.DataFrame(
        {
            "date": [
                "2026-01-01",
                "2026-01-01",
                "2026-01-01",
            ],
            "ticker": [
                "AAA",
                "BBB",
                "CCC",
            ],
            "volatility": [
                10.0,
                20.0,
                30.0,
            ],
        }
    )

    result = FactorNormalizer.percentile_rank(
        df,
        "volatility",
        direction="lower",
    )

    scores = result["volatility_score"].to_list()

    assert scores == [1.0, 0.5, 0.0]


def test_multiple_dates():
    df = pl.DataFrame(
        {
            "date": [
                "2026-01-01",
                "2026-01-01",
                "2026-01-02",
                "2026-01-02",
            ],
            "ticker": [
                "AAA",
                "BBB",
                "AAA",
                "BBB",
            ],
            "momentum": [
                10.0,
                20.0,
                100.0,
                50.0,
            ],
        }
    )

    result = FactorNormalizer.percentile_rank(
        df,
        "momentum",
        direction="higher",
    )

    scores = result["momentum_score"].to_list()

    assert scores == [0.0, 1.0, 1.0, 0.0]


def test_invalid_direction():
    df = pl.DataFrame(
        {
            "date": ["2026-01-01"],
            "ticker": ["AAA"],
            "momentum": [10.0],
        }
    )

    try:
        FactorNormalizer.percentile_rank(
            df,
            "momentum",
            direction="invalid",
        )
        assert False, "Expected invalid direction to fail"
    except ValueError:
        pass


def test_single_valid_observation():
    df = pl.DataFrame(
        {
            "date": [
                "2026-01-01",
                "2026-01-01",
                "2026-01-01",
            ],
            "ticker": [
                "AAA",
                "BBB",
                "CCC",
            ],
            "momentum": [
                10.0,
                None,
                None,
            ],
        }
    )

    result = FactorNormalizer.percentile_rank(
        df,
        "momentum",
        direction="higher",
    )

    scores = result["momentum_score"].to_list()

    assert scores == [1.0, None, None]

def test_null_values_are_excluded_from_ranking():
    df = pl.DataFrame(
        {
            "date": ["2026-01-01"] * 4,
            "ticker": ["AAA", "BBB", "CCC", "DDD"],
            "momentum": [10.0, 20.0, None, 30.0],
        }
    )

    result = FactorNormalizer.percentile_rank(
        df,
        "momentum",
        direction="higher",
    )

    scores = result["momentum_score"].to_list()

    assert scores[0] == 0.0
    assert scores[1] == 0.5
    assert scores[2] is None
    assert scores[3] == 1.0

if __name__ == "__main__":
    test_higher_is_better()
    test_lower_is_better()
    test_multiple_dates()
    test_invalid_direction()
    test_single_valid_observation()

    print("All factor normalizer tests passed")