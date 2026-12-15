from pathlib import Path

from extract_load import get_connection

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "transform.sql"

with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute(SQL_FILE.read_text())
print("Transform complete")
