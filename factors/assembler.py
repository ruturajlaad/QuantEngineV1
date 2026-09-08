import polars as pl


class FactorAssembler:
    """
    Combines individual factor datasets into a single
    factor dataframe keyed by date and ticker.
    """

    KEY_COLUMNS = ["date", "ticker"]

    @staticmethod
    def combine(
        momentum: pl.DataFrame,
        risk: pl.DataFrame,
        trend: pl.DataFrame,
    ) -> pl.DataFrame:
        """
        Join factor datasets on date and ticker.
        """

        for name, df in {
            "momentum": momentum,
            "risk": risk,
            "trend": trend,
        }.items():

            if df.is_empty():
                raise ValueError(
                    f"{name} factor dataframe is empty"
                )

            missing = (
                set(FactorAssembler.KEY_COLUMNS)
                - set(df.columns)
            )

            if missing:
                raise ValueError(
                    f"{name} factor missing columns: {missing}"
                )

        result = momentum.join(
            risk,
            on=FactorAssembler.KEY_COLUMNS,
            how="inner",
        )

        result = result.join(
            trend,
            on=FactorAssembler.KEY_COLUMNS,
            how="inner",
        )

        return result