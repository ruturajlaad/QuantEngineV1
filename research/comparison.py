
import polars as pl


METRIC_COLUMNS = [
    "total_return",
    "cagr",
    "sharpe_ratio",
    "annualized_volatility",
    "maximum_drawdown",
    "calmar_ratio",
]


def _safe_metric(function):
    """Return a metric or None if it cannot be calculated."""
    try:
        value = function()

        if value is None:
            return None

        return float(value)

    except (ValueError, ZeroDivisionError, TypeError):
        return None


def get_completed_strategies(strategies):
    """Return strategies with successfully completed backtests."""

    return {
        strategy_id: strategy
        for strategy_id, strategy in strategies.items()
        if (
            strategy.get("status") == "completed"
            and strategy.get("output") is not None
        )
    }


def build_strategy_leaderboard(strategies):
    """
    Build a performance and risk leaderboard.

    Each strategy is evaluated using its own saved analyzer
    and its own benchmark.
    """

    completed = get_completed_strategies(strategies)

    rows = []

    for strategy_id, strategy in completed.items():

        output = strategy["output"]
        analyzer = output["analyzer"]

        metrics = analyzer.summary()

        row = {
            "strategy_id": strategy_id,
            "strategy": strategy["name"],
            "benchmark": output.get("benchmark_name", "Unknown"),
            "start_date": strategy["last_run_config"]["start_date"],
            "end_date": strategy["last_run_config"]["end_date"],
        }

        for metric in METRIC_COLUMNS:
            row[metric] = _safe_metric(
                lambda metric=metric: metrics.get(metric)
            )

        row["benchmark_cagr"] = _safe_metric(
            lambda: analyzer.benchmark_cagr()
        )

        row["excess_cagr"] = _safe_metric(
            lambda: analyzer.excess_cagr()
        )

        rows.append(row)

    if not rows:
        return pl.DataFrame()

    leaderboard = pl.DataFrame(rows)

    return leaderboard.sort(
        "cagr",
        descending=True,
        nulls_last=True,
    )



def build_strategy_equity_comparison(strategies):
    """
    Build normalized equity curves for completed strategies.

    Uses user-defined strategy names as chart labels.
    All strategies are restricted to common dates and
    normalized to 1.0 at the first common date.
    """

    completed = get_completed_strategies(strategies)

    if len(completed) < 2:
        return pl.DataFrame()

    curves = {}
    used_names = set()

    for strategy_id, strategy in completed.items():

        equity_curve = (
            strategy["output"]["result"].equity_curve
            .select(["date", "equity"])
            .sort("date")
        )

        if equity_curve.height < 2:
            continue

        # Use the actual strategy name.
        base_name = str(
            strategy.get("name") or "Unnamed Strategy"
        ).strip()

        if not base_name:
            base_name = "Unnamed Strategy"

        if base_name.lower() == "date":
            base_name = "Date Strategy"

        # Ensure unique column names.
        column_name = base_name
        counter = 2

        while column_name in used_names:
            column_name = f"{base_name} ({counter})"
            counter += 1

        used_names.add(column_name)

        curves[column_name] = equity_curve.rename({
            "equity": column_name
        })

    if len(curves) < 2:
        return pl.DataFrame()

    # Find common dates across all strategies.
    common_dates = None

    for curve in curves.values():

        dates = curve.select("date")

        if common_dates is None:
            common_dates = dates
        else:
            common_dates = common_dates.join(
                dates,
                on="date",
                how="inner",
            )

    if common_dates is None or common_dates.height < 2:
        return pl.DataFrame()

    comparison = common_dates.sort("date")

    # Normalize every strategy to 1.0 at the first common date.
    for column_name, curve in curves.items():

        comparison = comparison.join(
            curve,
            on="date",
            how="inner",
        )

        starting_value = comparison[column_name][0]

        if starting_value is None or starting_value <= 0:
            return pl.DataFrame()

        comparison = comparison.with_columns(
            (
                pl.col(column_name) / starting_value
            ).alias(column_name)
        )

    return comparison.sort("date")

