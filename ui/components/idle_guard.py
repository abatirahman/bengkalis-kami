"""ui/components/idle_guard.py – Kiosk idle timer: kembali ke beranda setelah idle.

Satu thread pengawas ringan (cek tiap detik) membandingkan waktu interaksi
terakhir. touch() hanya menyimpan timestamp, sehingga aman dipanggil di setiap
event scroll/hover tanpa membuat thread/timer baru.
"""
from __future__ import annotations
import logging
import threading
import time
import flet as ft
from app.config import IDLE_TIMEOUT_SEC, IDLE_WARNING_SEC
from ui.theme.colors import PRIMARY_TEAL_DK, ACCENT_GOLD, WHITE, TEXT_ON_DARK, with_alpha

log = logging.getLogger("bengkalis")


class IdleGuard:
    """
    Reset timer saat ada interaksi. Setelah IDLE_TIMEOUT_SEC tanpa interaksi,
    panggil on_idle (kembali ke beranda). Tampilkan peringatan
    IDLE_WARNING_SEC sebelum timeout.
    """

    def __init__(self, page: ft.Page, on_idle, on_warning=None,
                 timeout_sec: float = IDLE_TIMEOUT_SEC,
                 warning_sec: float = IDLE_WARNING_SEC,
                 tick_sec: float = 1.0):
        self.page        = page
        self.on_idle     = on_idle
        self.on_warning  = on_warning
        self.timeout_sec = timeout_sec
        self.warning_sec = warning_sec
        self._tick       = tick_sec
        self._last       = time.monotonic()
        self._warned     = False
        self._active     = True
        self._stop_evt   = threading.Event()
        self._warning_overlay: ft.Control | None = None
        self._thread = threading.Thread(target=self._loop, name="idle-guard",
                                        daemon=True)
        self._thread.start()

    # ── API publik
    def touch(self) -> None:
        """Panggil setiap ada interaksi pengguna (murah: hanya set timestamp)."""
        self._last = time.monotonic()
        if self._warned:
            self._warned = False
            self._dismiss_warning()

    def stop(self) -> None:
        """Hentikan idle guard (mis. saat admin login)."""
        self._active = False
        self._dismiss_warning()

    def start(self) -> None:
        """Aktifkan kembali idle guard."""
        self._active = True
        self._last = time.monotonic()
        self._warned = False

    def shutdown(self) -> None:
        """Matikan thread pengawas (saat aplikasi ditutup)."""
        self._stop_evt.set()

    # ── Internal
    def check(self, now: float | None = None) -> str | None:
        """Satu putaran pengecekan. Mengembalikan 'warning' / 'idle' / None.
        Dipisah dari _loop agar bisa diuji tanpa menunggu waktu nyata."""
        if not self._active:
            return None
        elapsed = (now if now is not None else time.monotonic()) - self._last
        if elapsed >= self.timeout_sec:
            self._warned = False
            self._dismiss_warning()
            self._last = time.monotonic()
            self._safe(self.on_idle)
            return "idle"
        if elapsed >= self.timeout_sec - self.warning_sec and not self._warned:
            self._warned = True
            self._safe(self.on_warning or self._show_default_warning)
            return "warning"
        return None

    def _loop(self) -> None:
        while not self._stop_evt.wait(self._tick):
            try:
                self.check()
            except Exception:
                log.exception("IdleGuard: error di thread pengawas")

    @staticmethod
    def _safe(fn) -> None:
        try:
            fn()
        except Exception:
            log.exception("IdleGuard: callback %r gagal", fn)

    def _show_default_warning(self) -> None:
        """Tampilkan overlay peringatan di halaman."""
        pw = int(self.page.window.width or self.page.width or 1280)
        ph = int(self.page.window.height or self.page.height or 720)
        box = ft.Container(
            content=ft.Column([
                ft.Text("Kembali ke Beranda", font_family="PlayfairDisplay",
                        size=28, color=WHITE, weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER),
                ft.Text(f"Halaman akan berpindah dalam {int(self.warning_sec)} detik",
                        font_family="PlusJakartaSans", size=18,
                        color=with_alpha(TEXT_ON_DARK, "E0"),
                        text_align=ft.TextAlign.CENTER),
                ft.Container(height=8),
                ft.FilledButton(
                    "Tetap di sini", on_click=lambda _: self.touch(),
                    bgcolor=ACCENT_GOLD, color="#14201F", height=56,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=10))),
            ], spacing=12, tight=True,
               horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=36, border_radius=16,
            bgcolor=PRIMARY_TEAL_DK,
        )
        self._warning_overlay = ft.Stack([
            ft.Container(bgcolor=with_alpha(PRIMARY_TEAL_DK, "E8"),
                         left=0, top=0, right=0, bottom=0),
            ft.Container(content=box, alignment=ft.Alignment.CENTER,
                         left=0, top=0, right=0, bottom=0),
        ], width=pw, height=ph)
        self.page.overlay.append(self._warning_overlay)
        self.page.update()

    def _dismiss_warning(self) -> None:
        ov, self._warning_overlay = self._warning_overlay, None
        if ov is None:
            return
        try:
            self.page.overlay.remove(ov)
            self.page.update()
        except ValueError:
            pass
        except Exception:
            log.exception("IdleGuard: gagal menutup peringatan")


class IdleWrapper(ft.GestureDetector):
    """Bungkus konten halaman untuk menangkap tap / scroll / gerak mouse."""

    def __init__(self, content: ft.Control, idle_guard: IdleGuard):
        self._guard = idle_guard
        super().__init__(
            content=content,
            on_tap=self._touch,
            on_scroll=self._touch,
            on_hover=self._touch,
            expand=True,
        )

    def _touch(self, _=None) -> None:
        self._guard.touch()
