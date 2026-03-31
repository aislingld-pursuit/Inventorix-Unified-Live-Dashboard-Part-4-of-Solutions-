"""
Demo mode data layer — reads NYC_Showroom.xlsx into memory.
Provides the same interface as connection.py with no DB required.
Write operations (check in/out, edits) update in-memory state only.
"""
import os
import datetime

# ── Load Excel once at import time ────────────────────────────────────────────
_XLSX = os.path.join(os.path.dirname(os.path.dirname(__file__)), "NYC_Showroom.xlsx")

_inventory: list[dict] = []
_transactions: list[dict] = []

_DEMO_USER = {
    "id": 0,
    "username": "demo",
    "display_name": "Demo User",
    "role": "admin",
    "password_hash": "",
    "is_active": True,
    "last_login": None,
}


def _extract_collection(desc: str) -> str:
    """Replicate the Excel formula: first word after the first '-' in description."""
    if not desc:
        return "Other"
    parts = desc.split("-", 1)
    if len(parts) < 2:
        return "Other"
    after_dash = parts[1].strip()
    words = after_dash.split()
    return words[0] if words else "Other"


def _load():
    global _inventory
    if _inventory:
        return
    try:
        import openpyxl
        wb = openpyxl.load_workbook(_XLSX, data_only=True)
        ws = wb["SAMPLE ROOM"]
    except Exception as e:
        raise RuntimeError(f"Could not load demo data from NYC_Showroom.xlsx: {e}")

    items = []
    for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=1):
        sku = row[1]
        if not sku or not isinstance(sku, str):
            continue
        raw_qty = row[5]
        try:
            qty = int(raw_qty) if raw_qty is not None else 0
        except (ValueError, TypeError):
            qty = 0

        desc = row[3] or ""
        overflow_raw = row[6]
        overflow = overflow_raw == "Y" or overflow_raw is True

        items.append({
            "id":                idx,
            "item_number":       str(row[0]) if row[0] is not None else "",
            "sku":               sku,
            "collection":        _extract_collection(desc),
            "gts_description":   desc,
            "new_bin":           row[4] or "",
            "qty":               qty,
            "overflow_rack":     overflow,
            "order_number":      str(row[7]) if row[7] is not None else "",
            "notes":             row[8] or "",
            "low_stock_threshold": 2,
        })

    _inventory = items


# ── AUTH ──────────────────────────────────────────────────────────────────────

def get_user_by_username(username: str):
    if username.strip().lower() == "demo":
        return dict(_DEMO_USER)
    return None


def update_last_login(user_id: int):
    pass


def create_user(username, display_name, password_hash, role="coordinator"):
    return -1


def get_all_users():
    return [dict(_DEMO_USER)]


def toggle_user_active(user_id: int, active: bool):
    pass


# ── INVENTORY ─────────────────────────────────────────────────────────────────

def get_inventory(search="", collection="", status="", limit=500, offset=0):
    _load()
    results = _inventory

    if search:
        s = search.lower()
        results = [
            r for r in results
            if s in (r["sku"] or "").lower()
            or s in (r["gts_description"] or "").lower()
            or s in (r["item_number"] or "").lower()
            or s in (r["new_bin"] or "").lower()
        ]

    if collection and collection != "All":
        results = [r for r in results if r["collection"] == collection]

    if status == "In Stock":
        results = [r for r in results if r["qty"] > 0]
    elif status == "Low Stock":
        results = [r for r in results if 0 < r["qty"] <= r["low_stock_threshold"]]
    elif status == "Out of Stock":
        results = [r for r in results if r["qty"] == 0]
    elif status == "Overflow":
        results = [r for r in results if r["overflow_rack"]]

    results = sorted(results, key=lambda r: (r["collection"], r["gts_description"]))
    return results[offset: offset + limit]


def get_inventory_by_sku(sku: str):
    _load()
    for item in _inventory:
        if item["sku"] == sku:
            return item
    return None


def get_inventory_by_item_number(item_number: str):
    _load()
    return [r for r in _inventory if r["item_number"] == item_number]


def get_collections():
    _load()
    seen = set()
    for item in _inventory:
        if item["collection"]:
            seen.add(item["collection"])
    return ["All"] + sorted(seen)


def get_kpis():
    _load()
    total     = len(_inventory)
    in_stock  = sum(1 for r in _inventory if r["qty"] > 0)
    low_stock = sum(1 for r in _inventory if 0 < r["qty"] <= r["low_stock_threshold"])
    oos       = sum(1 for r in _inventory if r["qty"] == 0)
    overflow  = sum(1 for r in _inventory if r["overflow_rack"])
    total_qty = sum(r["qty"] for r in _inventory)
    return {
        "total":       total,
        "in_stock":    in_stock,
        "low_stock":   low_stock,
        "out_of_stock": oos,
        "overflow":    overflow,
        "total_qty":   total_qty,
    }


def update_inventory_qty(inventory_id: int, new_qty: int):
    _load()
    for item in _inventory:
        if item["id"] == inventory_id:
            item["qty"] = new_qty
            return


def update_inventory_fields(inventory_id: int, fields: dict):
    _load()
    allowed = {"new_bin", "overflow_rack", "order_number", "notes",
               "low_stock_threshold", "qty"}
    for item in _inventory:
        if item["id"] == inventory_id:
            for k, v in fields.items():
                if k in allowed:
                    item[k] = v
            return


def get_low_stock_items(limit=50):
    _load()
    results = [r for r in _inventory if 0 < r["qty"] <= r["low_stock_threshold"]]
    results.sort(key=lambda r: r["qty"])
    return results[:limit]


def get_oos_items(limit=50):
    _load()
    results = [r for r in _inventory if r["qty"] == 0]
    results.sort(key=lambda r: (r["collection"], r["gts_description"]))
    return results[:limit]


# ── TRANSACTIONS ──────────────────────────────────────────────────────────────

def log_transaction(inventory_id, sku, description, action,
                    qty_before, qty_change, qty_after,
                    user_id, username, reason=""):
    _transactions.append({
        "id":              len(_transactions) + 1,
        "inventory_id":    inventory_id,
        "sku":             sku,
        "gts_description": description,
        "action":          action,
        "qty_before":      qty_before,
        "qty_change":      qty_change,
        "qty_after":       qty_after,
        "performed_by":    user_id,
        "username":        username,
        "reason":          reason,
        "created_at":      datetime.datetime.now(),
    })


def get_transactions(search="", action="", username="", limit=200):
    results = list(_transactions)

    if search:
        s = search.lower()
        results = [
            r for r in results
            if s in (r["sku"] or "").lower()
            or s in (r["gts_description"] or "").lower()
        ]
    if action and action != "All":
        results = [r for r in results if r["action"] == action]
    if username and username != "All":
        results = [r for r in results if r["username"] == username]

    results.sort(key=lambda r: r["created_at"], reverse=True)
    return results[:limit]


def get_transaction_usernames():
    seen = {r["username"] for r in _transactions if r.get("username")}
    return ["All"] + sorted(seen)


# ── MISC ──────────────────────────────────────────────────────────────────────

def test_connection() -> tuple[bool, str]:
    return True, "Demo Mode"
