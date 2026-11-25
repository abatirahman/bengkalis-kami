"""ui/components/idle_guard.py – Kiosk idle timer: kembali ke beranda setelah idle."""
from __future__ import annotations
import threading
import flet as ft
from app.config import IDLE_TIMEOUT_SEC, IDLE_WARNING_SEC
from ui.theme.colors import PRIMARY_TEAL_DK, ACCENT_GOLD, WHITE, BG_CREAM


class IdleGuard:
    """
    Reset timer saat ada interaksi. Setelah IDLE_TIMEOUT_SEC tanpa
    interaksi, panggil on_idle (kembali ke beranda).
    Tampilkan peringatan IDLE_WARNING_SEC sebelum timeout.
    """

    def __init__(self, page: ft.Page, on_idle, on_warning=None):
        self.page       = page
        self.on_idle    = on_idle
        self.on_warning = on_warning
        self._timer: threading.Timer | None     = None
        self._warn_timer: threading.Timer | None = None
        self._warned    = False
        self._active    = True
        self._reset()

    def touch(self) -> None:
        """Panggil ini setiap ada interaksi pengguna."""
        if not self._active:
            return
        self._warned = False
        self._dismiss_warning()
        self._reset()

    def stop(self) -> None:
        """Hentikan idle guard (saat admin login)."""
        self._active = False
        self._cancel()

    def start(self) -> None:
        """Aktifkan kembali idle guard."""
        self._active = True
        self._reset()

    # ── Internal
    def _reset(self) -> None:
        self._cancel()
        if not self._active:
            return
        warn_secs = IDLE_TIMEOUT_SEC - IDLE_WARNING_SEC
        self._warn_timer = threading.Timer(warn_secs, self._do_warning)
        self._warn_timer.daemon = True
        self._warn_timer.start()
        self._timer = threading.Timer(IDLE_TIMEOUT_SEC, self._do_idle)
        self._timer.daemon = True
        self._timer.start()

    def _cancel(self) -> None:
        for t in (self._timer, self._warn_timer):
            if t:
                t.cancel()
        self._timer = self._warn_timer = None

    def _do_warning(self) -> None:
        if not self._active or self._warned:
            return
        self._warned = True
        if self.on_warning:
            self.on_warning()
        else:
            self._show_default_warning()

    def _do_idle(self) -> None:
        if self._active:
            self.on_idle()

    def _show_default_warning(self) -> None:
        """Tampilkan overlay peringatan di halaman."""
        warn_overlay = ft.Container(
            content=ft.Column([
                ft.Text("Kembali ke Beranda",
                        font_family="PlayfairDisplay",
                        size=28, color=WHITE,
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER),
                ft.Text(f"Halaman akan berpindah dalam {IDLE_WARNING_SEC} detik",
                        font_family="PlusJakartaSans",
                        size=18, color="#F7F1E3CC",
                        text_align=ft.TextAlign.CENTER),
                ft.Container(height=16),
                ft.FilledButton(
                    "Tetap di sini",
                    on_click=lambda _: (self.touch(),
                                        self._dismiss_warning()),
                    bgcolor=ACCENT_GOLD,
                    color="#14201F",
                    height=56,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=10)),
                ),
            ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
            ),
            bgcolor="#0A2526E8",
            alignment=ft.Alignment.CENTER,
            expand=True,
        )
        self._warning_overlay = warn_overlay
        self.page.overlay.append(warn_overlay)
        self.page.update()

    def _dismiss_warning(self) -> None:
        if hasattr(self, "_warning_overlay"):
            try:
                self.page.overlay.remove(self._warning_overlay)
                self.page.update()
            except Exception:
                pass


class IdleWrapper(ft.GestureDetector):
    """Bungkus seluruh konten halaman untuk menangkap semua gesture."""

    def __init__(self, content: ft.Control, idle_guard: IdleGuard):
        self._guard = idle_guard
        super().__init__(
            content=content,
            on_tap=self._touch,
            on_pan_start=self._touch,
            on_scroll=self._touch,
            expand=True,
        )

    def _touch(self, _=None) -> None:
        self._guard.touch()
