from factors.momentum import MomentumFactor
from factors.registry import FactorRegistry
from factors.risk import RiskFactor
from factors.trend import TrendFactor


def test_register_and_get():
    registry = FactorRegistry()

    momentum = MomentumFactor()
    risk = RiskFactor()
    trend = TrendFactor()

    registry.register(momentum)
    registry.register(risk)
    registry.register(trend)

    assert registry.get("momentum") is momentum
    assert registry.get("risk") is risk
    assert registry.get("trend") is trend


def test_list_factors():
    registry = FactorRegistry()

    registry.register(MomentumFactor())
    registry.register(RiskFactor())
    registry.register(TrendFactor())

    assert registry.list_factors() == [
        "momentum",
        "risk",
        "trend",
    ]


def test_contains():
    registry = FactorRegistry()

    registry.register(MomentumFactor())

    assert "momentum" in registry
    assert "risk" not in registry


def test_duplicate_registration():
    registry = FactorRegistry()

    registry.register(MomentumFactor())

    try:
        registry.register(MomentumFactor())
        assert False, "Expected duplicate registration to fail"
    except ValueError:
        pass


def test_unknown_factor():
    registry = FactorRegistry()

    try:
        registry.get("does_not_exist")
        assert False, "Expected unknown factor lookup to fail"
    except KeyError:
        pass


if __name__ == "__main__":
    test_register_and_get()
    test_list_factors()
    test_contains()
    test_duplicate_registration()
    test_unknown_factor()

    print("All factor registry tests passed")