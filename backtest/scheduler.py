from datetime import date


class RebalanceScheduler:
    """
    Determines which trading dates should generate rebalance signals.

    Supported frequencies:
        - daily
        - weekly
        - monthly
        - quarterly
    """

    VALID_FREQUENCIES = {
        "daily",
        "weekly",
        "monthly",
        "quarterly",
    }

    def __init__(self, frequency: str):
        if frequency not in self.VALID_FREQUENCIES:
            raise ValueError(
                f"Unsupported rebalance frequency: {frequency}"
            )

        self.frequency = frequency

    def is_rebalance_date(
        self,
        current_date: date,
        previous_date: date | None,
    ) -> bool:
        """
        Determine whether current_date should trigger a rebalance.

        The first available trading date always triggers a rebalance.

        For subsequent dates:
            daily     -> every trading day
            weekly    -> first trading day of a new ISO week
            monthly   -> first trading day of a new month
            quarterly -> first trading day of a new quarter
        """

        if previous_date is None:
            return True

        if self.frequency == "daily":
            return True

        if self.frequency == "weekly":
            return current_date.isocalendar().week != (
                previous_date.isocalendar().week
            ) or current_date.year != previous_date.year

        if self.frequency == "monthly":
            return (
                current_date.year != previous_date.year
                or current_date.month != previous_date.month
            )

        if self.frequency == "quarterly":
            current_quarter = (current_date.month - 1) // 3
            previous_quarter = (previous_date.month - 1) // 3

            return (
                current_date.year != previous_date.year
                or current_quarter != previous_quarter
            )

        return False

    def get_rebalance_dates(
        self,
        trading_dates: list[date],
    ) -> list[date]:
        """
        Return the trading dates on which rebalancing should occur.
        """

        if not trading_dates:
            return []

        rebalance_dates = []

        previous_date = None

        for current_date in trading_dates:
            if self.is_rebalance_date(
                current_date=current_date,
                previous_date=previous_date,
            ):
                rebalance_dates.append(current_date)

            previous_date = current_date

        return rebalance_dates