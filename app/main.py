"""app/main.py – Entry point aplikasi Flet 1.1.3 "Bengkalis Kami"."""
from __future__ import annotations
import logging
import os
import sys

# Pastikan root project ada di sys.path agar import database.py lancar
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import flet as ft

from app.config import (
    ASSETS_DIR,
    FONTS_DIR,
    KIOSK_FULLSCREEN,
    WINDOW_H,
    WINDOW_MIN_H,
    WINDOW_MIN_W,
    WINDOW_TITLE,
    WINDOW_W,
)
from app.router import Router
from services.image_service import (
    audit_missing_images,
    ensure_missing_heroes,
    pregenerate_placeholders,
)
from ui.components.idle_guard import IdleGuard, IdleWrapper
from ui.components.top_bar import TopBar
from ui.pages.admin_login import AdminLoginOverlay
from ui.theme.colors import BG_CREAM

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s [%(name)s] %(message)s",
)
log = logging.getLogger("bengkalis")

# ── Daftarkan font lokal
FONT_MAP = {
    "PlayfairDisplay": os.path.join(FONTS_DIR, "PlayfairDisplay.ttf"),
    "PlayfairDisplay-Italic": os.path.join(FONTS_DIR, "PlayfairDisplay-Italic.ttf"),
    "PlusJakartaSans": os.path.join(FONTS_DIR, "PlusJakartaSans.ttf"),
}


def main(page: ft.Page) -> None:
    """Inisialisasi halaman utama aplikasi Flet 1.1.3 Bengkalis Kami."""
    page.title = WINDOW_TITLE
    page.bgcolor = BG_CREAM
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.spacing = 0

    page.window.width = WINDOW_W
    page.window.height = WINDOW_H
    page.window.min_width = WINDOW_MIN_W
    page.window.min_height = WINDOW_MIN_H
    page.window.full_screen = KIOSK_FULLSCREEN

    # ── Daftarkan font (lokal, berjalan offline)
    registered: dict[str, str] = {}
    for name, path in FONT_MAP.items():
        if os.path.isfile(path):
            registered[name] = path
        else:
            log.warning("Font tidak ditemukan: %s, pakai fallback sistem.", path)
    if registered:
        page.fonts = registered

    # ── Pre-generate placeholder bermotif Tumpal & audit gambar hilang saat startup
    # (pre-render hero 1920x1080 dijalankan di background thread agar tidak memblokir UI)
    try:
        pregenerate_placeholders(force=True)
        audit_missing_images()
        import threading

        threading.Thread(
            target=ensure_missing_heroes,
            name="hero-startup-gen",
            daemon=True,
        ).start()
    except Exception as e:
        log.warning("Inisialisasi pipeline gambar: %s", e)

    # ── FilePicker global untuk unggah gambar di Panel Admin
    file_picker = ft.FilePicker()
    page.services.append(file_picker)

    # ── Layout utama
    main_area = ft.Column(
        spacing=0,
        scroll=None,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    scroll_col = ft.Column(
        controls=[main_area],
        spacing=0,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    _placeholder_tb = ft.Container()
    router = Router(page, _placeholder_tb, main_area, scroll_col, file_picker=file_picker)

    # ── Idle guard (kiosk mode: kembali ke beranda setelah 60 detik idle)
    idle = IdleGuard(page, on_idle=router.go_idle_home)
    router.set_idle_guard(idle)

    # ── Admin login overlay (wajib username + password)
    admin_overlay = AdminLoginOverlay(
        page=page,
        on_success=lambda admin: router.go_admin_panel(admin),
        idle_guard=idle,
    )
    router.set_admin_login_overlay(admin_overlay)

    # ── Top bar publik
    top_bar = TopBar(
        active_key="beranda",
        on_home=router.go_home,
        on_kategori=router.go_category,
        on_search=router.go_search,
        on_fullscreen=_toggle_fullscreen(page),
        on_admin_login=admin_overlay.show,
    )
    router._top_bar = top_bar

    # ── Bungkus konten dengan IdleWrapper
    wrapped_scroll = IdleWrapper(content=scroll_col, idle_guard=idle)

    page.add(
        ft.Column(
            [
                top_bar,
                wrapped_scroll,
            ],
            spacing=0,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
    )

    # ── Tampilkan beranda
    router.go_home()

    # ── Keyboard shortcut: Ctrl+Shift+A (Login Admin), F11 (Fullscreen), Escape (Kembali)
    def on_keyboard(e: ft.KeyboardEvent) -> None:
        if not router.is_admin_route and not admin_overlay.is_open:
            idle.touch()
        key_up = (e.key or "").upper()
        if e.ctrl and e.shift and key_up == "A":
            if router._admin and router.is_admin_route:
                return
            admin_overlay.show()
        elif e.key == "F11":
            _toggle_fullscreen(page)()
        elif e.key == "Escape":
            if admin_overlay.is_open:
                admin_overlay.close()
            else:
                open_lbs = [
                    c for c in page.overlay if getattr(c, "data", None) == "bengkalis_lightbox"
                ]
                if open_lbs:
                    for c in open_lbs:
                        page.overlay.remove(c)
                    page.update()
                elif not router.is_admin_route:
                    router.go_back()

    page.on_keyboard_event = on_keyboard

    # ── Resize: rebuild grid pada perubahan breakpoint
    def on_resize(_=None) -> None:
        if not router.is_admin_route:
            idle.touch()
            router.on_resize()

    page.on_resize = on_resize


def _toggle_fullscreen(page: ft.Page):
    def toggle() -> None:
        try:
            page.window.full_screen = not page.window.full_screen
            page.update()
        except Exception:
            pass

    return toggle


if __name__ == "__main__":
    ft.run(main, assets_dir=str(ASSETS_DIR))
