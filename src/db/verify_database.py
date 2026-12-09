import sqlite3
from pathlib import Path

DB_PATH = Path("db/nifty100.db")

with sqlite3.connect(DB_PATH) as conn:
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table'
        ORDER BY name
    """)

    tables = cursor.fetchall()

    print("TABLE COUNT:", len(tables))

    for (table,) in tables:
        cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
        count = cursor.fetchone()[0]
        print(f"{table}: {count} rows")

    print("\nIntegrity check:")
    cursor.execute("PRAGMA integrity_check")
    print(cursor.fetchone()[0])