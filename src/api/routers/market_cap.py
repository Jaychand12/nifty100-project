
"""API endpoints for market capitalization and valuation history."""

from fastapi import APIRouter, HTTPException, Query

from src.api.database import get_db_connection

router = APIRouter(tags=["Market Cap"])


@router.get("/market-cap")
def list_market_caps(
    year: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
):
    """Return market-cap records, optionally filtered by year."""
    with get_db_connection() as conn:
        if year is None:
            rows = conn.execute(
                """
                SELECT
                    company_id,
                    year,
                    market_cap_crore,
                    enterprise_value_crore,
                    pe_ratio,
                    pb_ratio,
                    ev_ebitda,
                    dividend_yield_pct
                FROM market_cap
                ORDER BY year DESC, market_cap_crore DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT
                    company_id,
                    year,
                    market_cap_crore,
                    enterprise_value_crore,
                    pe_ratio,
                    pb_ratio,
                    ev_ebitda,
                    dividend_yield_pct
                FROM market_cap
                WHERE year = ?
                ORDER BY market_cap_crore DESC
                LIMIT ?
                """,
                (year, limit),
            ).fetchall()

    return {
        "count": len(rows),
        "year": year,
        "records": [dict(row) for row in rows],
    }


@router.get("/market-cap/{ticker}")
def get_company_market_cap(ticker: str):
    """Return market-cap and valuation history for one company."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                company_id,
                year,
                market_cap_crore,
                enterprise_value_crore,
                pe_ratio,
                pb_ratio,
                ev_ebitda,
                dividend_yield_pct
            FROM market_cap
            WHERE company_id = ?
            ORDER BY year
            """,
            (ticker.upper(),),
        ).fetchall()

    if not rows:
        raise HTTPException(
            status_code=404,
            detail=f"Market-cap history not found for '{ticker}'.",
        )

    return {
        "company": ticker.upper(),
        "count": len(rows),
        "history": [dict(row) for row in rows],
    }
