from factors.base import BaseFactor


class FactorRegistry:
    """
    Registry for all available quantitative factors.

    The registry provides a central place to:
    - register factors
    - retrieve factors by name
    - inspect available factors
    """

    def __init__(self):
        self._factors: dict[str, BaseFactor] = {}

    def register(self, factor: BaseFactor) -> None:
        """
        Register a factor.

        Raises
        ------
        TypeError
            If the object is not a BaseFactor.
        ValueError
            If a factor with the same name is already registered.
        """

        if not isinstance(factor, BaseFactor):
            raise TypeError(
                "Only BaseFactor instances can be registered"
            )

        if factor.name in self._factors:
            raise ValueError(
                f"Factor '{factor.name}' is already registered"
            )

        self._factors[factor.name] = factor

    def get(self, name: str) -> BaseFactor:
        """
        Retrieve a factor by name.

        Raises
        ------
        KeyError
            If the factor does not exist.
        """

        if name not in self._factors:
            raise KeyError(
                f"Factor '{name}' is not registered"
            )

        return self._factors[name]

    def list_factors(self) -> list[str]:
        """Return the names of all registered factors."""

        return list(self._factors.keys())

    def __contains__(self, name: str) -> bool:
        """Check whether a factor is registered."""

        return name in self._factors