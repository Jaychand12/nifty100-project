
"""API endpoints for Nifty 100 portfolio-wide statistics."""

from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_STATS = ROOT / "output" / "portfolio_statistics.csv"

router = APIRouter(tags=["Portfolio"])


@router.get("/portfolio/statistics")
def get_portfolio_statistics(
    metric: str | None = Query(default=None),
):
    """Return portfolio KPI distributions, optionally for one metric."""
    if not DEFAULT_STATS.exists():
        raise HTTPException(
            status_code=503,
            detail="Portfolio statistics file is unavailable.",
        )

    try:
        df = pd.read_csv(DEFAULT_STATS)
    except (OSError, pd.errors.ParserError) as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to read portfolio statistics.",
        ) from exc

    if metric is not None:
        df = df[df["metric"].str.lower() == metric.lower()]

        if df.empty:
            raise HTTPException(
                status_code=404,
                detail=f"Portfolio metric '{metric}' not found.",
            )

    df = df.astype(object).where(pd.notna(df), None)

    return {
        "count": len(df),
        "statistics": df.to_dict(orient="records"),
    }
