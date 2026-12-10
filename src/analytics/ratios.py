from typing import Optional


def safe_divide(
    numerator: Optional[float],
    denominator: Optional[float],
) -> Optional[float]:
    """Return numerator / denominator, or None when inputs are invalid."""
    if numerator is None or denominator is None:
        return None

    if denominator == 0:
        return None

    return numerator / denominator


def net_profit_margin(
    net_profit: Optional[float],
    sales: Optional[float],
) -> Optional[float]:
    """Net Profit Margin in percentage."""
    result = safe_divide(net_profit, sales)
    return result * 100 if result is not None else None


def operating_profit_margin(
    operating_profit: Optional[float],
    sales: Optional[float],
) -> Optional[float]:
    """Operating Profit Margin in percentage."""
    result = safe_divide(operating_profit, sales)
    return result * 100 if result is not None else None


def return_on_equity(
    net_profit: Optional[float],
    equity_capital: Optional[float],
    reserves: Optional[float],
) -> Optional[float]:
    """ROE in percentage. Suppressed for zero or negative equity."""
    if net_profit is None or equity_capital is None or reserves is None:
        return None

    equity = equity_capital + reserves

    if equity <= 0:
        return None

    return (net_profit / equity) * 100


def return_on_assets(
    net_profit: Optional[float],
    total_assets: Optional[float],
) -> Optional[float]:
    """ROA in percentage."""
    result = safe_divide(net_profit, total_assets)
    return result * 100 if result is not None else None


def return_on_capital_employed(
    operating_profit: Optional[float],
    equity_capital: Optional[float],
    reserves: Optional[float],
    borrowings: Optional[float],
) -> Optional[float]:
    """ROCE in percentage."""
    if any(
        value is None
        for value in (
            operating_profit,
            equity_capital,
            reserves,
            borrowings,
        )
    ):
        return None

    capital_employed = equity_capital + reserves + borrowings

    if capital_employed <= 0:
        return None

    return (operating_profit / capital_employed) * 100
def debt_to_equity(borrowings, equity_capital, reserves):
    if any(v is None for v in (borrowings, equity_capital, reserves)):
        return None

    equity = equity_capital + reserves

    if equity <= 0:
        return None

    if borrowings == 0:
        return 0.0

    return borrowings / equity


def interest_coverage_ratio(operating_profit, other_income, interest):
    if any(v is None for v in (operating_profit, other_income, interest)):
        return None

    if interest == 0:
        return None

    return (operating_profit + other_income) / interest


def net_debt(borrowings, investments):
    if borrowings is None or investments is None:
        return None

    return borrowings - investments


def asset_turnover(sales, total_assets):
    return safe_divide(sales, total_assets)


def high_leverage_flag(debt_equity, broad_sector):
    if debt_equity is None or broad_sector == "Financials":
        return False

    return debt_equity > 5


def icr_warning(icr):
    if icr is None:
        return False

    return icr < 1.5

