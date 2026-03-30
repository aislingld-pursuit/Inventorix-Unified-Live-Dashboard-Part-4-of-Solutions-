"""
Database connection pool and all query helpers.
Uses psycopg2 with a simple connection-per-call pattern safe for desktop apps.
"""
import os
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

_DB_URL = os.getenv("DATABASE_URL", "")


def get_conn():
    """Return a fresh psycopg2 connection."""
    if not _DB_URL:
        raise RuntimeError(
            "DATABASE_URL not set.\n"
            "Edit the .env file and add your Supabase connection string."
        )
    return psycopg2.connect(_DB_URL, cursor_factory=psycopg2.extras.RealDictCursor)


def test_connection() -> tuple[bool, str]:
    try:
        conn = get_conn()
        conn.close()
        return True, "Connected"
    except Exception as e:
        return False, str(e)


# ── AUTH ──────────────────────────────────────────────────────────────────────

def get_user_by_username(username: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM users WHERE username = %s AND is_active = TRUE",
                (username.strip().lower(),)
            )
            return cur.fetchone()


def update_last_login(user_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET last_login = NOW() WHERE id = %s", (user_id,)
            )
        conn.commit()


def create_user(username, display_name, password_hash, role="coordinator"):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO users (username, display_name, password_hash, role)
                   VALUES (%s, %s, %s, %s) RETURNING id""",
                (username.strip().lower(), display_name, password_hash, role)
            )
            new_id = cur.fetchone()["id"]
        conn.commit()
    return new_id


def get_all_users():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, display_name, role, is_active, last_login "
                "FROM users ORDER BY display_name"
            )
            return cur.fetchall()


def toggle_user_active(user_id: int, active: bool):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET is_active = %s WHERE id = %s", (active, user_id)
            )
        conn.commit()


# ── INVENTORY ─────────────────────────────────────────────────────────────────

def get_inventory(search="", collection="", status="", limit=500, offset=0):
    """Flexible inventory fetch with optional filters."""
    where, params = ["1=1"], []

    if search:
        where.append(
            "(sku ILIKE %s OR gts_description ILIKE %s "
            "OR item_number ILIKE %s OR new_bin ILIKE %s)"
        )
        like = f"%{search}%"
        params += [like, like, like, like]

    if collection and collection != "All":
        where.append("collection = %s")
        params.append(collection)

    if status == "In Stock":
        where.append("qty > 0")
    elif status == "Low Stock":
        where.append("qty > 0 AND qty <= low_stock_threshold")
    elif status == "Out of Stock":
        where.append("qty = 0")
    elif status == "Overflow":
        where.append("overflow_rack = TRUE")

    sql = (
        f"SELECT * FROM inventory WHERE {' AND '.join(where)} "
        f"ORDER BY collection, gts_description "
        f"LIMIT %s OFFSET %s"
    )
    params += [limit, offset]

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def get_inventory_by_sku(sku: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM inventory WHERE sku = %s", (sku,))
            return cur.fetchone()


def get_inventory_by_item_number(item_number: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM inventory WHERE item_number = %s", (item_number,)
            )
            return cur.fetchall()


def get_collections():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT collection FROM inventory "
                "WHERE collection IS NOT NULL ORDER BY collection"
            )
            return ["All"] + [r["collection"] for r in cur.fetchall()]


def get_kpis():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    COUNT(*)                                           AS total,
                    COUNT(*) FILTER (WHERE qty > 0)                   AS in_stock,
                    COUNT(*) FILTER (WHERE qty > 0
                                     AND qty <= low_stock_threshold)   AS low_stock,
                    COUNT(*) FILTER (WHERE qty = 0)                   AS out_of_stock,
                    COUNT(*) FILTER (WHERE overflow_rack = TRUE)       AS overflow,
                    SUM(qty)                                           AS total_qty
                FROM inventory
            """)
            return cur.fetchone()


def update_inventory_qty(inventory_id: int, new_qty: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE inventory SET qty = %s WHERE id = %s",
                (new_qty, inventory_id)
            )
        conn.commit()


def update_inventory_fields(inventory_id: int, fields: dict):
    """Update arbitrary fields dict on an inventory row."""
    allowed = {"new_bin", "overflow_rack", "order_number", "notes",
                "low_stock_threshold", "qty"}
    cols = {k: v for k, v in fields.items() if k in allowed}
    if not cols:
        return
    set_clause = ", ".join(f"{k} = %s" for k in cols)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE inventory SET {set_clause} WHERE id = %s",
                list(cols.values()) + [inventory_id]
            )
        conn.commit()


def get_low_stock_items(limit=50):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM inventory "
                "WHERE qty > 0 AND qty <= low_stock_threshold "
                "ORDER BY qty ASC LIMIT %s",
                (limit,)
            )
            return cur.fetchall()


def get_oos_items(limit=50):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM inventory WHERE qty = 0 "
                "ORDER BY collection, gts_description LIMIT %s",
                (limit,)
            )
            return cur.fetchall()


# ── TRANSACTIONS ──────────────────────────────────────────────────────────────

def log_transaction(inventory_id, sku, description, action,
                    qty_before, qty_change, qty_after,
                    user_id, username, reason=""):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO transactions
                   (inventory_id, sku, gts_description, action,
                    qty_before, qty_change, qty_after,
                    performed_by, username, reason)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (inventory_id, sku, description, action,
                 qty_before, qty_change, qty_after,
                 user_id, username, reason)
            )
        conn.commit()


def get_transactions(search="", action="", username="", limit=200):
    where, params = ["1=1"], []
    if search:
        like = f"%{search}%"
        where.append("(sku ILIKE %s OR gts_description ILIKE %s)")
        params += [like, like]
    if action and action != "All":
        where.append("action = %s")
        params.append(action)
    if username and username != "All":
        where.append("username = %s")
        params.append(username)
    sql = (
        f"SELECT * FROM transactions WHERE {' AND '.join(where)} "
        f"ORDER BY created_at DESC LIMIT %s"
    )
    params.append(limit)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def get_transaction_usernames():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT username FROM transactions "
                "WHERE username IS NOT NULL ORDER BY username"
            )
            return ["All"] + [r["username"] for r in cur.fetchall()]
