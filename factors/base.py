from abc import ABC, abstractmethod

import polars as pl


class BaseFactor(ABC):
    """
    Base interface for all quantitative factors.
    """

    name: str
    family: str
    supported_asset_classes: set[str]
    direction: str

    @abstractmethod
    def calculate(self, data: pl.DataFrame) -> pl.DataFrame:
        """
        Calculate the factor.

        Parameters
        ----------
        data:
            Input dataframe required by the factor.

        Returns
        -------
        pl.DataFrame
            Calculated factor dataframe.
        """
        raise NotImplementedError