"""ui/components/top_bar.py – Top navigation bar: logo, kategori, pencarian."""
from __future__ import annotations
import flet as ft
from app.config import KATEGORI_LABEL
from ui.theme.colors import PRIMARY_TEAL, ACCENT_GOLD, WHITE, TEXT_ON_DARK
from ui.theme.effects import shadow_sm


def _icon_btn(icon: ft.Icons, tooltip: str, on_click) -> ft.Container:
    """Tombol ikon bulat — lebih reliable daripada ft.IconButton dengan style."""
    return ft.GestureDetector(
        content=ft.Container(
            content=ft.Icon(icon, color=WHITE, size=22),
            width=44, height=44,
            bgcolor="#FFFFFF22",
            border_radius=22,
            alignment=ft.Alignment.CENTER,
            tooltip=tooltip,
        ),
        on_tap=on_click,
        mouse_cursor=ft.MouseCursor.CLICK,
    )


class TopBar(ft.Container):
    """
    Navigation bar: logo kiri (long-press → admin login),
    tombol kategori tengah, search + fullscreen kanan.
    """

    def __init__(
        self,
        on_home=None,
        on_kategori=None,
        on_search=None,
        on_admin_login=None,
        on_fullscreen=None,
        active_key: str = "beranda",
    ):
        self._on_home        = on_home
        self._on_kat         = on_kategori
        self._on_search      = on_search
        self._on_admin       = on_admin_login
        self._on_fullscreen  = on_fullscreen
        self._active_key     = active_key
        self._nav_btns: dict[str, ft.TextButton] = {}
        self._indicators: dict[str, ft.Container] = {}
        self._label_txts: dict[str, ft.Text] = {}
        self._init_active = active_key

        # ── Logo + judul (kiri)
        logo_area = ft.GestureDetector(
            content=ft.Row([
                ft.Container(
                    content=ft.Text("BK",
                        font_family="PlayfairDisplay",
                        size=20, weight=ft.FontWeight.BOLD,
                        color=ACCENT_GOLD),
                    width=42, height=42,
                    bgcolor="#FFFFFF20",
                    border_radius=21,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column([
                    ft.Text("Bengkalis Kami",
                        font_family="PlayfairDisplay",
                        size=17, weight=ft.FontWeight.BOLD,
                        color=WHITE),
                    ft.Text("Budaya Negeri Istimewa",
                        font_family="PlusJakartaSans",
                        size=11, color=ACCENT_GOLD),
                ], spacing=0, tight=True),
            ], spacing=10, tight=True),
            on_tap=self._on_logo_tap,
            on_long_press_start=self._on_logo_long_press,
            mouse_cursor=ft.MouseCursor.CLICK,
        )

        # ── Nav tengah
        nav_items = [("beranda", "Beranda")] + [
            (k, v) for k, v in KATEGORI_LABEL.items()
        ] + [("cari", "Pencarian")]

        nav_row = ft.Row(spacing=0)
        for key, label in nav_items:
            lbl_txt = ft.Text(label,
                font_family="PlusJakartaSans",
                size=14, weight=ft.FontWeight.W_600,
                color=WHITE)
            indicator = ft.Container(
                height=2, width=0,
                bgcolor=ACCENT_GOLD,
                border_radius=1,
                animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            )
            self._indicators[key] = indicator
            self._label_txts[key] = lbl_txt

            btn_col = ft.Column([lbl_txt, indicator],
                spacing=3, tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER)

            btn = ft.TextButton(
                content=btn_col,
                on_click=lambda _, k=key: self._nav_click(k),
                style=ft.ButtonStyle(
                    overlay_color="#FFFFFF14",
                    padding=ft.Padding(left=14, top=8, right=14, bottom=8),
                ),
            )
            self._nav_btns[key] = btn
            nav_row.controls.append(btn)

        # ── Kanan: search + fullscreen (pakai Container+Icon, lebih reliable)
        search_btn = _icon_btn(
            ft.Icons.SEARCH_ROUNDED, "Pencarian",
            lambda _: self._on_search() if self._on_search else None,
        )
        fs_btn = _icon_btn(
            ft.Icons.FULLSCREEN_ROUNDED, "Layar penuh",
            lambda _: self._on_fullscreen() if self._on_fullscreen else None,
        )
        right_row = ft.Row([search_btn, fs_btn], spacing=10, tight=True)

        # ── Rakit bar
        bar_content = ft.Row([
            logo_area,
            ft.Container(expand=True),
            nav_row,
            ft.Container(expand=True),
            right_row,
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER)

        super().__init__(
            content=ft.Container(
                content=bar_content,
                padding=ft.Padding(left=28, top=12, right=28, bottom=12),
            ),
            bgcolor=PRIMARY_TEAL,
            shadow=shadow_sm(),
        )

    def did_mount(self):
        self.set_active(self._init_active)

    # ── Helpers
    def set_active(self, key: str):
        self._active_key = key
        for k in self._nav_btns:
            ind = self._indicators.get(k)
            lbl = self._label_txts.get(k)
            if k == key:
                if ind: ind.width = 24
                if lbl: lbl.color = ACCENT_GOLD
            else:
                if ind: ind.width = 0
                if lbl: lbl.color = WHITE
        try:
            if self.page:
                self.page.update()
        except RuntimeError:
            pass

    def _nav_click(self, key: str):
        self.set_active(key)
        if key == "beranda":
            if self._on_home:
                self._on_home()
        elif key == "cari":
            if self._on_search:
                self._on_search()
        else:
            if self._on_kat:
                self._on_kat(key)

    def _on_logo_tap(self, _=None):
        if self._on_home:
            self._on_home()

    def _on_logo_long_press(self, _=None):
        if self._on_admin:
            self._on_admin()
