import polars as pl

from factors.scorer import CompositeFactorScorer


def test_composite_score():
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
            "momentum_score": [
                1.0,
                0.5,
                0.0,
            ],
            "trend_score": [
                1.0,
                0.0,
                0.5,
            ],
        }
    )

    scorer = CompositeFactorScorer(
        {
            "momentum": 0.6,
            "trend": 0.4,
        }
    )

    result = scorer.calculate(df)

    scores = result["composite_score"].to_list()

    assert scores == [
        1.0,
        0.3,
        0.2,
    ]


def test_missing_factor_score():
    df = pl.DataFrame(
        {
            "date": ["2026-01-01"],
            "ticker": ["AAA"],
            "momentum_score": [1.0],
        }
    )

    scorer = CompositeFactorScorer(
        {
            "momentum": 0.5,
            "trend": 0.5,
        }
    )

    try:
        scorer.calculate(df)
        assert False, "Expected missing factor to fail"
    except ValueError:
        pass


def test_empty_weights():
    try:
        CompositeFactorScorer({})
        assert False, "Expected empty weights to fail"
    except ValueError:
        pass


def test_zero_total_weight():
    try:
        CompositeFactorScorer(
            {
                "momentum": 1.0,
                "trend": -1.0,
            }
        )
        assert False, "Expected zero total weight to fail"
    except ValueError:
        pass


if __name__ == "__main__":
    test_composite_score()
    test_missing_factor_score()
    test_empty_weights()
    test_zero_total_weight()

    print("All composite scorer tests passed")