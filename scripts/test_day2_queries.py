"""Execute the ten analytical SQL queries and write row-count and preview results."""
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/db/bluestock_mf.db"
QUERY_FILE = ROOT / "sql/queries.sql"
REPORT = ROOT / "reports/day2_sql_query_test.txt"

if not DB.exists():
    raise FileNotFoundError("Database file not found.")

sql_text = QUERY_FILE.read_text(encoding="utf-8-sig")

# Split the SQL file into complete statements.
statements = []
buffer = ""

for line in sql_text.splitlines():
    buffer += line + "\n"
    if sqlite3.complete_statement(buffer):
        if buffer.strip():
            statements.append(buffer.strip())
        buffer = ""

if buffer.strip():
    raise ValueError("The final SQL statement may be incomplete.")

results = [
    "BLUESTOCK DAY 2 - SQL QUERY TEST REPORT",
    "=" * 55,
    f"Queries found: {len(statements)}",
    ""
]

if len(statements) != 10:
    raise ValueError(f"Expected 10 queries, found {len(statements)}.")

with sqlite3.connect(DB) as conn:
    conn.execute("PRAGMA foreign_keys = ON")

    for i, sql in enumerate(statements, start=1):
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description]

        results.append(f"QUERY {i}: PASS")
        results.append(f"Returned rows: {len(rows)}")
        results.append(f"Columns: {', '.join(columns)}")
        results.append("Preview:")

        for row in rows[:3]:
            results.append(str(row))

        results.append("")

REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text("\n".join(results), encoding="utf-8")

print("\n".join(results))
print(f"\nReport saved to: {REPORT.resolve()}")
