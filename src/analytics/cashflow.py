def safe_divide(numerator, denominator):
    """Return None for missing values or zero denominator."""
    if numerator is None or denominator is None:
        return None
    if denominator == 0:
        return None
    return numerator / denominator


def free_cash_flow(operating_cashflow, investing_cashflow):
    """
    FCF = Operating cashflow + Investing cashflow.
    Assumes investing cashflow is signed net cash flow.
    """
    if operating_cashflow is None or investing_cashflow is None:
        return None
    return operating_cashflow + investing_cashflow


def cfo_to_pat_ratio(operating_cashflow, net_profit):
    """Cash earnings quality: operating cashflow / PAT."""
    return safe_divide(operating_cashflow, net_profit)


def capex_intensity(capex, revenue):
    """CapEx / Revenue as percentage."""
    if capex is None or revenue is None or revenue == 0:
        return None
    return abs(capex) / revenue * 100


def fcf_conversion(fcf, net_profit):
    """FCF / PAT as percentage."""
    if fcf is None or net_profit is None or net_profit == 0:
        return None
    return fcf / net_profit * 100


def cashflow_quality_status(operating_cashflow, net_profit):
    """Basic quality classification; not an investment recommendation."""
    if operating_cashflow is None or net_profit is None:
        return "MISSING_DATA"

    if net_profit <= 0:
        return "PAT_NON_POSITIVE"

    if operating_cashflow < 0:
        return "NEGATIVE_CFO"

    ratio = operating_cashflow / net_profit

    if ratio >= 1:
        return "STRONG"
    if ratio >= 0.7:
        return "MODERATE"
    return "WEAK"
