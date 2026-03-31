"""
Main application window.
Renders after successful login — sidebar nav + content area.
"""
import customtkinter as ctk
from theme import (apply_theme, BG_DARK, BG_MID, BG_PANEL, ACCENT,
                   ACCENT_HOVER, GREEN, TEXT_PRIMARY, TEXT_MUTED, WHITE,
                   SIDEBAR_W, RED)
from views import (DashboardView, InventoryView, TransactionView,
                   HistoryView, AdminView)


NAV_ITEMS = [
    ("📊", "Dashboard",   DashboardView),
    ("📋", "Inventory",   InventoryView),
    ("📦", "Check In/Out", TransactionView),
    ("📜", "History",     HistoryView),
]
ADMIN_ITEM = ("⚙️",  "Admin",       AdminView)


class MainApp(ctk.CTkFrame):
    def __init__(self, parent, user: dict):
        super().__init__(parent, fg_color=BG_DARK)
        apply_theme()
        self.user = user
        self._parent = parent
        parent.title(f"NYC Showroom  |  {user['display_name']}")
        parent.geometry("1280x800")
        parent.minsize(1100, 700)
        parent.configure(fg_color=BG_DARK)
        parent.deiconify()

        self._active_btn = None
        self._current_view = None

        self._build_sidebar()
        self._build_content()
        self._navigate("Dashboard")
        self.pack(fill="both", expand=True)

    # ── Sidebar ────────────────────────────────────────────────────────────────
    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(
            self, width=SIDEBAR_W, fg_color=BG_PANEL,
            corner_radius=0
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # App brand
        ctk.CTkLabel(
            self.sidebar, text="NYC\nSHOWROOM",
            font=ctk.CTkFont("Arial", 18, "bold"),
            text_color=WHITE
        ).pack(pady=(28, 4))
        ctk.CTkLabel(
            self.sidebar, text="Inventory Tracker",
            font=ctk.CTkFont("Arial", 10),
            text_color=TEXT_MUTED
        ).pack()
        ctk.CTkFrame(self.sidebar, height=2, fg_color=ACCENT).pack(
            fill="x", padx=20, pady=16
        )

        # Nav buttons
        self._nav_btns = {}
        items = list(NAV_ITEMS)
        if self.user.get("role") == "admin":
            items.append(ADMIN_ITEM)

        for icon, label, _ in items:
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"{icon}  {label}",
                anchor="w", width=SIDEBAR_W - 24,
                height=42, corner_radius=8,
                fg_color="transparent", hover_color=BG_MID,
                font=ctk.CTkFont("Arial", 13),
                text_color=TEXT_MUTED,
                command=lambda l=label: self._navigate(l)
            )
            btn.pack(padx=12, pady=2)
            self._nav_btns[label] = btn

        # Spacer
        ctk.CTkFrame(self.sidebar, fg_color="transparent").pack(
            fill="y", expand=True
        )

        # User info + logout
        ctk.CTkFrame(self.sidebar, height=1, fg_color=BG_MID).pack(fill="x")
        ctk.CTkLabel(
            self.sidebar,
            text=self.user["display_name"],
            font=ctk.CTkFont("Arial", 12, "bold"),
            text_color=TEXT_PRIMARY
        ).pack(pady=(10, 2))
        ctk.CTkLabel(
            self.sidebar,
            text=self.user["role"].title(),
            font=ctk.CTkFont("Arial", 10),
            text_color=TEXT_MUTED
        ).pack()
        ctk.CTkButton(
            self.sidebar, text="Log Out", height=34,
            fg_color=RED, hover_color="#922B21",
            font=ctk.CTkFont("Arial", 11, "bold"),
            command=self._logout
        ).pack(padx=20, pady=14, fill="x")

    # ── Content area ───────────────────────────────────────────────────────────
    def _build_content(self):
        self.content = ctk.CTkFrame(self, fg_color=BG_DARK, corner_radius=0)
        self.content.pack(side="left", fill="both", expand=True)

    def _navigate(self, label: str):
        # Update active button styling
        if self._active_btn:
            self._active_btn.configure(
                fg_color="transparent", text_color=TEXT_MUTED
            )
        btn = self._nav_btns.get(label)
        if btn:
            btn.configure(fg_color=ACCENT, text_color=WHITE)
            self._active_btn = btn

        # Destroy old view
        if self._current_view:
            self._current_view.destroy()

        # Find and instantiate the new view class
        all_items = list(NAV_ITEMS) + [ADMIN_ITEM]
        ViewClass = next(
            (cls for _, l, cls in all_items if l == label), None
        )
        if ViewClass:
            self._current_view = ViewClass(
                self.content, self.user, self._navigate
            )
            self._current_view.pack(fill="both", expand=True)

    def _logout(self):
        self.destroy()
        self._parent.withdraw()
        from views.login_view import LoginView
        login = LoginView(self._parent, lambda u: MainApp(self._parent, u))
        login.protocol("WM_DELETE_WINDOW", lambda: (self._parent.quit(), self._parent.destroy()))


# ── Entry points ───────────────────────────────────────────────────────────────
def _launch_login():
    """Show login window then open main app on success."""
    from views.login_view import LoginView
    app = ctk.CTk()
    app.withdraw()

    def on_success(user):
        login.destroy()
        main = MainApp(app, user)

    def on_close():
        app.quit()
        app.destroy()

    login = LoginView(app, on_success)
    login.protocol("WM_DELETE_WINDOW", on_close)
    app.mainloop()
