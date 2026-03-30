"""Transaction History — full audit log with filters."""
import customtkinter as ctk
from tkinter import ttk
from theme import (BG_DARK, BG_MID, BG_PANEL, ACCENT, GREEN, AMBER, RED,
                   TEXT_PRIMARY, TEXT_MUTED, WHITE, title_label)
import database as db


class HistoryView(ctk.CTkFrame):
    def __init__(self, parent, user, navigate):
        super().__init__(parent, fg_color=BG_DARK)
        self.user = user
        self.navigate = navigate
        self._build()
        self.load_data()

    def _build(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=0, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        title_label(hdr, "📜  Transaction History").pack(side="left", padx=20)

        # Filter bar
        fbar = ctk.CTkFrame(self, fg_color=BG_MID, corner_radius=0, height=52)
        fbar.pack(fill="x")
        fbar.pack_propagate(False)

        self.search_var = ctk.StringVar()
        srch = ctk.CTkEntry(
            fbar, textvariable=self.search_var,
            placeholder_text="🔍  Search SKU or description…",
            width=260, height=34, font=ctk.CTkFont("Arial", 12),
            fg_color=BG_DARK, border_color=ACCENT, corner_radius=6
        )
        srch.pack(side="left", padx=(16, 8), pady=9)
        srch.bind("<Return>", lambda e: self.load_data())

        self.action_var = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            fbar, variable=self.action_var,
            values=["All", "check_in", "check_out", "adjustment"],
            width=140, height=34,
            fg_color=BG_DARK, button_color=ACCENT,
            font=ctk.CTkFont("Arial", 12),
            command=lambda _: self.load_data()
        ).pack(side="left", padx=4, pady=9)

        self.user_var = ctk.StringVar(value="All")
        self.user_menu = ctk.CTkOptionMenu(
            fbar, variable=self.user_var,
            values=["All"], width=140, height=34,
            fg_color=BG_DARK, button_color=ACCENT,
            font=ctk.CTkFont("Arial", 12),
            command=lambda _: self.load_data()
        )
        self.user_menu.pack(side="left", padx=4, pady=9)

        ctk.CTkButton(
            fbar, text="↻  Refresh", width=90, height=34,
            fg_color=ACCENT, font=ctk.CTkFont("Arial", 11, "bold"),
            command=self.load_data
        ).pack(side="left", padx=4, pady=9)

        self.count_label = ctk.CTkLabel(
            fbar, text="", font=ctk.CTkFont("Arial", 11), text_color=TEXT_MUTED
        )
        self.count_label.pack(side="right", padx=16)

        # Treeview
        tree_frame = ctk.CTkFrame(self, fg_color=BG_DARK)
        tree_frame.pack(fill="both", expand=True, padx=12, pady=(8, 12))

        style = ttk.Style()
        style.configure("Hist.Treeview",
                        background=BG_MID, foreground=TEXT_PRIMARY,
                        rowheight=24, fieldbackground=BG_MID,
                        font=("Arial", 11))
        style.configure("Hist.Treeview.Heading",
                        background=BG_PANEL, foreground=WHITE,
                        font=("Arial", 11, "bold"), relief="flat")
        style.map("Hist.Treeview",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", WHITE)])

        columns = [
            ("created_at",      "Timestamp",      155),
            ("username",        "User",            110),
            ("action",          "Action",           90),
            ("sku",             "SKU",             180),
            ("gts_description", "Description",     280),
            ("qty_before",      "Before",           60),
            ("qty_change",      "Change",           60),
            ("qty_after",       "After",            60),
            ("reason",          "Reason",          160),
        ]

        self.tree = ttk.Treeview(
            tree_frame, style="Hist.Treeview",
            columns=[c[0] for c in columns], show="headings",
            selectmode="browse"
        )
        for col_id, col_label, col_w in columns:
            self.tree.heading(col_id, text=col_label)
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

        self.tree.tag_configure("in",    background="#0D2B1A", foreground=GREEN)
        self.tree.tag_configure("out",   background="#2B0D0D", foreground=RED)
        self.tree.tag_configure("adj",   background="#2B2200", foreground=AMBER)
        self.tree.tag_configure("alt",   background=BG_PANEL,  foreground=TEXT_PRIMARY)
        self.tree.tag_configure("even",  background=BG_MID,    foreground=TEXT_PRIMARY)

    def load_data(self, _=None):
        try:
            usernames = db.get_transaction_usernames()
            cur = self.user_var.get()
            self.user_menu.configure(values=usernames)
            if cur not in usernames:
                self.user_var.set("All")
        except Exception:
            pass

        try:
            rows = db.get_transactions(
                search=self.search_var.get(),
                action=self.action_var.get(),
                username=self.user_var.get(),
                limit=300
            )
            self.tree.delete(*self.tree.get_children())
            for i, r in enumerate(rows):
                ts = r["created_at"]
                ts_str = ts.strftime("%Y-%m-%d  %H:%M") if ts else ""
                action = r.get("action", "")
                change = r.get("qty_change", 0)
                change_str = f"+{change}" if change >= 0 else str(change)
                values = (
                    ts_str,
                    r.get("username") or "",
                    action.replace("_", " ").title(),
                    r.get("sku") or "",
                    (r.get("gts_description") or "")[:60],
                    r.get("qty_before") if r.get("qty_before") is not None else "—",
                    change_str,
                    r.get("qty_after") if r.get("qty_after") is not None else "—",
                    r.get("reason") or "",
                )
                if action == "check_in":
                    tag = "in"
                elif action == "check_out":
                    tag = "out"
                elif action == "adjustment":
                    tag = "adj"
                elif i % 2 == 0:
                    tag = "even"
                else:
                    tag = "alt"
                self.tree.insert("", "end", values=values, tags=(tag,))

            self.count_label.configure(text=f"{len(rows)} records")
        except Exception as e:
            self.count_label.configure(text=f"Error: {e}", text_color=RED)
