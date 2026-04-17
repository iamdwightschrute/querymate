"""
Read the database schema and format it for the LLM.
The LLM needs to know what tables exist, what columns they have,
and what the data looks like — so it can write correct SQL.
"""

import sqlite3
from pathlib import Path


def get_schema_description(db_path):
    """
    Connect to the database, read every table's structure,
    and return a big text string describing it all.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Get all table names
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cur.fetchall()]

    schema_parts = []

    for table in tables:
        # Get column info for this table
        cur.execute(f"PRAGMA table_info({table})")
        columns = cur.fetchall()

        # Get foreign keys
        cur.execute(f"PRAGMA foreign_key_list({table})")
        fks = cur.fetchall()

        # Get row count
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        row_count = cur.fetchone()[0]

        # Get 3 sample rows so the LLM can see real data
        cur.execute(f"SELECT * FROM {table} LIMIT 3")
        sample_rows = cur.fetchall()
        col_names = [c[1] for c in columns]

        # Build the description for this table
        block = f"TABLE: {table} ({row_count:,} rows)\n"
        block += "COLUMNS:\n"

        for col in columns:
            cid, name, dtype, notnull, default, pk = col
            parts = [f"    {name} {dtype}"]
            if pk:
                parts.append("PRIMARY KEY")
            if notnull and not pk:
                parts.append("NOT NULL")
            block += " ".join(parts) + "\n"

        if fks:
            block += "FOREIGN KEYS:\n"
            for fk in fks:
                block += f"    {fk[3]} -> {fk[2]}({fk[4]})\n"

        block += f"SAMPLE DATA ({', '.join(col_names)}):\n"
        for row in sample_rows:
            block += f"    {row}\n"

        schema_parts.append(block)

    conn.close()
    return "\n".join(schema_parts)


# If you run this file directly, it prints the schema
if __name__ == "__main__":
    db = Path(__file__).parent.parent / "data" / "blackfriday.db"
    if db.exists():
        print(get_schema_description(db))
    else:
        print("Database not found. Run load_data.py first.")






