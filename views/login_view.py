"""Login screen — authenticates user against PostgreSQL users table."""
import customtkinter as ctk
import bcrypt
from theme import (apply_theme, BG_DARK, BG_PANEL, ACCENT, ACCENT_HOVER,
                   TEXT_PRIMARY, TEXT_MUTED, WHITE, RED)
import database as db


class LoginView(ctk.CTkToplevel):
    """Full-window login overlay shown before the main app."""

    def __init__(self, parent, on_success):
        super().__init__(parent)
        apply_theme()
        self.on_success = on_success
        self.title("NYC Showroom — Login")
        self.geometry("420x540")
        self.resizable(False, False)
        self.configure(fg_color=BG_DARK)
        self.grab_set()
        self._build()
        self._after_id = self.after(100, self._check_first_run)

    # ── Layout ─────────────────────────────────────────────────────────────────
    def _build(self):
        # Logo / header
        ctk.CTkLabel(
            self, text="NYC SHOWROOM",
            font=ctk.CTkFont("Arial", 22, "bold"),
            text_color=WHITE
        ).pack(pady=(50, 4))
        ctk.CTkLabel(
            self, text="Unified Inventory Tracker",
            font=ctk.CTkFont("Arial", 13),
            text_color=TEXT_MUTED
        ).pack()

        ctk.CTkFrame(self, height=2, fg_color=ACCENT).pack(
            fill="x", padx=60, pady=24
        )

        # Form
        form = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=12)
        form.pack(padx=40, fill="x")

        ctk.CTkLabel(
            form, text="Username",
            font=ctk.CTkFont("Arial", 12),
            text_color=TEXT_MUTED
        ).pack(anchor="w", padx=24, pady=(20, 2))
        self.username_entry = ctk.CTkEntry(
            form, height=40, placeholder_text="your.name",
            font=ctk.CTkFont("Arial", 13),
            fg_color="#1B2A3B", border_color=ACCENT, corner_radius=6
        )
        self.username_entry.pack(fill="x", padx=24)

        ctk.CTkLabel(
            form, text="Password",
            font=ctk.CTkFont("Arial", 12),
            text_color=TEXT_MUTED
        ).pack(anchor="w", padx=24, pady=(14, 2))
        self.password_entry = ctk.CTkEntry(
            form, height=40, placeholder_text="••••••••",
            show="•", font=ctk.CTkFont("Arial", 13),
            fg_color="#1B2A3B", border_color=ACCENT, corner_radius=6
        )
        self.password_entry.pack(fill="x", padx=24)

        self.error_label = ctk.CTkLabel(
            form, text="", font=ctk.CTkFont("Arial", 11),
            text_color=RED
        )
        self.error_label.pack(pady=(8, 0))

        ctk.CTkButton(
            form, text="SIGN IN", command=self._login,
            height=42, fg_color=ACCENT, hover_color=ACCENT_HOVER,
            font=ctk.CTkFont("Arial", 13, "bold"), corner_radius=6
        ).pack(fill="x", padx=24, pady=(12, 8))

        ctk.CTkButton(
            form, text="▶  Demo Mode (No Login Required)",
            command=self._demo_login,
            height=36, fg_color="#2D4A2D", hover_color="#3A5E3A",
            font=ctk.CTkFont("Arial", 11), corner_radius=6,
            text_color="#7EC87E"
        ).pack(fill="x", padx=24, pady=(0, 24))

        self.password_entry.bind("<Return>", lambda e: self._login())
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus())

        ctk.CTkLabel(
            self, text="Solution 04  •  Inventory Management System",
            font=ctk.CTkFont("Arial", 10),
            text_color=TEXT_MUTED
        ).pack(pady=20)

    # ── Logic ──────────────────────────────────────────────────────────────────
    def _check_first_run(self):
        """If no users exist in DB, create default admin account."""
        try:
            users = db.get_all_users()
            if not users:
                self._seed_admin()
        except Exception:
            pass

    def _seed_admin(self):
        pw_hash = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode()
        try:
            db.create_user("admin", "Administrator", pw_hash, "admin")
            self.error_label.configure(
                text="First run: user=admin  password=admin123",
                text_color=ACCENT
            )
        except Exception:
            pass

    def _demo_login(self):
        db.set_demo_mode(True)
        demo_user = {
            "id": 0,
            "username": "demo",
            "display_name": "Demo User",
            "role": "admin",
        }
        self.after_cancel(self._after_id)
        self.destroy()
        self.on_success(demo_user)

    def _login(self):
        username = self.username_entry.get().strip().lower()
        password = self.password_entry.get().encode()

        if not username or not password:
            self.error_label.configure(text="Please enter username and password.")
            return

        try:
            user = db.get_user_by_username(username)
        except Exception as e:
            self.error_label.configure(text=f"DB error: {e}")
            return

        if not user:
            self.error_label.configure(text="Invalid username or password.")
            return

        if not bcrypt.checkpw(password, user["password_hash"].encode()):
            self.error_label.configure(text="Invalid username or password.")
            return

        db.update_last_login(user["id"])
        self.after_cancel(self._after_id)
        self.destroy()
        self.on_success(dict(user))
