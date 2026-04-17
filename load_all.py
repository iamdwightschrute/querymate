"""
Universal data loader for QueryMate.
Converts all CSV files in data/ into SQLite databases.
Run once: python load_all.py
"""

import sqlite3
import csv
import os
import re


def clean_price(price_str):
    if not price_str:
        return None
    cleaned = re.sub(r'[^\d.]', '', price_str)
    return float(cleaned) if cleaned else None


def clean_number(val):
    if not val:
        return None
    cleaned = val.replace(',', '').strip()
    try:
        return int(float(cleaned))
    except ValueError:
        return None


def clean_float(val):
    if not val or val.strip() == '':
        return None
    try:
        return float(val.strip().replace('%', ''))
    except ValueError:
        return None


def load_blackfriday():
    csv_path = "data/BlackFriday.csv"
    if not os.path.exists(csv_path):
        print("  ⏭ BlackFriday.csv not found, skipping")
        return

    with open(csv_path, "r") as f:
        rows = list(csv.DictReader(f))

    conn = sqlite3.connect("data/blackfriday.db")
    cur = conn.cursor()

    cur.executescript("""
        DROP TABLE IF EXISTS transactions;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS customers;

        CREATE TABLE customers (
            user_id         INTEGER PRIMARY KEY,
            gender          TEXT NOT NULL,
            age_group       TEXT NOT NULL,
            occupation      INTEGER NOT NULL,
            city_category   TEXT NOT NULL,
            stay_years      TEXT NOT NULL,
            marital_status  INTEGER NOT NULL
        );

        CREATE TABLE products (
            product_id      TEXT PRIMARY KEY,
            category_1      INTEGER,
            category_2      INTEGER,
            category_3      INTEGER
        );

        CREATE TABLE transactions (
            transaction_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL REFERENCES customers(user_id),
            product_id      TEXT NOT NULL REFERENCES products(product_id),
            purchase_amount INTEGER NOT NULL
        );
    """)

    customers = {}
    for r in rows:
        uid = int(r["User_ID"])
        if uid not in customers:
            customers[uid] = (
                uid, r["Gender"], r["Age"], int(r["Occupation"]),
                r["City_Category"], r["Stay_In_Current_City_Years"],
                int(r["Marital_Status"]),
            )
    cur.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?,?)", customers.values())

    products = {}
    for r in rows:
        pid = r["Product_ID"]
        if pid not in products:
            cat2 = int(r["Product_Category_2"]) if r["Product_Category_2"] else None
            cat3 = int(r["Product_Category_3"]) if r["Product_Category_3"] else None
            products[pid] = (pid, int(r["Product_Category_1"]), cat2, cat3)
    cur.executemany("INSERT INTO products VALUES (?,?,?,?)", products.values())

    transactions = [
        (int(r["User_ID"]), r["Product_ID"], int(r["Purchase"]))
        for r in rows
    ]
    cur.executemany(
        "INSERT INTO transactions (user_id, product_id, purchase_amount) VALUES (?,?,?)",
        transactions,
    )

    conn.commit()
    print(f"  ✅ blackfriday.db → {len(customers):,} customers, {len(products):,} products, {len(transactions):,} transactions")
    conn.close()


