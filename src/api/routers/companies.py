
"""Company listing and profile API endpoints."""

from fastapi import APIRouter, HTTPException, Query

from src.api.database import get_db_connection

router = APIRouter(tags=["Companies"])


@router.get("/companies")
def list_companies(
    sector: str | None = Query(default=None),
    market_cap_category: str | None = Query(default=None),
    search: str | None = Query(default=None),
):
    """List companies with optional sector, market-cap and name filters."""

    query = """
        SELECT
            c.id AS ticker,
            c.company_name,
            s.broad_sector,
            s.sub_sector,
            s.market_cap_category,
            s.index_weight_pct
        FROM companies c
        LEFT JOIN sectors s ON c.id = s.company_id
        WHERE 1 = 1
    """

    params = []

    if sector:
        query += " AND LOWER(s.broad_sector) = LOWER(?)"
        params.append(sector)

    if market_cap_category:
        query += " AND LOWER(s.market_cap_category) = LOWER(?)"
        params.append(market_cap_category)

    if search:
        query += " AND (LOWER(c.id) LIKE LOWER(?) OR LOWER(c.company_name) LIKE LOWER(?))"
        search_term = f"%{search}%"
        params.extend([search_term, search_term])

    query += " ORDER BY c.company_name"

    with get_db_connection() as connection:
        rows = connection.execute(query, params).fetchall()

    return {
        "count": len(rows),
        "filters": {
            "sector": sector,
            "market_cap_category": market_cap_category,
            "search": search,
        },
        "companies": [dict(row) for row in rows],
    }


@router.get("/companies/{ticker}")
def get_company_profile(ticker: str):
    """Return company profile and sector metadata."""

    with get_db_connection() as connection:
        row = connection.execute(
            """
            SELECT
                c.*,
                s.broad_sector,
                s.sub_sector,
                s.market_cap_category,
                s.index_weight_pct
            FROM companies c
            LEFT JOIN sectors s ON c.id = s.company_id
            WHERE UPPER(c.id) = UPPER(?)
            """,
            (ticker,),
        ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail=f"Company '{ticker}' not found",
        )

    return dict(row)

def get_company_history(ticker: str, table: str):
    """Return annual financial history for a company."""
    allowed_tables = {
        "profitandloss",
        "balancesheet",
        "cashflow",
        "financial_ratios",
    }

    if table not in allowed_tables:
        raise HTTPException(status_code=400, detail="Invalid financial table")

    with get_db_connection() as connection:
        company = connection.execute(
            "SELECT id FROM companies WHERE UPPER(id) = UPPER(?)",
            (ticker,),
        ).fetchone()

        if company is None:
            raise HTTPException(
                status_code=404,
                detail=f"Company '{ticker}' not found",
            )

        rows = connection.execute(
            f"SELECT * FROM {table} WHERE company_id = ? ORDER BY year",
            (company["id"],),
        ).fetchall()

    return {
        "ticker": company["id"],
        "table": table,
        "count": len(rows),
        "history": [dict(row) for row in rows],
    }


@router.get("/companies/{ticker}/profit-loss")
def get_profit_loss(ticker: str):
    """Return company profit and loss history."""
    return get_company_history(ticker, "profitandloss")


@router.get("/companies/{ticker}/balance-sheet")
def get_balance_sheet(ticker: str):
    """Return company balance sheet history."""
    return get_company_history(ticker, "balancesheet")


@router.get("/companies/{ticker}/cash-flow")
def get_cash_flow(ticker: str):
    """Return company cash flow history."""
    return get_company_history(ticker, "cashflow")


@router.get("/companies/{ticker}/ratios")
def get_financial_ratios(ticker: str):
    """Return company financial ratios history."""
    return get_company_history(ticker, "financial_ratios")
