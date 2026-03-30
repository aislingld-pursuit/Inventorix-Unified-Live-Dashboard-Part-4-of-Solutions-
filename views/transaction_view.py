"""
Check In / Check Out — the main daily-use transaction screen.
Look up item by SKU or Item Number, select qty, commit change to DB + audit log.
"""
import customtkinter as ctk
from tkinter import messagebox
from theme import (BG_DARK, BG_MID, BG_PANEL, ACCENT, GREEN, AMBER, RED,
                   TEXT_PRIMARY, TEXT_MUTED, WHITE, title_label)
import database as db


class TransactionView(ctk.CTkFrame):
    def __init__(self, parent, user, navigate):
        super().__init__(parent, fg_color=BG_DARK)
        self.user = user
        self.navigate = navigate
        self._current_item = None
        self._build()

    # ── Layout ─────────────────────────────────────────────────────────────────
    def _build(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=0, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        title_label(hdr, "📦  Check In / Check Out").pack(side="left", padx=20)

        # Main 2-column layout
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=16)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        # ── LEFT: Item Lookup ──────────────────────────────────────────────────
        left = ctk.CTkFrame(body, fg_color=BG_PANEL, corner_radius=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)

        ctk.CTkLabel(
            left, text="1.  Find Item",
            font=ctk.CTkFont("Arial", 14, "bold"),
            text_color=ACCENT
        ).pack(anchor="w", padx=20, pady=(16, 4))

        ctk.CTkLabel(
            left, text="Enter SKU or Item Number:",
            font=ctk.CTkFont("Arial", 12), text_color=TEXT_MUTED
        ).pack(anchor="w", padx=20)

        search_row = ctk.CTkFrame(left, fg_color="transparent")
        search_row.pack(fill="x", padx=20, pady=6)

        self.lookup_var = ctk.StringVar()
        self.lookup_entry = ctk.CTkEntry(
            search_row, textvariable=self.lookup_var,
            placeholder_text="e.g. SMP-MKTB0000005888SAMPLE",
            height=40, font=ctk.CTkFont("Arial", 12),
            fg_color=BG_DARK, border_color=ACCENT, corner_radius=6
        )
        self.lookup_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(
            search_row, text="Find", width=70, height=40,
            fg_color=ACCENT, font=ctk.CTkFont("Arial", 12, "bold"),
            command=self._lookup
        ).pack(side="left")
        self.lookup_entry.bind("<Return>", lambda e: self._lookup())

        # Item detail card
        self.detail_frame = ctk.CTkFrame(left, fg_color=BG_MID, corner_radius=8)
        self.detail_frame.pack(fill="x", padx=20, pady=(8, 4))
        self._detail_labels = {}
        fields = [
            ("sku",             "SKU"),
            ("item_number",     "Item Number"),
            ("collection",      "Collection"),
            ("gts_description", "Description"),
            ("new_bin",         "Bin Location"),
            ("qty",             "Current QTY"),
            ("overflow_rack",   "Overflow Rack?"),
            ("order_number",    "Order #"),
            ("notes",           "Notes"),
        ]
        for key, label in fields:
            row = ctk.CTkFrame(self.detail_frame, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=2)
            ctk.CTkLabel(
                row, text=label + ":", width=120, anchor="w",
                font=ctk.CTkFont("Arial", 11), text_color=TEXT_MUTED
            ).pack(side="left")
            lbl = ctk.CTkLabel(
                row, text="—", anchor="w",
                font=ctk.CTkFont("Arial", 11, "bold"),
                text_color=TEXT_PRIMARY
            )
            lbl.pack(side="left", fill="x", expand=True)
            self._detail_labels[key] = lbl

        self.detail_frame.pack_forget()  # hide until item found

        # ── RIGHT: Transaction Form ────────────────────────────────────────────
        right = ctk.CTkFrame(body, fg_color=BG_PANEL, corner_radius=10)
        right.grid(row=0, column=1, sticky="nsew")

        ctk.CTkLabel(
            right, text="2.  Record Transaction",
            font=ctk.CTkFont("Arial", 14, "bold"),
            text_color=ACCENT
        ).pack(anchor="w", padx=20, pady=(16, 4))

        # Action selector
        ctk.CTkLabel(
            right, text="Action:",
            font=ctk.CTkFont("Arial", 12), text_color=TEXT_MUTED
        ).pack(anchor="w", padx=20)

        self.action_var = ctk.StringVar(value="check_out")
        action_row = ctk.CTkFrame(right, fg_color="transparent")
        action_row.pack(fill="x", padx=20, pady=6)
        for text, val, color in [
            ("⬆  Check In",     "check_in",   GREEN),
            ("⬇  Check Out",    "check_out",  RED),
            ("⚙  Adjustment",   "adjustment", AMBER),
        ]:
            ctk.CTkRadioButton(
                action_row, text=text, variable=self.action_var, value=val,
                font=ctk.CTkFont("Arial", 12),
                fg_color=color, hover_color=color
            ).pack(side="left", padx=(0, 16))

        # QTY field
        ctk.CTkLabel(
            right, text="Quantity:",
            font=ctk.CTkFont("Arial", 12), text_color=TEXT_MUTED
        ).pack(anchor="w", padx=20, pady=(12, 2))

        self.qty_var = ctk.StringVar(value="1")
        ctk.CTkEntry(
            right, textvariable=self.qty_var,
            height=40, width=120,
            font=ctk.CTkFont("Arial", 14, "bold"),
            fg_color=BG_DARK, border_color=ACCENT, corner_radius=6
        ).pack(anchor="w", padx=20)

        # Reason / notes
        ctk.CTkLabel(
            right, text="Reason / Notes (optional):",
            font=ctk.CTkFont("Arial", 12), text_color=TEXT_MUTED
        ).pack(anchor="w", padx=20, pady=(12, 2))

        self.reason_entry = ctk.CTkEntry(
            right, placeholder_text="e.g. Client showroom pull, damaged…",
            height=40, font=ctk.CTkFont("Arial", 12),
            fg_color=BG_DARK, border_color=ACCENT, corner_radius=6
        )
        self.reason_entry.pack(fill="x", padx=20)

        # Preview label
        self.preview_label = ctk.CTkLabel(
            right, text="", font=ctk.CTkFont("Arial", 12, "bold"),
            text_color=TEXT_MUTED, wraplength=300
        )
        self.preview_label.pack(padx=20, pady=14)

        # Commit button
        self.commit_btn = ctk.CTkButton(
            right, text="✅  COMMIT TRANSACTION", height=48,
            fg_color=GREEN, hover_color="#1E8449",
            font=ctk.CTkFont("Arial", 14, "bold"),
            command=self._commit, state="disabled"
        )
        self.commit_btn.pack(fill="x", padx=20, pady=4)

        ctk.CTkButton(
            right, text="Clear", height=34,
            fg_color=BG_MID, hover_color=BG_DARK,
            font=ctk.CTkFont("Arial", 11),
            command=self._clear
        ).pack(pady=4)

        # Result banner
        self.result_label = ctk.CTkLabel(
            right, text="", font=ctk.CTkFont("Arial", 13, "bold"),
            text_color=GREEN
        )
        self.result_label.pack(pady=8)

        # Bind qty/action changes to update preview
        self.qty_var.trace_add("write", lambda *_: self._update_preview())
        self.action_var.trace_add("write", lambda *_: self._update_preview())

    # ── Logic ──────────────────────────────────────────────────────────────────
    def _lookup(self):
        query = self.lookup_var.get().strip()
        if not query:
            return
        try:
            item = db.get_inventory_by_sku(query)
            if not item:
                # Try item_number
                results = db.get_inventory_by_item_number(query)
                if results:
                    item = results[0]
            if not item:
                messagebox.showwarning("Not Found",
                    f"No item found for:\n{query}")
                return
            self._current_item = dict(item)
            self._populate_detail(self._current_item)
            self.commit_btn.configure(state="normal")
            self._update_preview()
            self.result_label.configure(text="")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _populate_detail(self, item):
        self.detail_frame.pack(fill="x", padx=20, pady=(8, 4))
        for key, lbl in self._detail_labels.items():
            val = item.get(key)
            if key == "overflow_rack":
                val = "YES" if val else "NO"
            elif key == "qty":
                qty = item.get("qty", 0)
                threshold = item.get("low_stock_threshold", 3)
                color = RED if qty == 0 else (AMBER if qty <= threshold else GREEN)
                lbl.configure(text=str(qty), text_color=color)
                continue
            lbl.configure(text=str(val) if val is not None else "—",
                          text_color=TEXT_PRIMARY)

    def _update_preview(self):
        if not self._current_item:
            return
        try:
            qty_change = int(self.qty_var.get())
        except ValueError:
            self.preview_label.configure(text="Enter a valid number.", text_color=AMBER)
            return

        action = self.action_var.get()
        current_qty = self._current_item.get("qty", 0)

        if action == "check_in":
            new_qty = current_qty + qty_change
            verb = f"+{qty_change}"
            color = GREEN
        elif action == "check_out":
            new_qty = current_qty - qty_change
            verb = f"-{qty_change}"
            color = RED
        else:
            new_qty = qty_change  # adjustment sets absolute
            verb = f"→ {qty_change}"
            color = AMBER

        self.preview_label.configure(
            text=f"QTY:  {current_qty}  {verb}  =  {new_qty}",
            text_color=color
        )

    def _commit(self):
        if not self._current_item:
            return
        try:
            qty_change = int(self.qty_var.get())
        except ValueError:
            messagebox.showerror("Error", "Enter a valid quantity.")
            return
        if qty_change <= 0:
            messagebox.showerror("Error", "Quantity must be greater than 0.")
            return

        action    = self.action_var.get()
        current   = self._current_item["qty"]
        item_id   = self._current_item["id"]

        if action == "check_in":
            new_qty = current + qty_change
            delta   = qty_change
        elif action == "check_out":
            new_qty = current - qty_change
            delta   = -qty_change
            if new_qty < 0:
                if not messagebox.askyesno(
                    "Negative QTY",
                    f"This will set QTY to {new_qty}. Continue?"
                ):
                    return
        else:
            new_qty = qty_change
            delta   = qty_change - current

        try:
            db.update_inventory_qty(item_id, new_qty)
            db.log_transaction(
                inventory_id=item_id,
                sku=self._current_item["sku"],
                description=self._current_item.get("gts_description", ""),
                action=action,
                qty_before=current,
                qty_change=delta,
                qty_after=new_qty,
                user_id=self.user["id"],
                username=self.user["username"],
                reason=self.reason_entry.get()
            )
            self._current_item["qty"] = new_qty
            self._populate_detail(self._current_item)
            self._update_preview()
            self.result_label.configure(
                text=f"✅  Transaction saved!  New QTY: {new_qty}",
                text_color=GREEN
            )
            self.reason_entry.delete(0, "end")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _clear(self):
        self._current_item = None
        self.lookup_var.set("")
        self.detail_frame.pack_forget()
        self.commit_btn.configure(state="disabled")
        self.preview_label.configure(text="")
        self.result_label.configure(text="")
        self.qty_var.set("1")
        self.reason_entry.delete(0, "end")
        self.lookup_entry.focus()
