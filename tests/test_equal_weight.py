import polars as pl

from portfolio.equal_weight import EqualWeightPortfolio


def test_equal_weight_portfolio():
    selected = pl.DataFrame({
        "date": [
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
        ],
        "composite_score": [
            0.90,
            0.85,
            0.80,
            0.75,
        ],
    })

    portfolio = EqualWeightPortfolio()

    result = portfolio.build(selected)

    assert result["weight"].to_list() == [
        0.25,
        0.25,
        0.25,
        0.25,
    ]

    assert abs(result["weight"].sum() - 1.0) < 1e-12


def test_empty_selection():
    selected = pl.DataFrame({
        "date": [],
        "ticker": [],
        "composite_score": [],
    })

    portfolio = EqualWeightPortfolio()

    try:
        portfolio.build(selected)
        assert False
    except ValueError:
        pass


if __name__ == "__main__":
    test_equal_weight_portfolio()
    test_empty_selection()

    print("All equal-weight portfolio tests passed")