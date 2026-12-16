"""API endpoints for sector-level financial health summaries."""

from fastapi import APIRouter, HTTPException

from src.api.database import get_db_connection

router = APIRouter(tags=["Sectors"])


@router.get("/sectors")
def list_sectors():
    """Return sector health summaries ordered by average health score."""
    try:
        with get_db_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    broad_sector,
                    company_count,
                    scored_companies,
                    average_health_score,
                    median_health_score,
                    excellent_count,
                    good_count,
                    average_count,
                    weak_count,
                    poor_count
                FROM sector_health_summary
                ORDER BY average_health_score DESC
                """
            ).fetchall()
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve sector summaries.",
        ) from exc

    return {
        "count": len(rows),
        "sectors": [dict(row) for row in rows],
    }


@router.get("/sectors/{sector_name}")
def get_sector_summary(sector_name: str):
    """Return health summary for a specific sector."""
    with get_db_connection() as conn:
        row = conn.execute(
            """
            SELECT
                broad_sector,
                company_count,
                scored_companies,
                average_health_score,
                median_health_score,
                excellent_count,
                good_count,
                average_count,
                weak_count,
                poor_count
            FROM sector_health_summary
            WHERE broad_sector = ?
            """,
            (sector_name,),
        ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail=f"Sector '{sector_name}' not found.",
        )

    return dict(row)
