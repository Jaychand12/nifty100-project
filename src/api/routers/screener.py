
"""API endpoints for configurable financial screening."""

from fastapi import APIRouter, HTTPException, Query
from src.screener.engine import (
    PRESET_NAMES,
    load_config,
    run_screener,
    run_screener_preset,
)

router = APIRouter(tags=["Screener"])


def dataframe_to_records(data):
    """Convert screener DataFrame to JSON-safe records."""
    records = data.astype(object).where(data.notna(), None)
    return records.to_dict(orient="records")


@router.get("/screener/presets")
def list_screener_presets():
    """List all six official screener presets."""
    config = load_config()
    presets = config.get("presets", {})

    return {
        "count": len(presets),
        "presets": [
            {
                "key": key,
                "name": details.get("name", key),
                "description": details.get("description", ""),
            }
            for key, details in presets.items()
        ],
    }


@router.get("/screener/preset/{preset_name}")
def execute_screener_preset(preset_name: str):
    """Execute an official screener preset."""
    try:
        result = run_screener_preset(preset_name)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    return {
        "preset": preset_name,
        "count": len(result),
        "companies": dataframe_to_records(result),
    }


@router.get("/screener")
def execute_custom_screener(
    roe_min: float | None = Query(default=None),
    debt_to_equity_max: float | None = Query(default=None),
    fcf_min: float | None = Query(default=None),
    revenue_cagr_5yr_min: float | None = Query(default=None),
    pat_cagr_5yr_min: float | None = Query(default=None),
    opm_min: float | None = Query(default=None),
    icr_min: float | None = Query(default=None),
    net_profit_min: float | None = Query(default=None),
    eps_cagr_min: float | None = Query(default=None),
    asset_turnover_min: float | None = Query(default=None),
    sales_min: float | None = Query(default=None),
    dividend_payout_max: float | None = Query(default=None),
):
    """Run configurable screening using enabled filters."""
    supplied_filters = {
        "roe_min": roe_min,
        "debt_to_equity_max": debt_to_equity_max,
        "fcf_min": fcf_min,
        "revenue_cagr_5yr_min": revenue_cagr_5yr_min,
        "pat_cagr_5yr_min": pat_cagr_5yr_min,
        "opm_min": opm_min,
        "icr_min": icr_min,
        "net_profit_min": net_profit_min,
        "eps_cagr_min": eps_cagr_min,
        "asset_turnover_min": asset_turnover_min,
        "sales_min": sales_min,
        "dividend_payout_max": dividend_payout_max,
    }

    thresholds = {
        key: value
        for key, value in supplied_filters.items()
        if value is not None
    }

    if not thresholds:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one screener filter.",
        )

    try:
        result = run_screener(thresholds)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    return {
        "filters": thresholds,
        "count": len(result),
        "companies": dataframe_to_records(result),
    }
