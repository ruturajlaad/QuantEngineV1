from factors.momentum import MomentumFactor
from factors.registry import FactorRegistry
from factors.risk import RiskFactor
from factors.trend import TrendFactor


def create_default_registry() -> FactorRegistry:
    """
    Create a registry containing all built-in V1 factors.
    """

    registry = FactorRegistry()

    registry.register(MomentumFactor())
    registry.register(RiskFactor())
    registry.register(TrendFactor())

    return registry