def load_netflix():
    titles_path = "data/Netflix-titles.csv"
    credits_path = "data/Netflix-credits.csv"

    if not os.path.exists(titles_path) or not os.path.exists(credits_path):
        print("  ⏭ Netflix CSVs not found, skipping")
        return

    with open(titles_path, "r", encoding="utf-8") as f:
        titles = list(csv.DictReader(f))

    with open(credits_path, "r", encoding="utf-8") as f:
        credits_data = list(csv.DictReader(f))

    conn = sqlite3.connect("data/netflix.db")
    cur = conn.cursor()

    cur.executescript("""
        DROP TABLE IF EXISTS credits;
        DROP TABLE IF EXISTS titles;

        CREATE TABLE titles (
            id                  TEXT PRIMARY KEY,
            title               TEXT NOT NULL,
            type                TEXT NOT NULL,
            description         TEXT,
            release_year        INTEGER,
            age_certification   TEXT,
            runtime             INTEGER,
            genres              TEXT,
            production_countries TEXT,
            seasons             INTEGER,
            imdb_id             TEXT,
            imdb_score          REAL,
            imdb_votes          INTEGER,
            tmdb_popularity     REAL,
            tmdb_score          REAL
        );

        CREATE TABLE credits (
            credit_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id   INTEGER NOT NULL,
            title_id    TEXT NOT NULL REFERENCES titles(id),
            name        TEXT NOT NULL,
            character   TEXT,
            role        TEXT NOT NULL
        );
    """)

    for t in titles:
        cur.execute(
            "INSERT INTO titles VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                t["id"], t["title"], t["type"], t["description"],
                clean_number(t["release_year"]),
                t["age_certification"] or None,
                clean_number(t["runtime"]),
                t["genres"], t["production_countries"],
                clean_number(t["seasons"]),
                t["imdb_id"] or None,
                clean_float(t["imdb_score"]),
                clean_number(t["imdb_votes"]),
                clean_float(t["tmdb_popularity"]),
                clean_float(t["tmdb_score"]),
            ),
        )

    for c in credits_data:
        cur.execute(
            "INSERT INTO credits (person_id, title_id, name, character, role) VALUES (?,?,?,?,?)",
            (
                int(c["person_id"]),
                c["id"],
                c["name"],
                c["character"] or None,
                c["role"],
            ),
        )

    conn.commit()
    print(f"  ✅ netflix.db → {len(titles):,} titles, {len(credits_data):,} credits")
    conn.close()


def load_amazon():
    csv_path = "data/amazon.csv"
    if not os.path.exists(csv_path):
        print("  ⏭ amazon.csv not found, skipping")
        return

    with open(csv_path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    conn = sqlite3.connect("data/amazon.db")
    cur = conn.cursor()

    cur.executescript("""
        DROP TABLE IF EXISTS reviews;
        DROP TABLE IF EXISTS products;

        CREATE TABLE products (
            product_id          TEXT PRIMARY KEY,
            product_name        TEXT NOT NULL,
            category            TEXT,
            main_category       TEXT,
            sub_category        TEXT,
            discounted_price    REAL,
            actual_price        REAL,
            discount_percentage REAL,
            rating              REAL,
            rating_count        INTEGER,
            about_product       TEXT
        );

        CREATE TABLE reviews (
            review_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id      TEXT NOT NULL REFERENCES products(product_id),
            user_id         TEXT,
            user_name       TEXT,
            review_title    TEXT,
            review_content  TEXT
        );
    """)

    products_seen = set()
    for r in rows:
        pid = r["product_id"]
        if pid in products_seen:
            continue
        products_seen.add(pid)

        category_full = r.get("category", "")
        parts = category_full.split("|") if category_full else []
        main_cat = parts[0] if len(parts) > 0 else None
        sub_cat = parts[1] if len(parts) > 1 else None

        cur.execute(
            "INSERT INTO products VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                pid,
                r["product_name"],
                category_full,
                main_cat,
                sub_cat,
                clean_price(r["discounted_price"]),
                clean_price(r["actual_price"]),
                clean_float(r.get("discount_percentage", "").replace("%", "")),
                clean_float(r["rating"]),
                clean_number(r["rating_count"]),
                r["about_product"],
            ),
        )

    review_count = 0
    for r in rows:
        pid = r["product_id"]
        user_ids = r.get("user_id", "").split(",")
        user_names = r.get("user_name", "").split(",")
        review_titles = r.get("review_title", "").split(",")
        review_contents = r.get("review_content", "").split(",")

        for i in range(len(user_ids)):
            uid = user_ids[i].strip() if i < len(user_ids) else None
            uname = user_names[i].strip() if i < len(user_names) else None
            rtitle = review_titles[i].strip() if i < len(review_titles) else None
            rcontent = review_contents[i].strip() if i < len(review_contents) else None

            if uid:
                cur.execute(
                    "INSERT INTO reviews (product_id, user_id, user_name, review_title, review_content) VALUES (?,?,?,?,?)",
                    (pid, uid, uname, rtitle, rcontent),
                )
                review_count += 1

    conn.commit()
    print(f"  ✅ amazon.db → {len(products_seen):,} products, {review_count:,} reviews")
    conn.close()


if __name__ == "__main__":
    print("\n🔄 Loading all datasets...\n")
    load_blackfriday()
    load_netflix()
    load_amazon()
    print("\n✅ All done! Run 'python src/cli.py' to start querying.\n")