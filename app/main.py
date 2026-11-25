"""app/main.py – Entry point aplikasi Flet "Bengkalis Kami"."""
from __future__ import annotations
import os
import sys

# Pastikan root project ada di sys.path agar import database.py lancar
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import flet as ft

from app.config import (WINDOW_TITLE, WINDOW_W, WINDOW_H, WINDOW_MIN_W,
                         WINDOW_MIN_H, KIOSK_FULLSCREEN, ASSETS_DIR, FONTS_DIR)
from ui.theme.colors import BG_CREAM, PRIMARY_TEAL
from ui.components.top_bar import TopBar
from ui.components.idle_guard import IdleGuard, IdleWrapper
from ui.pages.admin_login import AdminLoginOverlay
from app.router import Router
from services.image_service import pregenerate_placeholders


# ── Daftarkan font lokal
FONT_MAP = {
    "PlayfairDisplay":        os.path.join(FONTS_DIR, "PlayfairDisplay.ttf"),
    "PlayfairDisplay-Italic": os.path.join(FONTS_DIR, "PlayfairDisplay-Italic.ttf"),
    "PlusJakartaSans":        os.path.join(FONTS_DIR, "PlusJakartaSans.ttf"),
}


def main(page: ft.Page) -> None:
    # ── Setup halaman
    page.title        = WINDOW_TITLE
    page.bgcolor      = BG_CREAM
    page.padding      = 0
    page.spacing      = 0

    page.window = ft.Window(
        width=WINDOW_W,
        height=WINDOW_H,
        min_width=WINDOW_MIN_W,
        min_height=WINDOW_MIN_H,
        full_screen=KIOSK_FULLSCREEN,
    )

    # ── Daftarkan font (lokal, berjalan offline)
    registered: dict[str, str] = {}
    for name, path in FONT_MAP.items():
        if os.path.isfile(path):
            registered[name] = path
        else:
            print(f"[warn] Font tidak ditemukan: {path}, pakai fallback sistem.")
    if registered:
        page.fonts = registered

    # ── Pre-generate placeholder images
    try:
        pregenerate_placeholders()
    except Exception as e:
        print(f"[warn] Placeholder generation: {e}")

    # ── Layout utama
    # Area konten yang bisa di-scroll
    main_area   = ft.Column(spacing=0, scroll=None,
                              horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    scroll_col  = ft.Column(
        controls=[main_area],
        spacing=0,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    # ── Router (inisialisasi dulu — TopBar dan AdminOverlay butuh referensinya)
    # Placeholder top_bar untuk router; akan diganti setelah TopBar dibuat
    _placeholder_tb = ft.Container()
    router = Router(page, _placeholder_tb, main_area, scroll_col)

    # ── Admin login overlay
    admin_overlay = AdminLoginOverlay(
        page=page,
        on_success=lambda admin: router.go_admin_panel(admin),
    )

    # ── Top bar (sambungkan langsung)
    top_bar = TopBar(
        active_key="beranda",
        on_home=router.go_home,
        on_kategori=router.go_category,
        on_search=router.go_search,
        on_fullscreen=_toggle_fullscreen(page),
        on_admin_login=admin_overlay.show,
    )
    # Sambungkan top_bar ke router
    router._top_bar = top_bar

    # ── Idle guard (kiosk mode)
    idle = IdleGuard(page, on_idle=router.go_home)
    router.set_idle_guard(idle)

    # ── Bungkus konten dengan IdleWrapper
    wrapped_scroll = IdleWrapper(content=scroll_col, idle_guard=idle)

    # ── Pasang ke page
    page.add(
        ft.Column([
            top_bar,
            wrapped_scroll,
        ], spacing=0, expand=True,
           horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    )

    # ── Tampilkan beranda
    router.go_home()

    # ── Keyboard shortcut: F11 fullscreen, Escape kembali
    def on_keyboard(e: ft.KeyboardEvent):
        idle.touch()
        if e.key == "F11":
            _toggle_fullscreen(page)()
        elif e.key == "Escape":
            router.go_back()

    page.on_keyboard_event = on_keyboard

    # ── Resize: rebuild grid
    def on_resize(e):
        idle.touch()
    page.on_resize = on_resize


def _toggle_fullscreen(page: ft.Page):
    def toggle():
        try:
            page.window.full_screen = not page.window.full_screen
            page.update()
        except Exception:
            pass
    return toggle


if __name__ == "__main__":
    ft.run(main, assets_dir=str(ASSETS_DIR))
