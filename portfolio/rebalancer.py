import polars as pl
from backtest.trade import Trade

class PortfolioRebalancer:
    def calculate_trades(
        self,
        current: pl.DataFrame,
        target: pl.DataFrame,
        cash: float = 0.0,
    ) -> pl.DataFrame:

        current_required = {
            "ticker",
            "shares",
            "price",
        }

        target_required = {
            "ticker",
            "target_weight",
            "price",
        }

        missing_current = current_required - set(current.columns)
        missing_target = target_required - set(target.columns)

        if missing_current:
            raise ValueError(
                f"Current portfolio missing columns: "
                f"{sorted(missing_current)}"
            )

        if missing_target:
            raise ValueError(
                f"Target portfolio missing columns: "
                f"{sorted(missing_target)}"
            )

        if target.is_empty():
            raise ValueError("Target portfolio is empty")
        if not isinstance(cash, (int, float)):
            raise TypeError("cash must be a number")

        if cash < 0:
            raise ValueError("cash cannot be negative")

        # ---------------------------------------------------------
        # 1. Calculate current portfolio market value
        # ---------------------------------------------------------

        current_with_value = current.with_columns(
            (
                pl.col("shares") * pl.col("price")
            ).alias("current_value")
        )

        position_value = current_with_value["current_value"].sum()
        if position_value is None:
            position_value = 0.0

        portfolio_value = position_value + cash

        if portfolio_value <= 0:
            raise ValueError(
            "Total portfolio value must be greater than 0"
        )

        # ---------------------------------------------------------
        # 2. Prepare current positions
        # ---------------------------------------------------------

        current_positions = (
            current
            .select([
                "ticker",
                "shares",
                "price",
            ])
            .rename({
                "shares": "current_shares",
                "price": "current_price",
            })
        )

        # ---------------------------------------------------------
        # 3. Prepare target positions
        # ---------------------------------------------------------

        target_positions = target.select([
            "ticker",
            "target_weight",
            "price",
        ])

        # ---------------------------------------------------------
        # 4. Combine current + target positions
        #
        # Full join is important because:
        #
        # - target-only ticker = BUY
        # - current-only ticker = SELL
        # - both = rebalance
        # ---------------------------------------------------------

        all_positions = (
            current_positions
            .join(
                target_positions,
                on="ticker",
                how="full",
                coalesce=True,
            )
        )

        # ---------------------------------------------------------
        # 5. Fill missing values
        # ---------------------------------------------------------

        all_positions = all_positions.with_columns([
            pl.col("current_shares").fill_null(0.0),
            pl.col("target_weight").fill_null(0.0),
        ])

        # ---------------------------------------------------------
        # 6. Determine the usable price
        #
        # Target positions use target price.
        # Current-only positions use current price.
        # ---------------------------------------------------------

        all_positions = all_positions.with_columns(
            pl.coalesce([
                pl.col("price"),
                pl.col("current_price"),
            ]).alias("price")
        )

        # ---------------------------------------------------------
        # 7. Calculate target market value
        # ---------------------------------------------------------

        all_positions = all_positions.with_columns(
            (
                pl.col("target_weight") * portfolio_value
            ).alias("target_value")
        )

        # ---------------------------------------------------------
        # 8. Calculate target shares
        #
        # If target weight is zero, target shares must be zero.
        # This handles securities that need to be completely sold.
        # ---------------------------------------------------------

        all_positions = all_positions.with_columns(
            pl.when(pl.col("target_weight") == 0)
            .then(0.0)
            .otherwise(
                pl.col("target_value") / pl.col("price")
            )
            .alias("target_shares")
        )

        # ---------------------------------------------------------
        # 9. Calculate trade quantity
        #
        # Positive = BUY
        # Negative = SELL
        # Zero     = HOLD
        # ---------------------------------------------------------

        all_positions = all_positions.with_columns(
            (
                pl.col("target_shares")
                - pl.col("current_shares")
            ).alias("trade_shares")
        )

        # ---------------------------------------------------------
        # 10. Determine action
        # ---------------------------------------------------------

        all_positions = all_positions.with_columns(
            pl.when(pl.col("trade_shares") > 0)
            .then(pl.lit("BUY"))
            .when(pl.col("trade_shares") < 0)
            .then(pl.lit("SELL"))
            .otherwise(pl.lit("HOLD"))
            .alias("action")
        )

        # ---------------------------------------------------------
        # 11. Return clean trade instructions
        # ---------------------------------------------------------

        return all_positions.select([
            "ticker",
            "price",
            "current_shares",
            "target_weight",
            "target_value",
            "target_shares",
            "trade_shares",
            "action",
        ])
    def generate_trade_objects(
        self,
        current: pl.DataFrame,
        target: pl.DataFrame,
        cash: float = 0.0,
    ) -> list[Trade]:
        trade_df = self.calculate_trades(
            current,
            target=target,
            cash=cash,
        )

        return [
            Trade(
                ticker=row["ticker"],
                action=row["action"],
                shares=abs(row["trade_shares"]),
                price=row["price"],
            )
            for row in trade_df.iter_rows(named=True)
            if row["action"] != "HOLD"
        ]