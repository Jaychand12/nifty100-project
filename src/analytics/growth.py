from typing import Optional


def year_over_year_growth(
    previous: Optional[float],
    current: Optional[float],
):
    """
    Calculate YoY growth percentage.

    Returns:
        (growth_percent, status)
    """
    if previous is None or current is None:
        return None, "MISSING_DATA"

    if previous == 0:
        return None, "ZERO_BASE"

    if previous < 0:
        return None, "NEGATIVE_BASE"

    if current < 0:
        return None, "NEGATIVE_CURRENT"

    growth = ((current - previous) / previous) * 100

    return growth, "NORMAL"
