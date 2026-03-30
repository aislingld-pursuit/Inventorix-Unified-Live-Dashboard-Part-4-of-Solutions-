"""
Shared theme constants and reusable widget helpers.
All views import from here to stay consistent.
"""
import customtkinter as ctk

# ── Color palette ─────────────────────────────────────────────────────────────
BG_DARK      = "#1B2A3B"
BG_MID       = "#22364A"
BG_PANEL     = "#2C3E50"
ACCENT       = "#2980B9"
ACCENT_HOVER = "#3498DB"
GREEN        = "#27AE60"
AMBER        = "#F39C12"
RED          = "#E74C3C"
TEXT_PRIMARY = "#ECF0F1"
TEXT_MUTED   = "#95A5A6"
TEXT_DARK    = "#2C3E50"
WHITE        = "#FFFFFF"
SIDEBAR_W    = 200

# ── App-wide CTk settings ─────────────────────────────────────────────────────
def apply_theme():
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")


# ── Reusable widgets ──────────────────────────────────────────────────────────

def title_label(parent, text, size=20):
    return ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont("Arial", size, "bold"),
        text_color=TEXT_PRIMARY
    )


def section_label(parent, text):
    return ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont("Arial", 13, "bold"),
        text_color=TEXT_MUTED
    )


def primary_button(parent, text, command, width=140):
    return ctk.CTkButton(
        parent, text=text, command=command,
        width=width, height=36,
        fg_color=ACCENT, hover_color=ACCENT_HOVER,
        font=ctk.CTkFont("Arial", 12, "bold"),
        corner_radius=6
    )


def danger_button(parent, text, command, width=140):
    return ctk.CTkButton(
        parent, text=text, command=command,
        width=width, height=36,
        fg_color=RED, hover_color="#C0392B",
        font=ctk.CTkFont("Arial", 12, "bold"),
        corner_radius=6
    )


def success_button(parent, text, command, width=140):
    return ctk.CTkButton(
        parent, text=text, command=command,
        width=width, height=36,
        fg_color=GREEN, hover_color="#1E8449",
        font=ctk.CTkFont("Arial", 12, "bold"),
        corner_radius=6
    )


def kpi_card(parent, title, value, color, row, col):
    """A single KPI tile inside a grid parent."""
    frame = ctk.CTkFrame(parent, fg_color=color, corner_radius=10)
    frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
    ctk.CTkLabel(
        frame, text=str(value),
        font=ctk.CTkFont("Arial", 32, "bold"),
        text_color=WHITE
    ).pack(pady=(18, 2))
    ctk.CTkLabel(
        frame, text=title,
        font=ctk.CTkFont("Arial", 11, "bold"),
        text_color=WHITE
    ).pack(pady=(0, 18))
    return frame


def status_color(qty, threshold=3):
    if qty == 0:
        return RED
    if qty <= threshold:
        return AMBER
    return GREEN
