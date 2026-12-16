
"""API endpoints for company annual report documents."""

from fastapi import APIRouter, HTTPException, Query

from src.api.database import get_db_connection

router = APIRouter(tags=["Documents"])


@router.get("/documents")
def list_documents(
    ticker: str | None = Query(default=None),
    year: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
):
    """List annual report document records with optional filters."""
    connection = get_db_connection()

    try:
        query = """
            SELECT
                d.id,
                d.company_id AS ticker,
                c.company_name,
                d.year,
                d.annual_report,
                d.source_excel_row,
                d.source_file
            FROM documents d
            LEFT JOIN companies c ON c.id = d.company_id
            WHERE 1 = 1
        """
        params = []

        if ticker:
            query += " AND UPPER(d.company_id) = UPPER(?)"
            params.append(ticker)

        if year is not None:
            query += " AND d.year = ?"
            params.append(year)

        query += " ORDER BY d.company_id, d.year DESC LIMIT ?"
        params.append(limit)

        rows = connection.execute(query, params).fetchall()

        return {
            "count": len(rows),
            "documents": [dict(row) for row in rows],
        }

    finally:
        connection.close()


@router.get("/documents/{document_id}")
def get_document(document_id: int):
    """Get one annual report record by its database ID."""
    connection = get_db_connection()

    try:
        row = connection.execute(
            """
            SELECT
                d.id,
                d.company_id AS ticker,
                c.company_name,
                d.year,
                d.annual_report,
                d.source_excel_row,
                d.source_file
            FROM documents d
            LEFT JOIN companies c ON c.id = d.company_id
            WHERE d.id = ?
            """,
            (document_id,),
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Document ID {document_id} not found.",
            )

        return dict(row)

    finally:
        connection.close()
