"""Copy orders from raw into the shop schema one day at a time.

shop mimics a live order system. Rerunning a day replaces it, so no duplicates.

Usage:
    python ingestion/load_daily.py 2017-01-05
    python ingestion/load_daily.py 2017-01-05 2017-01-31
"""

import os
import sys
from datetime import date, timedelta
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql

PROJECT_DIR = Path(__file__).resolve().parent.parent
CHILD_TABLES = ["order_items", "order_payments", "order_reviews"]
TABLES = ["orders"] + CHILD_TABLES


def setup(cur):
    cur.execute("CREATE SCHEMA IF NOT EXISTS shop")
    for name in TABLES:
        cur.execute(
            sql.SQL("CREATE TABLE IF NOT EXISTS {} (LIKE {})").format(
                sql.Identifier("shop", name), sql.Identifier("raw", name)
            )
        )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS shop.load_log (
            load_date  DATE PRIMARY KEY,
            order_count INTEGER NOT NULL,
            loaded_at  TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )


def load_day(cur, day):
    day_orders = """
        SELECT order_id FROM raw.orders
        WHERE LEFT(order_purchase_timestamp, 10) = %s
    """
    # Delete then insert, so a rerun cannot create duplicates.
    # Items, payments and reviews arrive with their order (a simplification).
    for name in CHILD_TABLES + ["orders"]:
        target = sql.Identifier("shop", name)
        source = sql.Identifier("raw", name)
        where = sql.SQL("WHERE order_id IN (" + day_orders + ")")
        cur.execute(
            sql.SQL("DELETE FROM {} {}").format(target, where), (day.isoformat(),)
        )
        cur.execute(
            sql.SQL("INSERT INTO {} SELECT * FROM {} {}").format(target, source, where),
            (day.isoformat(),),
        )

    count = cur.rowcount  # orders is processed last
    cur.execute(
        """
        INSERT INTO shop.load_log (load_date, order_count) VALUES (%s, %s)
        ON CONFLICT (load_date)
        DO UPDATE SET order_count = EXCLUDED.order_count, loaded_at = now()
        """,
        (day, count),
    )
    return count


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit("Usage: python ingestion/load_daily.py START_DATE [END_DATE]")
    start = date.fromisoformat(sys.argv[1])
    end = date.fromisoformat(sys.argv[-1])
    if end < start:
        sys.exit("END_DATE is before START_DATE")

    load_dotenv(PROJECT_DIR / ".env")
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="olist",
        user="postgres",
        password=os.getenv("DB_PASSWORD"),
    )
    try:
        with conn, conn.cursor() as cur:
            setup(cur)
        day = start
        while day <= end:
            with conn, conn.cursor() as cur:  # one transaction per day
                count = load_day(cur, day)
            print(f"{day}  {count:>5} orders")
            day += timedelta(days=1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()