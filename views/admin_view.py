"""Admin panel — create users, manage roles, enable/disable accounts."""
import customtkinter as ctk
from tkinter import ttk, messagebox
import bcrypt
from theme import (BG_DARK, BG_MID, BG_PANEL, ACCENT, GREEN, RED,
                   TEXT_PRIMARY, TEXT_MUTED, WHITE, title_label)
import database as db


class AdminView(ctk.CTkFrame):
    def __init__(self, parent, user, navigate):
        super().__init__(parent, fg_color=BG_DARK)
        self.user = user
        self.navigate = navigate
        self._build()
        self.load_users()

    def _build(self):
        hdr = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=0, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        title_label(hdr, "⚙️  Admin  —  User Management").pack(
            side="left", padx=20
        )

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=16)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=2)

        # ── LEFT: New User Form ────────────────────────────────────────────────
        form = ctk.CTkFrame(body, fg_color=BG_PANEL, corner_radius=10)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        ctk.CTkLabel(
            form, text="Create New User",
            font=ctk.CTkFont("Arial", 14, "bold"),
            text_color=ACCENT
        ).pack(anchor="w", padx=20, pady=(16, 8))

        def field(label, var, placeholder="", show=""):
            ctk.CTkLabel(form, text=label,
                         font=ctk.CTkFont("Arial", 12), text_color=TEXT_MUTED
                         ).pack(anchor="w", padx=20, pady=(8, 2))
            e = ctk.CTkEntry(form, textvariable=var, height=36,
                             placeholder_text=placeholder, show=show,
                             fg_color=BG_DARK, border_color=ACCENT, corner_radius=6)
            e.pack(fill="x", padx=20)
            return e

        self.new_display = ctk.StringVar()
        self.new_user    = ctk.StringVar()
        self.new_pass    = ctk.StringVar()
        self.new_role    = ctk.StringVar(value="coordinator")

        field("Display Name",  self.new_display, "Full Name")
        field("Username",      self.new_user,    "firstname.lastname")
        field("Password",      self.new_pass,    "Min 6 characters", show="•")

        ctk.CTkLabel(form, text="Role",
                     font=ctk.CTkFont("Arial", 12), text_color=TEXT_MUTED
                     ).pack(anchor="w", padx=20, pady=(8, 2))
        ctk.CTkOptionMenu(
            form, variable=self.new_role,
            values=["coordinator", "viewer", "admin"],
            fg_color=BG_DARK, button_color=ACCENT,
            font=ctk.CTkFont("Arial", 12)
        ).pack(fill="x", padx=20)

        self.form_msg = ctk.CTkLabel(
            form, text="", font=ctk.CTkFont("Arial", 11), text_color=GREEN
        )
        self.form_msg.pack(pady=6)

        ctk.CTkButton(
            form, text="➕  Create User", height=40,
            fg_color=GREEN, hover_color="#1E8449",
            font=ctk.CTkFont("Arial", 12, "bold"),
            command=self._create_user
        ).pack(fill="x", padx=20, pady=(0, 20))

        # ── RIGHT: User Table ──────────────────────────────────────────────────
        right = ctk.CTkFrame(body, fg_color=BG_PANEL, corner_radius=10)
        right.grid(row=0, column=1, sticky="nsew")

        ctk.CTkLabel(
            right, text="All Users",
            font=ctk.CTkFont("Arial", 14, "bold"),
            text_color=ACCENT
        ).pack(anchor="w", padx=20, pady=(16, 8))

        tree_wrap = ctk.CTkFrame(right, fg_color="transparent")
        tree_wrap.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        style = ttk.Style()
        style.configure("Adm.Treeview",
                        background=BG_MID, foreground=TEXT_PRIMARY,
                        rowheight=26, fieldbackground=BG_MID,
                        font=("Arial", 11))
        style.configure("Adm.Treeview.Heading",
                        background=BG_DARK, foreground=WHITE,
                        font=("Arial", 11, "bold"), relief="flat")
        style.map("Adm.Treeview",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", WHITE)])

        cols = [
            ("display_name", "Name",      130),
            ("username",     "Username",  130),
            ("role",         "Role",       90),
            ("is_active",    "Active?",    70),
            ("last_login",   "Last Login",140),
        ]
        self.tree = ttk.Treeview(
            tree_wrap, style="Adm.Treeview",
            columns=[c[0] for c in cols], show="headings"
        )
        for col_id, col_label, col_w in cols:
            self.tree.heading(col_id, text=col_label)
            self.tree.column(col_id, width=col_w)

        vsb = ttk.Scrollbar(tree_wrap, orient="vertical",
                            command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.tag_configure("active",   foreground=GREEN)
        self.tree.tag_configure("inactive", foreground=RED)

        btn_row = ctk.CTkFrame(right, fg_color="transparent")
        btn_row.pack(pady=8)

        ctk.CTkButton(
            btn_row, text="Deactivate User", width=160, height=36,
            fg_color=RED, hover_color="#922B21",
            font=ctk.CTkFont("Arial", 11, "bold"),
            command=lambda: self._set_active(False)
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_row, text="Re-activate User", width=160, height=36,
            fg_color=GREEN, hover_color="#1E8449",
            font=ctk.CTkFont("Arial", 11, "bold"),
            command=lambda: self._set_active(True)
        ).pack(side="left", padx=8)

        self._users = []

    def load_users(self):
        try:
            users = db.get_all_users()
            self._users = [dict(u) for u in users]
            self.tree.delete(*self.tree.get_children())
            for u in self._users:
                last = u.get("last_login")
                last_str = last.strftime("%Y-%m-%d %H:%M") if last else "Never"
                values = (
                    u["display_name"], u["username"],
                    u["role"].title(),
                    "Yes" if u["is_active"] else "No",
                    last_str
                )
                tag = "active" if u["is_active"] else "inactive"
                self.tree.insert("", "end", values=values, tags=(tag,))
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _create_user(self):
        display = self.new_display.get().strip()
        uname   = self.new_user.get().strip().lower()
        pw      = self.new_pass.get()
        role    = self.new_role.get()

        if not display or not uname or not pw:
            self.form_msg.configure(text="All fields required.", text_color=RED)
            return
        if len(pw) < 6:
            self.form_msg.configure(text="Password min 6 characters.", text_color=RED)
            return
        try:
            pw_hash = bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()
            db.create_user(uname, display, pw_hash, role)
            self.form_msg.configure(text=f"✅ User '{uname}' created.", text_color=GREEN)
            self.new_display.set("")
            self.new_user.set("")
            self.new_pass.set("")
            self.load_users()
        except Exception as e:
            self.form_msg.configure(text=str(e), text_color=RED)

    def _set_active(self, active: bool):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Select a user first.")
            return
        idx = self.tree.index(sel[0])
        user = self._users[idx]
        if user["id"] == self.user["id"]:
            messagebox.showwarning("Warning", "You cannot deactivate your own account.")
            return
        try:
            db.toggle_user_active(user["id"], active)
            self.load_users()
        except Exception as e:
            messagebox.showerror("Error", str(e))
