import polars as pl

from strategy.top_n import TopNStrategy


def test_top_n_selection():
    df = pl.DataFrame({
        "date": [
            "2026-09-04",
            "2026-09-04",
            "2026-09-04",
            "2026-09-04",
            "2026-09-04",
        ],
        "ticker": [
            "AAA",
            "BBB",
            "CCC",
            "DDD",
            "EEE",
        ],
        "composite_score": [
            0.90,
            0.80,
            0.95,
            0.70,
            0.85,
        ],
    })

    strategy = TopNStrategy(n=3)

    result = strategy.select(df)

    assert result["ticker"].to_list() == [
        "CCC",
        "AAA",
        "EEE",
    ]


def test_null_scores_are_excluded():
    df = pl.DataFrame({
        "date": [
            "2026-09-04",
            "2026-09-04",
            "2026-09-04",
        ],
        "ticker": [
            "AAA",
            "BBB",
            "CCC",
        ],
        "composite_score": [
            0.90,
            None,
            0.80,
        ],
    })

    strategy = TopNStrategy(n=3)

    result = strategy.select(df)

    assert result["ticker"].to_list() == [
        "AAA",
        "CCC",
    ]


def test_invalid_n():
    try:
        TopNStrategy(n=0)
        assert False
    except ValueError:
        pass


if __name__ == "__main__":
    test_top_n_selection()
    test_null_scores_are_excluded()
    test_invalid_n()

    print("All Top-N strategy tests passed")