from src.api.routers import documents
from src.api.routers import portfolio
from src.api.routers import market_cap
from src.api.routers import peers
from src.api.routers import screener
from src.api.routers import sectors
from src.api.database import get_db_connection, DB_PATH
from src.api.routers import companies
"""FastAPI application for N100 Financial Intelligence Platform."""

from pathlib import Path
import sqlite3
import time
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request

def get_db_connection():
    """Create a SQLite connection."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("n100_api")

START_TIME = time.time()

app = FastAPI(
    title="N100 Financial Intelligence API",
    description="Financial analytics API for Nifty 100 companies",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(companies.router, prefix="/api/v1")
app.include_router(screener.router, prefix="/api/v1")
app.include_router(sectors.router, prefix="/api/v1")
app.include_router(peers.router, prefix="/api/v1")
app.include_router(market_cap.router, prefix="/api/v1")
app.include_router(portfolio.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()

    response = await call_next(request)

    duration = time.time() - start

    logger.info(
        "%s %s completed with status %s in %.3f seconds",
        request.method,
        request.url.path,
        response.status_code,
        duration,
    )

    return response


def get_db_connection():
    """Create a SQLite connection."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


@app.get("/")
def root():
    return {
        "application": "N100 Financial Intelligence API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running",
    }


@app.get("/api/v1/health")
def health_check():
    """Return API health, database table counts, and uptime."""

    tables = [
        "companies",
        "sectors",
        "profitandloss",
        "balancesheet",
        "cashflow",
        "derived_kpis",
        "financial_ratios",
        "cagr_kpis",
        "peer_percentiles",
        "company_health_scores",
    ]

    counts = {}

    try:
        with get_db_connection() as connection:
            for table in tables:
                try:
                    result = connection.execute(
                        f"SELECT COUNT(*) FROM {table}"
                    ).fetchone()

                    counts[table] = result[0]

                except sqlite3.Error:
                    counts[table] = None

        return {
            "status": "healthy",
            "database": str(DB_PATH),
            "table_counts": counts,
            "uptime_seconds": round(time.time() - START_TIME, 2),
            "version": app.version,
        }

    except sqlite3.Error as error:
        return {
            "status": "unhealthy",
            "error": str(error),
        }
