"""Dashboard — live KPIs, low-stock alerts, OOS items."""
import customtkinter as ctk
from theme import (BG_DARK, BG_MID, BG_PANEL, ACCENT, GREEN, AMBER, RED,
                   TEXT_PRIMARY, TEXT_MUTED, WHITE, kpi_card, title_label)
import database as db


class DashboardView(ctk.CTkFrame):
    def __init__(self, parent, user, navigate):
        super().__init__(parent, fg_color=BG_DARK)
        self.user = user
        self.navigate = navigate
        self._build()
        self.refresh()

    def _build(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=0, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        title_label(hdr, "📊  Live Dashboard").pack(side="left", padx=20, pady=14)
        ctk.CTkButton(
            hdr, text="↻  Refresh", width=100, height=32,
            fg_color=ACCENT, font=ctk.CTkFont("Arial", 11, "bold"),
            command=self.refresh
        ).pack(side="right", padx=16, pady=12)

        # KPI grid
        self.kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.kpi_frame.pack(fill="x", padx=20, pady=(18, 0))
        for c in range(5):
            self.kpi_frame.columnconfigure(c, weight=1)

        # Alerts scroll area
        alerts_row = ctk.CTkFrame(self, fg_color="transparent")
        alerts_row.pack(fill="both", expand=True, padx=20, pady=14)
        alerts_row.columnconfigure(0, weight=1)
        alerts_row.columnconfigure(1, weight=1)

        # Low stock panel
        self.low_frame = self._alert_panel(alerts_row, "⚠️  Low Stock Items", AMBER, 0)
        # OOS panel
        self.oos_frame = self._alert_panel(alerts_row, "🚨  Out of Stock", RED, 1)

    def _alert_panel(self, parent, title, color, col):
        outer = ctk.CTkFrame(parent, fg_color=BG_PANEL, corner_radius=10)
        outer.grid(row=0, column=col, sticky="nsew", padx=(0 if col else 0, 8 if col == 0 else 0), pady=0, ipadx=0)
        ctk.CTkLabel(
            outer, text=title,
            font=ctk.CTkFont("Arial", 13, "bold"),
            text_color=color
        ).pack(anchor="w", padx=16, pady=(12, 6))
        scroll = ctk.CTkScrollableFrame(outer, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        return scroll

    def refresh(self):
        try:
            kpis = db.get_kpis()
            self._render_kpis(kpis)
            self._render_alerts()
        except Exception as e:
            self._show_error(str(e))

    def _render_kpis(self, k):
        for w in self.kpi_frame.winfo_children():
            w.destroy()
        cards = [
            ("Total Samples", k["total"],       ACCENT),
            ("In Stock",      k["in_stock"],     GREEN),
            ("Low Stock",     k["low_stock"],    AMBER),
            ("Out of Stock",  k["out_of_stock"], RED),
            ("Overflow Rack", k["overflow"],     "#8E44AD"),
        ]
        for col, (title, val, color) in enumerate(cards):
            kpi_card(self.kpi_frame, title, val or 0, color, 0, col)

    def _render_alerts(self):
        for w in self.low_frame.winfo_children():
            w.destroy()
        for w in self.oos_frame.winfo_children():
            w.destroy()

        low_items = db.get_low_stock_items(40)
        oos_items = db.get_oos_items(40)

        def row(parent, item, badge_color, badge_text):
            f = ctk.CTkFrame(parent, fg_color=BG_MID, corner_radius=6)
            f.pack(fill="x", pady=2)
            # Badge
            b = ctk.CTkLabel(
                f, text=badge_text, width=40,
                font=ctk.CTkFont("Arial", 10, "bold"),
                text_color=WHITE,
                fg_color=badge_color, corner_radius=4
            )
            b.pack(side="left", padx=(8, 6), pady=6)
            # Description
            desc = (item.get("gts_description") or item.get("sku") or "—")[:55]
            ctk.CTkLabel(
                f, text=desc,
                font=ctk.CTkFont("Arial", 11),
                text_color=TEXT_PRIMARY,
                anchor="w"
            ).pack(side="left", fill="x", expand=True, pady=6)
            # Bin
            ctk.CTkLabel(
                f, text=item.get("new_bin") or "",
                font=ctk.CTkFont("Arial", 10),
                text_color=TEXT_MUTED, width=70
            ).pack(side="right", padx=8)

        for item in low_items:
            row(self.low_frame, item, AMBER, f"  {item['qty']}  ")

        for item in oos_items:
            row(self.oos_frame, item, RED, " OOS ")

        if not low_items:
            ctk.CTkLabel(self.low_frame, text="✅ All items sufficiently stocked",
                         text_color=GREEN).pack(pady=20)
        if not oos_items:
            ctk.CTkLabel(self.oos_frame, text="✅ No out-of-stock items",
                         text_color=GREEN).pack(pady=20)

    def _show_error(self, msg):
        for w in self.kpi_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(
            self.kpi_frame,
            text=f"⚠️ Database error: {msg}",
            text_color=RED
        ).pack(pady=20)
