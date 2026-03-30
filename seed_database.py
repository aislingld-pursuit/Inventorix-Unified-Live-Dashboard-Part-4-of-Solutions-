"""
seed_database.py
================
Run this ONCE to:
  1. Apply schema.sql to your Supabase/PostgreSQL database
  2. Import all rows from NYC_Showroom.xlsx → inventory table

Usage:
    python seed_database.py --excel path/to/NYC_Showroom.xlsx

Requirements: psycopg2-binary, pandas, openpyxl, python-dotenv
"""

import argparse
import os
import sys

import pandas as pd
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()


def get_conn():
    url = os.getenv("DATABASE_URL", "")
    if not url:
        sys.exit("❌  DATABASE_URL not set in .env file.")
    return psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)


def apply_schema(conn):
    schema_path = os.path.join(os.path.dirname(__file__), "database", "schema.sql")
    with open(schema_path, "r") as f:
        sql = f.read()
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()
    print("✅  Schema applied.")


def seed_inventory(conn, excel_path: str):
    print(f"📂  Reading: {excel_path}")
    df = pd.read_excel(excel_path, sheet_name="SAMPLE ROOM", header=1)

    # Rename columns to match schema
    df.columns = [
        "item_number",
        "sku",
        "collection",
        "gts_description",
        "new_bin",
        "qty",
        "overflow_rack",
        "order_number",
        "notes",
        "c9",
        "c10",
        "c11",
        "c12",
        "c13",
    ]

    df = df[
        [
            "item_number",
            "sku",
            "collection",
            "gts_description",
            "new_bin",
            "qty",
            "overflow_rack",
            "order_number",
            "notes",
        ]
    ].copy()

    # Clean up
    df["qty"] = pd.to_numeric(df["qty"], errors="coerce").fillna(0).astype(int)
    df["new_bin"] = df["new_bin"].apply(lambda x: str(x)[:60] if pd.notna(x) else None)
    df["overflow_rack"] = df["overflow_rack"].apply(
        lambda x: str(x).strip().upper() == "Y" if pd.notna(x) else False
    )
    df["item_number"] = df["item_number"].apply(
        lambda x: str(int(x)) if pd.notna(x) and str(x) != "nan" else None
    )
    for col in [
        "sku",
        "collection",
        "gts_description",
        "new_bin",
        "order_number",
        "notes",
    ]:
        df[col] = df[col].where(pd.notna(df[col]), None)

    # Drop rows with no SKU
    df = df[df["sku"].notna()].copy()

    total = len(df)
    print(f"📊  {total} rows to insert…")

    insert_sql = """
        INSERT INTO inventory
            (item_number, sku, collection, gts_description,
             new_bin, qty, overflow_rack, order_number, notes)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (sku) DO UPDATE SET
            item_number     = EXCLUDED.item_number,
            collection      = EXCLUDED.collection,
            gts_description = EXCLUDED.gts_description,
            new_bin         = EXCLUDED.new_bin,
            qty             = EXCLUDED.qty,
            overflow_rack   = EXCLUDED.overflow_rack,
            order_number    = EXCLUDED.order_number,
            notes           = EXCLUDED.notes
    """

    rows = [
        (
            row["item_number"],
            row["sku"],
            row["collection"],
            row["gts_description"],
            row["new_bin"],
            int(row["qty"]),
            bool(row["overflow_rack"]),
            row["order_number"],
            row["notes"],
        )
        for _, row in df.iterrows()
    ]

    with conn.cursor() as cur:
        psycopg2.extras.execute_batch(cur, insert_sql, rows, page_size=200)
    conn.commit()
    print(f"✅  {total} inventory rows seeded (upserted).")


def main():
    parser = argparse.ArgumentParser(description="Seed NYC Showroom database")
    parser.add_argument(
        "--excel", default="NYC_Showroom.xlsx", help="Path to NYC_Showroom.xlsx"
    )
    args = parser.parse_args()

    if not os.path.exists(args.excel):
        sys.exit(f"❌  File not found: {args.excel}")

    conn = get_conn()
    try:
        apply_schema(conn)
        seed_inventory(conn, args.excel)
        print("\n🎉  Database ready. You can now run main.py")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
