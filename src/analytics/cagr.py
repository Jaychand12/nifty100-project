from typing import Optional


def calculate_cagr(
    start_value: Optional[float],
    end_value: Optional[float],
    years: Optional[float],
):
    """
    Calculate CAGR and classify edge cases.

    Returns:
        (cagr_percent, status)
    """

    if start_value is None or end_value is None or years is None:
        return None, "MISSING_DATA"

    if years <= 0:
        return None, "INVALID_PERIOD"

    if start_value == 0:
        return None, "ZERO_BASE"

    if start_value < 0 and end_value < 0:
        return None, "BOTH_NEGATIVE"

    if start_value < 0 < end_value:
        return None, "TURNAROUND"

    if start_value > 0 and end_value < 0:
        return None, "DECLINE_TO_LOSS"

    if start_value > 0 and end_value == 0:
        return -100.0, "NORMAL"

    if start_value < 0 and end_value == 0:
        return None, "LOSS_TO_ZERO"

    cagr = ((end_value / start_value) ** (1 / years) - 1) * 100

    return cagr, "NORMAL"


def revenue_cagr(start_revenue, end_revenue, years):
    return calculate_cagr(start_revenue, end_revenue, years)


def pat_cagr(start_pat, end_pat, years):
    return calculate_cagr(start_pat, end_pat, years)


def eps_cagr(start_eps, end_eps, years):
    return calculate_cagr(start_eps, end_eps, years)