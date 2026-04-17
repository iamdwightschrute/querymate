"""
Generic CSV to SQLite converter.
Drop any CSV into data/ and run:
    python csv_to_db.py data/yourfile.csv

It will create data/yourfile.db with one table matching the CSV.
For multiple CSVs that belong together, pass them all:
    python csv_to_db.py data/orders.csv data/customers.csv --db data/mystore.db
"""

import sqlite3
import csv
import sys
import re
from pathlib import Path


def guess_type(values):
    """Look at sample values and guess if a column is INTEGER, REAL, or TEXT."""
    int_count = 0
    float_count = 0
    total = 0

    for v in values:
        if v is None or v.strip() == '':
            continue
        total += 1
        cleaned = v.strip().replace(',', '')
        try:
            int(cleaned)
            int_count += 1
            continue
        except ValueError:
            pass
        try:
            float(cleaned)
            float_count += 1
        except ValueError:
            pass

    if total == 0:
        return "TEXT"
    if int_count == total:
        return "INTEGER"
    if int_count + float_count == total:
        return "REAL"
    return "TEXT"


def clean_column_name(name):
    """Make column names SQL-friendly."""
    cleaned = re.sub(r'[^\w]', '_', name.strip())
    cleaned = re.sub(r'_+', '_', cleaned).strip('_').lower()
    return cleaned


def load_csv_to_db(csv_path, db_path=None, table_name=None):
    """Load a single CSV into a SQLite database."""
    csv_path = Path(csv_path)

    if not csv_path.exists():
        print(f"  ❌ File not found: {csv_path}")
        return

    if db_path is None:
        db_path = csv_path.with_suffix('.db')

    if table_name is None:
        table_name = clean_column_name(csv_path.stem)

    # Read the CSV
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        print(f"  ❌ No data in {csv_path.name}")
        return

    # Clean column names
    original_cols = list(rows[0].keys())
    clean_cols = [clean_column_name(c) for c in original_cols]

    # Guess column types from first 100 rows
    sample = rows[:100]
    col_types = {}
    for orig, clean in zip(original_cols, clean_cols):
        values = [r[orig] for r in sample]
        col_types[clean] = guess_type(values)

    # Create the database
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Build CREATE TABLE
    col_defs = ", ".join(f"{c} {col_types[c]}" for c in clean_cols)
    cur.execute(f"DROP TABLE IF EXISTS {table_name}")
    cur.execute(f"CREATE TABLE {table_name} ({col_defs})")

    # Insert rows
    placeholders = ", ".join(["?"] * len(clean_cols))
    for r in rows:
        values = []
        for orig, clean in zip(original_cols, clean_cols):
            val = r[orig].strip() if r[orig] else None
            if val and col_types[clean] == "INTEGER":
                try:
                    val = int(val.replace(',', ''))
                except ValueError:
                    val = None
            elif val and col_types[clean] == "REAL":
                try:
                    val = float(val.replace(',', ''))
                except ValueError:
                    val = None
            values.append(val)
        cur.execute(f"INSERT INTO {table_name} VALUES ({placeholders})", values)

    conn.commit()

    # Summary
    cur.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cur.fetchone()[0]
    print(f"  ✅ {table_name} → {count:,} rows, {len(clean_cols)} columns → {db_path}")

    conn.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("\nUsage:")
        print("  python csv_to_db.py data/yourfile.csv")
        print("  python csv_to_db.py data/file1.csv data/file2.csv --db data/combined.db")
        sys.exit(1)

    # Parse arguments
    csv_files = []
    db_path = None
    i = 1
    while i < len(sys.argv):
        if sys.argv[i] == "--db" and i + 1 < len(sys.argv):
            db_path = sys.argv[i + 1]
            i += 2
        else:
            csv_files.append(sys.argv[i])
            i += 1

    print("\n🔄 Converting CSV to SQLite...\n")

    if db_path and len(csv_files) > 1:
        # Multiple CSVs into one database
        for csv_file in csv_files:
            load_csv_to_db(csv_file, db_path=db_path)
    else:
        # Each CSV gets its own database
        for csv_file in csv_files:
            load_csv_to_db(csv_file, db_path=db_path)

    print("\n✅ Done! Run 'python src/cli.py' to start querying.\n")
    