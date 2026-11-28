"""Copy PostgreSQL tables into OLIST.RAW in Snowflake (full refresh)."""

import os
import tempfile
from pathlib import Path

import psycopg2
import snowflake.connector
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent

# Transactions come from the simulated shop; reference tables come from raw.
TABLES = {
    "orders": "shop",
    "order_items": "shop",
    "order_payments": "shop",
    "order_reviews": "shop",
    "customers": "raw",
    "sellers": "raw",
    "products": "raw",
    "geolocation": "raw",
    "product_category_name_translation": "raw",
}


def export_table(pg, schema, table, path):
    """Write a PostgreSQL table to CSV and return (columns, row count)."""
    with pg.cursor() as cur:
        cur.execute(f"SELECT * FROM {schema}.{table} LIMIT 0")
        columns = [c.name for c in cur.description]
        cur.execute(f"SELECT COUNT(*) FROM {schema}.{table}")
        count = cur.fetchone()[0]
        with path.open("w", encoding="utf-8", newline="") as f:
            cur.copy_expert(
                f"COPY {schema}.{table} TO STDOUT WITH (FORMAT csv, HEADER true)", f
            )
    return columns, count


def load_table(cur, table, columns, expected, path):
    definitions = ", ".join(f"{c} STRING" for c in columns)
    cur.execute(f"CREATE TABLE IF NOT EXISTS {table} ({definitions})")
    cur.execute(f"PUT 'file://{path.as_posix()}' @%{table} OVERWRITE = TRUE")

    cur.execute("BEGIN")
    try:
        cur.execute(f"DELETE FROM {table}")
        cur.execute(
            f"""
            COPY INTO {table} FROM @%{table}
            FILE_FORMAT = (TYPE = CSV SKIP_HEADER = 1
                           FIELD_OPTIONALLY_ENCLOSED_BY = '"')
            FORCE = TRUE
            """
        )
        loaded = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if loaded != expected:
            raise ValueError(f"{table}: expected {expected} rows, got {loaded}")
        cur.execute("COMMIT")
    except Exception:
        cur.execute("ROLLBACK")
        raise
    cur.execute(f"REMOVE @%{table}")
    print(f"OK  {table:<35} {loaded:>9,} rows")


def main():
    load_dotenv(PROJECT_DIR / ".env")
    pg = psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="olist",
        user="postgres",
        password=os.environ["DB_PASSWORD"],
    )
    pg.set_client_encoding("UTF8")
    sf = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        private_key_file=str(Path.home() / ".snowflake" / "olist_key.p8"),
        warehouse="OLIST_WH",
        database="OLIST",
        schema="RAW",
    )
    try:
        with tempfile.TemporaryDirectory() as tmp, sf.cursor() as cur:
            for table, schema in TABLES.items():
                path = Path(tmp) / f"{table}.csv"
                columns, count = export_table(pg, schema, table, path)
                load_table(cur, table, columns, count, path)
    finally:
        sf.close()
        pg.close()
    print("Snowflake load complete.")


if __name__ == "__main__":
    main()