"""Load the Olist CSV files into the raw schema of the olist database.

Safe to rerun: each table is emptied and reloaded in a single transaction.
"""

import csv
import os
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"


def read_header_and_count(path):
    """Return the column names and number of data rows in a CSV file."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = sum(1 for _ in reader)
    return header, rows


def table_name(path):
    """olist_orders_dataset.csv -> orders"""
    return path.stem.removeprefix("olist_").removesuffix("_dataset")


def load_file(conn, path):
    header, expected = read_header_and_count(path)
    name = table_name(path)
    table = sql.Identifier("raw", name)
    columns = sql.SQL(", ").join(sql.Identifier(c) for c in header)
    definitions = sql.SQL(", ").join(
        sql.SQL("{} TEXT").format(sql.Identifier(c)) for c in header
    )

    # "with conn" commits on success and rolls back on any error
    with conn, conn.cursor() as cur:
        cur.execute(
            sql.SQL("CREATE TABLE IF NOT EXISTS {} ({})").format(table, definitions)
        )
        cur.execute(sql.SQL("TRUNCATE TABLE {}").format(table))

        copy = sql.SQL(
            "COPY {} ({}) FROM STDIN WITH (FORMAT csv, HEADER true)"
        ).format(table, columns)
        with path.open(encoding="utf-8-sig", newline="") as f:
            cur.copy_expert(copy.as_string(conn), f)

        cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(table))
        loaded = cur.fetchone()[0]
        if loaded != expected:
            raise ValueError(f"{name}: file has {expected} rows, table has {loaded}")

    print(f"OK  raw.{name:<35} {loaded:>9,} rows")


def main():
    load_dotenv(PROJECT_DIR / ".env")

    files = sorted(DATA_DIR.glob("*.csv"))
    if len(files) != 9:
        sys.exit(f"Expected 9 CSV files in {DATA_DIR}, found {len(files)}")

    password = os.getenv("DB_PASSWORD")
    if not password:
        sys.exit(f"DB_PASSWORD is missing. Add it to {PROJECT_DIR / '.env'}")

    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="olist",
        user="postgres",
        password=password,
    )
    try:
        conn.set_client_encoding("UTF8")
        with conn, conn.cursor() as cur:
            cur.execute("CREATE SCHEMA IF NOT EXISTS raw")
        for path in files:
            load_file(conn, path)
    finally:
        conn.close()

    print("All files loaded.")


if __name__ == "__main__":
    main()