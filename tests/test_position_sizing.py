import polars as pl

from portfolio.position_sizing import PositionSizer


def test_position_sizing():
    portfolio = pl.DataFrame({
        "date": [
            "2026-09-04",
            "2026-09-04",
        ],
        "ticker": [
            "AAA",
            "BBB",
        ],
        "composite_score": [
            0.90,
            0.80,
        ],
        "weight": [
            0.50,
            0.50,
        ],
        "price": [
            1200.0,
            800.0,
        ],
    })

    sizer = PositionSizer(capital=50000)

    result = sizer.calculate(portfolio)

    assert result["target_value"].to_list() == [
        25000.0,
        25000.0,
    ]

    assert result["shares"].to_list() == [
        20.833333333333332,
        31.25
    ]

    assert result["actual_value"].to_list() == [
        25000.0,
        25000.0,
    ]


def test_summary():
    portfolio = pl.DataFrame({
        "date": ["2026-09-04"],
        "ticker": ["AAA"],
        "composite_score": [0.90],
        "weight": [1.0],
        "price": [1200.0],
    })

    sizer = PositionSizer(capital=50000)

    positions = sizer.calculate(portfolio)
    summary = sizer.summary(positions)

    assert summary["capital"] == 50000.0
    assert summary["total_invested"] == 50000.0
    assert summary["remaining_cash"] == 0000.0


def test_invalid_capital():
    try:
        PositionSizer(capital=0)
        assert False
    except ValueError:
        pass


if __name__ == "__main__":
    test_position_sizing()
    test_summary()
    test_invalid_capital()

    print("All position sizing tests passed")