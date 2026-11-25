"""app/router.py – Router halaman: navigasi dan state management."""
from __future__ import annotations
import flet as ft
from app.config import WINDOW_TITLE


class Router:
    """
    Mengelola navigasi antar halaman.
    State: stack history untuk tombol kembali.
    """

    def __init__(self, page: ft.Page, top_bar, main_area: ft.Column,
                 scroll_col: ft.Column):
        self.page       = page
        self._top_bar   = top_bar
        self._main_area = main_area
        self._scroll    = scroll_col
        self._history: list[tuple[str, dict]] = []
        self._admin     = None
        self._idle_guard = None

    def set_idle_guard(self, guard) -> None:
        self._idle_guard = guard

    # ── Navigasi utama
    def go_home(self) -> None:
        self._history.clear()
        self._navigate("beranda")

    def go_category(self, kategori: str) -> None:
        self._history.append(("beranda", {}))
        self._navigate("kategori", kategori=kategori)

    def go_detail(self, item) -> None:
        cur = self._current_key()
        self._history.append((cur, {}))
        self._navigate("detail", item=item)

    def go_search(self, kata: str = "") -> None:
        self._history.append(("beranda", {}))
        self._navigate("cari", kata=kata)

    def go_back(self) -> None:
        if not self._history:
            self.go_home()
            return
        prev_key, prev_kwargs = self._history.pop()
        self._navigate(prev_key, **prev_kwargs)

    def go_admin_panel(self, admin: dict) -> None:
        self._admin = admin
        self._history.clear()
        self._navigate("admin_dashboard")

    # ── Internal
    def _current_key(self) -> str:
        return "beranda"

    def _navigate(self, key: str, **kwargs) -> None:
        if self._idle_guard:
            self._idle_guard.touch()

        # Update top bar aktif
        if hasattr(self._top_bar, "set_active"):
            if key == "kategori":
                self._top_bar.set_active(kwargs.get("kategori", "beranda"))
            elif key == "cari":
                self._top_bar.set_active("cari")
            else:
                self._top_bar.set_active(key)

        # Bangun halaman
        content = self._build_page(key, **kwargs)

        # Ganti isi main area
        self._main_area.controls.clear()
        self._main_area.controls.append(content)

        # Scroll ke atas (async di Flet 1.1)
        try:
            self.page.run_task(self._scroll.scroll_to, offset=0, duration=300)
        except Exception:
            pass

        self.page.update()

    def _build_page(self, key: str, **kwargs) -> ft.Control:
        from ui.pages.home     import build_home
        from ui.pages.category import build_category
        from ui.pages.detail   import build_detail
        from ui.pages.search   import build_search

        if key == "beranda":
            return build_home(self.page, self)
        elif key == "kategori":
            return build_category(self.page, self, kwargs["kategori"])
        elif key == "detail":
            return build_detail(self.page, self, kwargs["item"])
        elif key == "cari":
            return build_search(self.page, self, kwargs.get("kata", ""))
        elif key == "admin_dashboard":
            return self._build_admin_dashboard()
        else:
            return build_home(self.page, self)

    def _build_admin_dashboard(self) -> ft.Container:
        """Dashboard admin sederhana sebagai pintu masuk kelola konten."""
        from app.config import KATEGORI_LABEL
        from ui.theme.colors import BG_CREAM, PRIMARY_TEAL, ACCENT_GOLD, TEXT_PRIMARY, TEXT_SECONDARY
        from ui.theme.effects import shadow_md
        from services.content_service import get_hitung

        hitung = get_hitung()
        admin  = self._admin or {}

        # Kartu statistik
        stat_cards = []
        for kat, label in KATEGORI_LABEL.items():
            n = hitung.get(kat, 0)
            c = ft.Container(
                content=ft.Column([
                    ft.Text(str(n), font_family="PlayfairDisplay",
                            size=40, weight=ft.FontWeight.BOLD,
                            color=ACCENT_GOLD),
                    ft.Text(label, font_family="PlusJakartaSans",
                            size=16, color=TEXT_PRIMARY,
                            weight=ft.FontWeight.W_600),
                    ft.Text("konten", font_family="PlusJakartaSans",
                            size=14, color=TEXT_SECONDARY),
                ], spacing=4, tight=True,
                   horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor="#FFFBF2",
                border_radius=12,
                border=ft.Border.all(1, ACCENT_GOLD + "40"),
                padding=24,
                shadow=shadow_md(),
                expand=1,
            )
            stat_cards.append(c)

        def logout(_):
            self._admin = None
            self.go_home()

        return ft.Container(
            content=ft.Column([
                ft.Container(
                    content=ft.Row([
                        ft.Column([
                            ft.Text(f"Selamat datang, {admin.get('nama_lengkap', 'Admin')}",
                                    font_family="PlayfairDisplay",
                                    size=36, weight=ft.FontWeight.BOLD,
                                    color="#FFFFFF"),
                            ft.Text("Dashboard Admin — Bengkalis Kami",
                                    font_family="PlusJakartaSans",
                                    size=18, color=ACCENT_GOLD),
                        ], spacing=4, tight=True),
                        ft.FilledButton(
                            "Keluar",
                            on_click=logout,
                            bgcolor="#8C2A2A",
                            color="#FFFFFF",
                            height=48,
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=10)),
                        ),
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    bgcolor=PRIMARY_TEAL,
                    padding=ft.Padding(left=48, top=32, right=48, bottom=32),
                ),
                ft.Container(
                    content=ft.Column([
                        ft.Text("Statistik Konten", font_family="PlayfairDisplay",
                                size=28, weight=ft.FontWeight.BOLD,
                                color=TEXT_PRIMARY),
                        ft.Container(height=16),
                        ft.Row(stat_cards, spacing=12),
                        ft.Container(height=32),
                        ft.Text("Kelola konten melalui aplikasi CustomTkinter (main.py).",
                                font_family="PlusJakartaSans",
                                size=16, color=TEXT_SECONDARY),
                        ft.Container(
                            content=ft.FilledButton(
                                "Kembali ke Beranda",
                                on_click=lambda _: self.go_home(),
                                bgcolor=PRIMARY_TEAL,
                                color="#FFFFFF",
                                height=56,
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=12),
                                    text_style=ft.TextStyle(
                                        font_family="PlusJakartaSans",
                                        size=18, weight=ft.FontWeight.BOLD)),
                            ),
                            margin=ft.Margin(top=16),
                        ),
                    ], spacing=0),
                    padding=ft.Padding(left=48, top=32, right=48, bottom=32),
                    bgcolor=BG_CREAM,
                ),
            ], spacing=0),
        )
