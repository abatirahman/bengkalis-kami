"""app/router.py – Router halaman: navigasi, state management, & proteksi Admin."""
from __future__ import annotations
import logging
from typing import Any

import flet as ft

log = logging.getLogger("bengkalis")

_MAX_HISTORY = 30


class Router:
    """Mengelola navigasi antar halaman publik dan halaman admin.

    - Menyembunyikan TopBar publik saat berada di Panel Admin (Admin memiliki header sendiri).
    - Menjeda IdleGuard saat berada di Panel Admin.
    - Mewajibkan autentikasi login sebelum membuka Panel Admin (tanpa bypass).
    """

    def __init__(
        self,
        page: ft.Page,
        top_bar,
        main_area: ft.Column,
        scroll_col: ft.Column,
        file_picker: ft.FilePicker | None = None,
    ):
        self.page = page
        self._top_bar = top_bar
        self._main_area = main_area
        self._scroll = scroll_col
        self._file_picker = file_picker
        self._history: list[tuple[str, dict]] = []
        self._current: tuple[str, dict] = ("beranda", {})
        self._admin: dict[str, Any] | None = None
        self._idle_guard = None
        self._admin_login_overlay = None
        self._last_cols = self._cols()
        self._last_hero_bp = self._hero_bp()

    def set_idle_guard(self, guard) -> None:
        self._idle_guard = guard

    def set_admin_login_overlay(self, overlay) -> None:
        self._admin_login_overlay = overlay

    # ── Properti
    @property
    def current_key(self) -> str:
        return self._current[0]

    @property
    def is_admin_route(self) -> bool:
        return self.current_key.startswith("admin")

    def _cols(self) -> int:
        from ui.components.bento_grid import columns_for

        w = int(self.page.width or self.page.window.width or 1280)
        return columns_for(w - 96)

    def _hero_bp(self) -> tuple[bool, int, int]:
        w = int(self.page.width or self.page.window.width or 1280)
        h = int(self.page.height or self.page.window.height or 720)
        return (w < 1000, w // 200, h // 150)

    # ── Navigasi utama
    def go_home(self) -> None:
        self._history.clear()
        if self._idle_guard:
            self._idle_guard.start()
        self._navigate("beranda")

    def go_idle_home(self) -> None:
        """Dipanggil idle guard: kembali ke beranda hanya bila sedang di halaman publik lain."""
        if self.is_admin_route:
            return
        if self._admin_login_overlay and getattr(self._admin_login_overlay, "is_open", False):
            return
        if self.current_key != "beranda":
            self.go_home()

    def go_category(self, kategori: str) -> None:
        if self._current != ("kategori", {"kategori": kategori}):
            self._push()
        if self._idle_guard:
            self._idle_guard.start()
        self._navigate("kategori", kategori=kategori)

    def go_detail(self, item) -> None:
        # Ambil data terbaru dari service agar perubahan dari Admin langsung tercermin
        from services.content_service import get_konten_by_id

        fresh = get_konten_by_id(item.kategori, item.id) if getattr(item, "id", None) else None
        target = fresh or item
        self._push()
        if self._idle_guard:
            self._idle_guard.start()
        self._navigate("detail", item=target)

    def go_search(self, kata: str = "") -> None:
        if self.current_key != "cari" or kata:
            self._push()
        if self._idle_guard:
            self._idle_guard.start()
        self._navigate("cari", kata=kata)

    def go_back(self) -> None:
        if not self._history:
            self.go_home()
            return
        prev_key, prev_kwargs = self._history.pop()
        self._navigate(prev_key, **prev_kwargs)

    def go_admin_panel(self, admin: dict[str, Any] | None, tab: str = "dashboard") -> None:
        """Buka Panel Admin. Wajib memiliki sesi admin hasil login valid (tanpa bypass)."""
        if not admin or not isinstance(admin, dict) or not admin.get("username"):
            if self._admin_login_overlay:
                self._admin_login_overlay.show()
            return
        self._admin = admin
        self._history.clear()
        if self._idle_guard:
            self._idle_guard.stop()
        self._navigate("admin_dashboard", tab=tab)

    def logout_admin(self) -> None:
        """Keluar dari sesi admin dan kembali ke beranda publik."""
        self._admin = None
        self.go_home()

    def refresh(self) -> None:
        """Bangun ulang halaman aktif (mis. setelah resize / tombol Coba lagi)."""
        key, kwargs = self._current
        self._navigate(key, **kwargs)

    def on_resize(self) -> None:
        """Rebuild halaman bila jumlah kolom grid atau breakpoint hero berubah."""
        cols = self._cols()
        hero_bp = self._hero_bp()
        if (cols != self._last_cols or hero_bp != self._last_hero_bp) and not self.is_admin_route:
            self._last_cols = cols
            self._last_hero_bp = hero_bp
            self.refresh()

    # ── Internal
    def _push(self) -> None:
        if not self.is_admin_route:
            self._history.append(self._current)
            del self._history[:-_MAX_HISTORY]

    def _purge_lightbox_overlays(self) -> None:
        """Bersihkan overlay Lightbox yang masih terbuka saat halaman berpindah."""
        for ov_list in (
            self.page.overlay,
            getattr(self.page, "_screenshot_overlay_host", None) or [],
        ):
            stale = [c for c in ov_list if getattr(c, "data", None) == "bengkalis_lightbox"]
            for c in stale:
                try:
                    ov_list.remove(c)
                except ValueError:
                    pass

    def _navigate(self, key: str, **kwargs) -> None:
        if key.startswith("admin") and not self._admin:
            # Jangan pernah izinkan bypass ke halaman admin tanpa login
            if self._admin_login_overlay:
                self._admin_login_overlay.show()
            return

        self._purge_lightbox_overlays()

        if self._idle_guard and not key.startswith("admin"):
            self._idle_guard.touch()

        self._current = (key, kwargs)
        self._last_cols = self._cols()
        self._last_hero_bp = self._hero_bp()

        self._sync_top_bar(key, kwargs)

        try:
            content = self._build_page(key, **kwargs)
        except Exception as e:
            log.exception("Gagal membangun halaman '%s'", key)
            content = self._error_page(e)

        self._main_area.controls.clear()
        self._main_area.controls.append(content)
        self.page.update()
        self._scroll_top()

    def _sync_top_bar(self, key: str, kwargs: dict) -> None:
        is_admin = key.startswith("admin")
        if hasattr(self._top_bar, "visible"):
            self._top_bar.visible = not is_admin

        if is_admin or not hasattr(self._top_bar, "set_active"):
            return

        if key == "kategori":
            active = kwargs.get("kategori", "beranda")
        elif key == "detail":
            active = getattr(kwargs.get("item"), "kategori", "beranda")
        else:
            active = key
        try:
            self._top_bar.set_active(active)
        except Exception:
            log.exception("Gagal memperbarui top bar")

    def _scroll_top(self) -> None:
        """Scroll ke atas (scroll_to bersifat async di Flet 1.x)."""
        try:
            self.page.run_task(self._scroll.scroll_to, offset=0, duration=0)
        except Exception:
            log.debug("scroll_to dilewati", exc_info=True)

    def _build_page(self, key: str, **kwargs) -> ft.Control:
        from ui.pages.admin import build_admin_panel
        from ui.pages.category import build_category
        from ui.pages.detail import build_detail
        from ui.pages.home import build_home
        from ui.pages.search import build_search

        if key == "kategori":
            return build_category(self.page, self, kwargs["kategori"])
        if key == "detail":
            from services.content_service import get_konten_by_id

            item = kwargs["item"]
            fresh = get_konten_by_id(item.kategori, item.id) if getattr(item, "id", None) else None
            return build_detail(self.page, self, fresh or item)
        if key == "cari":
            return build_search(self.page, self, kwargs.get("kata", ""))
        if key == "admin_dashboard":
            if self._file_picker is None:
                self._file_picker = ft.FilePicker()
                self.page.services.append(self._file_picker)
            return build_admin_panel(
                self.page,
                self,
                self._admin or {},
                self._file_picker,
                initial_tab=kwargs.get("tab", "dashboard"),
            )
        return build_home(self.page, self)

    # ── Halaman error
    def _error_page(self, err: Exception) -> ft.Control:
        from ui.theme.colors import (
            ACCENT_GOLD,
            ACCENT_MAROON,
            BG_CREAM,
            TEXT_PRIMARY,
            TEXT_SECONDARY,
        )

        def retry(_):
            from services.content_service import clear_cache

            clear_cache()
            self.refresh()

        detail = str(err) or err.__class__.__name__
        return ft.Container(
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.CLOUD_OFF_ROUNDED, size=84, color=ACCENT_MAROON),
                    ft.Text(
                        "Data belum bisa dimuat",
                        font_family="PlayfairDisplay",
                        size=32,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.Text(
                        "Periksa apakah server MySQL sudah berjalan, lalu coba lagi.",
                        font_family="PlusJakartaSans",
                        size=18,
                        color=TEXT_SECONDARY,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(
                        content=ft.Text(
                            detail,
                            font_family="PlusJakartaSans",
                            size=14,
                            color=TEXT_SECONDARY,
                            selectable=True,
                            text_align=ft.TextAlign.CENTER,
                            max_lines=4,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        padding=ft.Padding(left=32, top=0, right=32, bottom=0),
                    ),
                    ft.Row(
                        [
                            ft.FilledButton(
                                "Coba lagi",
                                on_click=retry,
                                bgcolor=ACCENT_GOLD,
                                color="#14201F",
                                height=52,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                            ),
                            ft.OutlinedButton(
                                "Beranda",
                                on_click=lambda _: self.go_home(),
                                height=52,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=12,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=14,
                tight=True,
            ),
            alignment=ft.Alignment.CENTER,
            padding=ft.Padding(left=48, top=96, right=48, bottom=96),
            bgcolor=BG_CREAM,
        )
