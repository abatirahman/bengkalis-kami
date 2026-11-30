"""main.py – Entry point utama aplikasi Flet 1.1.3 "Bengkalis Kami".

Menjalankan arsitektur modular di app/main.py (kiosk Lembaga Adat Melayu Riau +
Panel Admin CRUD lengkap).
"""
from __future__ import annotations
import flet as ft
from app.config import ASSETS_DIR
from app.main import main

if __name__ == "__main__":
    ft.run(main, assets_dir=str(ASSETS_DIR))
