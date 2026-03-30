"""
Inventory Browser — searchable/filterable table of all samples.
Supports inline field edits (bin, notes, order#, overflow, threshold).
"""
import customtkinter as ctk
from tkinter import ttk, messagebox
from theme import (BG_DARK, BG_MID, BG_PANEL, ACCENT, GREEN, AMBER, RED,
                   TEXT_PRIMARY, TEXT_MUTED, WHITE, title_label, primary_button)
import database as db


COLUMNS = [
    ("item_number",     "Item #",        80),
    ("sku",             "SKU",           180),
    ("collection",      "Collection",    110),
    ("gts_description", "Description",   300),
    ("new_bin",         "Bin",           80),
    ("qty",             "QTY",           55),
    ("overflow_rack",   "Overflow?",     75),
    ("order_number",    "Order #",       100),
    ("notes",           "Notes",         120),
]


class InventoryView(ctk.CTkFrame):
    def __init__(self, parent, user, navigate):
        super().__init__(parent, fg_color=BG_DARK)
        self.user = user
        self.navigate = navigate
        self._build()
        self.load_data()

    # ── Layout ─────────────────────────────────────────────────────────────────
    def _build(self):
        # Header bar
        hdr = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=0, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        title_label(hdr, "📋  Inventory Browser").pack(side="left", padx=20, pady=14)

        # Filter bar
        fbar = ctk.CTkFrame(self, fg_color=BG_MID, corner_radius=0, height=52)
        fbar.pack(fill="x")
        fbar.pack_propagate(False)

        self.search_var = ctk.StringVar()
        srch = ctk.CTkEntry(
            fbar, textvariable=self.search_var,
            placeholder_text="🔍  Search SKU, description, bin…",
            width=280, height=34, font=ctk.CTkFont("Arial", 12),
            fg_color=BG_DARK, border_color=ACCENT, corner_radius=6
        )
        srch.pack(side="left", padx=(16, 8), pady=9)
        srch.bind("<Return>", lambda e: self.load_data())

        self.coll_var = ctk.StringVar(value="All")
        self.coll_menu = ctk.CTkOptionMenu(
            fbar, variable=self.coll_var,
            values=["All"], width=150, height=34,
            fg_color=BG_DARK, button_color=ACCENT,
            font=ctk.CTkFont("Arial", 12),
            command=lambda _: self.load_data()
        )
        self.coll_menu.pack(side="left", padx=4, pady=9)

        self.status_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            fbar, variable=self.status_var,
            values=["All", "In Stock", "Low Stock", "Out of Stock", "Overflow"],
            width=140, height=34,
            fg_color=BG_DARK, button_color=ACCENT,
            font=ctk.CTkFont("Arial", 12),
            command=lambda _: self.load_data()
        ).pack(side="left", padx=4, pady=9)

        primary_button(fbar, "Search", self.load_data, width=90).pack(
            side="left", padx=4, pady=9
        )

        self.count_label = ctk.CTkLabel(
            fbar, text="", font=ctk.CTkFont("Arial", 11), text_color=TEXT_MUTED
        )
        self.count_label.pack(side="right", padx=16)

        if self.user["role"] in ("admin", "coordinator"):
            ctk.CTkButton(
                fbar, text="✏️  Edit Selected", width=120, height=34,
                fg_color="#6C3483", hover_color="#5B2C6F",
                font=ctk.CTkFont("Arial", 11, "bold"),
                command=self._open_edit
            ).pack(side="right", padx=4, pady=9)

        # Treeview
        tree_frame = ctk.CTkFrame(self, fg_color=BG_DARK)
        tree_frame.pack(fill="both", expand=True, padx=12, pady=(8, 12))

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Inv.Treeview",
                        background=BG_MID, foreground=TEXT_PRIMARY,
                        rowheight=24, fieldbackground=BG_MID,
                        font=("Arial", 11))
        style.configure("Inv.Treeview.Heading",
                        background=BG_PANEL, foreground=WHITE,
                        font=("Arial", 11, "bold"), relief="flat")
        style.map("Inv.Treeview",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", WHITE)])

        self.tree = ttk.Treeview(
            tree_frame, style="Inv.Treeview",
            columns=[c[0] for c in COLUMNS], show="headings",
            selectmode="browse"
        )
        for col_id, col_label, col_w in COLUMNS:
            self.tree.heading(col_id, text=col_label,
                              command=lambda c=col_id: self._sort(c))
            self.tree.column(col_id, width=col_w, minwidth=40)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical",
                            command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal",
                            command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.tree.tag_configure("oos",  background="#3D1515", foreground=RED)
        self.tree.tag_configure("low",  background="#3D300A", foreground=AMBER)
        self.tree.tag_configure("good", background=BG_MID,    foreground=TEXT_PRIMARY)
        self.tree.tag_configure("alt",  background="#253545", foreground=TEXT_PRIMARY)
        self.tree.bind("<Double-1>", lambda e: self._open_edit())

        self._rows = []   # cache of dicts for sorting
        self._sort_col = None
        self._sort_asc = True

    # ── Data ───────────────────────────────────────────────────────────────────
    def load_data(self, _=None):
        try:
            colls = db.get_collections()
            cur = self.coll_var.get()
            self.coll_menu.configure(values=colls)
            if cur not in colls:
                self.coll_var.set("All")
        except Exception:
            pass

        try:
            rows = db.get_inventory(
                search=self.search_var.get(),
                collection=self.coll_var.get(),
                status=self.status_var.get(),
                limit=1000
            )
            self._rows = [dict(r) for r in rows]
            self._render_rows(self._rows)
            self.count_label.configure(text=f"{len(rows)} items")
        except Exception as e:
            messagebox.showerror("Database Error", str(e))

    def _render_rows(self, rows):
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(rows):
            overflow_text = "YES" if r.get("overflow_rack") else "NO"
            values = (
                r.get("item_number") or "",
                r.get("sku") or "",
                r.get("collection") or "",
                (r.get("gts_description") or "")[:80],
                r.get("new_bin") or "",
                r.get("qty") or 0,
                overflow_text,
                r.get("order_number") or "",
                r.get("notes") or "",
            )
            qty = r.get("qty") or 0
            threshold = r.get("low_stock_threshold", 3)
            if qty == 0:
                tag = "oos"
            elif qty <= threshold:
                tag = "low"
            elif i % 2 == 0:
                tag = "good"
            else:
                tag = "alt"
            self.tree.insert("", "end", iid=str(i), values=values, tags=(tag,))

    def _sort(self, col):
        if self._sort_col == col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col
            self._sort_asc = True
        reverse = not self._sort_asc
        try:
            self._rows.sort(
                key=lambda r: (r.get(col) or ""),
                reverse=reverse
            )
        except Exception:
            pass
        self._render_rows(self._rows)

    def _open_edit(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Edit", "Select a row first.")
            return
        idx = int(sel[0])
        item = self._rows[idx]
        EditDialog(self, item, self.user, on_save=self.load_data)


# ── Edit dialog ────────────────────────────────────────────────────────────────
class EditDialog(ctk.CTkToplevel):
    def __init__(self, parent, item, user, on_save):
        super().__init__(parent)
        self.item = item
        self.user = user
        self.on_save = on_save
        self.title("Edit Inventory Item")
        self.geometry("520x500")
        self.resizable(False, False)
        self.configure(fg_color=BG_DARK)
        self.grab_set()
        self._build()

    def _build(self):
        ctk.CTkLabel(
            self,
            text=(self.item.get("gts_description") or self.item.get("sku") or "")[:60],
            font=ctk.CTkFont("Arial", 13, "bold"),
            text_color=WHITE, wraplength=460
        ).pack(padx=24, pady=(20, 4), anchor="w")
        ctk.CTkLabel(
            self,
            text=f"SKU: {self.item.get('sku')}   •   Collection: {self.item.get('collection')}",
            font=ctk.CTkFont("Arial", 11),
            text_color=TEXT_MUTED
        ).pack(padx=24, anchor="w")

        form = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=10)
        form.pack(fill="x", padx=20, pady=16)

        def row(label, widget_fn, **kw):
            f = ctk.CTkFrame(form, fg_color="transparent")
            f.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(f, text=label, width=130, anchor="w",
                         font=ctk.CTkFont("Arial", 12),
                         text_color=TEXT_MUTED).pack(side="left")
            w = widget_fn(f, **kw)
            w.pack(side="left", fill="x", expand=True)
            return w

        self.bin_var = ctk.StringVar(value=self.item.get("new_bin") or "")
        self.bin_e = row("New Bin", ctk.CTkEntry,
                         textvariable=self.bin_var, height=32,
                         fg_color=BG_DARK, border_color=ACCENT)

        self.qty_var = ctk.StringVar(value=str(self.item.get("qty") or 0))
        self.qty_e = row("QTY", ctk.CTkEntry,
                         textvariable=self.qty_var, height=32,
                         fg_color=BG_DARK, border_color=ACCENT)

        self.overflow_var = ctk.StringVar(
            value="YES" if self.item.get("overflow_rack") else "NO"
        )
        row("Overflow Rack?", ctk.CTkOptionMenu,
            variable=self.overflow_var, values=["YES", "NO"],
            fg_color=BG_DARK, button_color=ACCENT)

        self.order_var = ctk.StringVar(value=self.item.get("order_number") or "")
        row("Order #", ctk.CTkEntry,
            textvariable=self.order_var, height=32,
            fg_color=BG_DARK, border_color=ACCENT)

        self.notes_var = ctk.StringVar(value=self.item.get("notes") or "")
        row("Notes", ctk.CTkEntry,
            textvariable=self.notes_var, height=32,
            fg_color=BG_DARK, border_color=ACCENT)

        self.threshold_var = ctk.StringVar(
            value=str(self.item.get("low_stock_threshold") or 3)
        )
        row("Low Stock Alert ≤", ctk.CTkEntry,
            textvariable=self.threshold_var, height=32,
            fg_color=BG_DARK, border_color=ACCENT)

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(pady=12)
        ctk.CTkButton(
            btn_row, text="Save Changes", width=160, height=38,
            fg_color=GREEN, hover_color="#1E8449",
            font=ctk.CTkFont("Arial", 12, "bold"),
            command=self._save
        ).pack(side="left", padx=8)
        ctk.CTkButton(
            btn_row, text="Cancel", width=120, height=38,
            fg_color=BG_PANEL,
            font=ctk.CTkFont("Arial", 12),
            command=self.destroy
        ).pack(side="left", padx=8)

    def _save(self):
        try:
            new_qty = int(self.qty_var.get())
            threshold = int(self.threshold_var.get())
        except ValueError:
            messagebox.showerror("Error", "QTY and threshold must be numbers.")
            return
        fields = {
            "new_bin": self.bin_var.get(),
            "qty": new_qty,
            "overflow_rack": self.overflow_var.get() == "YES",
            "order_number": self.order_var.get(),
            "notes": self.notes_var.get(),
            "low_stock_threshold": threshold,
        }
        try:
            db.update_inventory_fields(self.item["id"], fields)
            messagebox.showinfo("Saved", "Item updated successfully.")
            self.on_save()
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))
