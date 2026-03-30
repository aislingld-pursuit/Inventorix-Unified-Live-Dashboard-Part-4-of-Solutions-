"""
NYC Showroom — Unified Inventory Tracker
Entry point. Run: python main.py
"""
import sys
import os

# Ensure app root is on the path (important for PyInstaller)
if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS  # noqa
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, BASE_DIR)

from app import _launch_login

if __name__ == "__main__":
    _launch_login()
