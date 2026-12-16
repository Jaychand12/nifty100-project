
"""API endpoints for peer-group financial comparisons."""

from fastapi import APIRouter, HTTPException

from src.api.database import get_db_connection

router = APIRouter(tags=["Peers"])


@router.get("/peers")
def list_peer_groups():
    """List peer groups and their member counts."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                peer_group_name,
                COUNT(DISTINCT company_id) AS company_count,
                SUM(is_benchmark) AS benchmark_count
            FROM peer_percentiles
            GROUP BY peer_group_name
            ORDER BY peer_group_name
            """
        ).fetchall()

    return {
        "count": len(rows),
        "peer_groups": [dict(row) for row in rows],
    }


@router.get("/peers/{peer_group}")
def get_peer_group(peer_group: str):
    """Return companies and their metrics within a peer group."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                company_id,
                is_benchmark,
                metric,
                metric_value,
                peer_median,
                percentile,
                benchmark_value,
                quality_percentile
            FROM peer_percentiles
            WHERE peer_group_name = ?
            ORDER BY company_id, metric
            """,
            (peer_group,),
        ).fetchall()

    if not rows:
        raise HTTPException(
            status_code=404,
            detail=f"Peer group '{peer_group}' not found.",
        )

    return {
        "peer_group": peer_group,
        "count": len(rows),
        "comparisons": [dict(row) for row in rows],
    }


@router.get("/peers/company/{ticker}")
def get_company_peer_comparison(ticker: str):
    """Return peer comparison metrics for a company."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                peer_group_name,
                company_id,
                is_benchmark,
                metric,
                metric_value,
                peer_median,
                percentile,
                benchmark_value,
                quality_percentile
            FROM peer_percentiles
            WHERE company_id = ?
            ORDER BY peer_group_name, metric
            """,
            (ticker.upper(),),
        ).fetchall()

    if not rows:
        raise HTTPException(
            status_code=404,
            detail=f"No peer comparisons found for '{ticker}'.",
        )

    return {
        "company": ticker.upper(),
        "count": len(rows),
        "comparisons": [dict(row) for row in rows],
    }
