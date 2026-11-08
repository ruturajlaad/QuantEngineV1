
import polars as pl
import pytest

from portfolio.position_sizing import PositionSizer


def test_position_sizing():
    portfolio = pl.DataFrame({
        "date": ["2026-09-04", "2026-09-04"],
        "ticker": ["AAA", "BBB"],
        "composite_score": [0.90, 0.80],
        "weight": [0.50, 0.50],
        "price": [1200.0, 800.0],
    })

    sizer = PositionSizer(capital=50000)

    result = sizer.calculate(portfolio)

    assert result["target_value"].to_list() == [
        25000.0,
        25000.0,
    ]

    assert result["shares"].to_list() == [
        20,
        31,
    ]

    assert result["shares"].dtype == pl.Int64

    assert result["actual_value"].to_list() == [
        24000.0,
        24800.0,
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
    assert summary["total_invested"] == 49200.0
    assert summary["remaining_cash"] == 800.0


def test_invalid_capital():
    with pytest.raises(ValueError):
        PositionSizer(capital=0)


def test_negative_capital():
    with pytest.raises(ValueError):
        PositionSizer(capital=-1000)


def test_non_numeric_capital():
    with pytest.raises(TypeError):
        PositionSizer(capital="50000")


def test_fractional_share_is_rounded_down():
    portfolio = pl.DataFrame({
        "date": ["2026-09-04"],
        "ticker": ["AAA"],
        "composite_score": [0.90],
        "weight": [1.0],
        "price": [3000.0],
    })

    sizer = PositionSizer(capital=10000)
    result = sizer.calculate(portfolio)

    assert result["shares"].to_list() == [3]
    assert result["actual_value"].to_list() == [9000.0]


def test_invalid_zero_price():
    portfolio = pl.DataFrame({
        "date": ["2026-09-04"],
        "ticker": ["AAA"],
        "composite_score": [0.90],
        "weight": [1.0],
        "price": [0.0],
    })

    sizer = PositionSizer(capital=50000)

    with pytest.raises(ValueError):
        sizer.calculate(portfolio)


def test_negative_weight():
    portfolio = pl.DataFrame({
        "date": ["2026-09-04"],
        "ticker": ["AAA"],
        "composite_score": [0.90],
        "weight": [-0.5],
        "price": [1000.0],
    })

    sizer = PositionSizer(capital=50000)

    with pytest.raises(ValueError):
        sizer.calculate(portfolio)


def test_empty_portfolio():
    portfolio = pl.DataFrame({
        "date": [],
        "ticker": [],
        "composite_score": [],
        "weight": [],
        "price": [],
    })

    sizer = PositionSizer(capital=50000)

    with pytest.raises(ValueError):
        sizer.calculate(portfolio)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
