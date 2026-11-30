"""ui/components/top_bar.py – Top navigation bar: logo BK, kategori, pencarian, layar penuh."""
from __future__ import annotations
import flet as ft
from app.config import KATEGORI_LABEL
from ui.theme.colors import ACCENT_GOLD, PRIMARY_TEAL, PRIMARY_TEAL_DK, WHITE, with_alpha
from ui.theme.effects import shadow_sm


def _icon_btn(icon: ft.Icons, tooltip: str, on_click) -> ft.Container:
    """Tombol ikon kontras tinggi (ikon Emas + bingkai Emas di atas latar Teal Gelap)."""
    return ft.GestureDetector(
        content=ft.Container(
            content=ft.Icon(icon, color=ACCENT_GOLD, size=24),
            width=46,
            height=46,
            bgcolor=PRIMARY_TEAL_DK,
            border=ft.Border.all(1.5, ACCENT_GOLD),
            border_radius=23,
            alignment=ft.Alignment.CENTER,
            tooltip=tooltip,
        ),
        on_tap=on_click,
        mouse_cursor=ft.MouseCursor.CLICK,
    )


class TopBar(ft.Container):
    """Navigation bar publik: logo kiri (long-press -> login admin),
    tombol kategori tengah, ikon pencarian + layar penuh di kanan.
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
        self._on_home = on_home
        self._on_kat = on_kategori
        self._on_search = on_search
        self._on_admin = on_admin_login
        self._on_fullscreen = on_fullscreen
        self._active_key = active_key
        self._nav_btns: dict[str, ft.TextButton] = {}
        self._indicators: dict[str, ft.Container] = {}
        self._label_txts: dict[str, ft.Text] = {}
        self._init_active = active_key

        # ── Logo + judul (kiri) — tap ke Beranda, long-press ke Login Admin
        logo_area = ft.GestureDetector(
            content=ft.Row(
                [
                    ft.Container(
                        content=ft.Text(
                            "BK",
                            font_family="PlayfairDisplay",
                            size=20,
                            weight=ft.FontWeight.BOLD,
                            color=ACCENT_GOLD,
                        ),
                        width=44,
                        height=44,
                        bgcolor=PRIMARY_TEAL_DK,
                        border=ft.Border.all(1.5, ACCENT_GOLD),
                        border_radius=22,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Column(
                        [
                            ft.Text(
                                "Bengkalis Kami",
                                font_family="PlayfairDisplay",
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color=WHITE,
                            ),
                            ft.Text(
                                "Budaya Negeri Istimewa",
                                font_family="PlusJakartaSans",
                                size=12,
                                weight=ft.FontWeight.W_600,
                                color=ACCENT_GOLD,
                            ),
                        ],
                        spacing=0,
                        tight=True,
                    ),
                ],
                spacing=12,
                tight=True,
            ),
            on_tap=self._on_logo_tap,
            on_long_press_start=self._on_logo_long_press,
            mouse_cursor=ft.MouseCursor.CLICK,
        )

        # ── Nav tengah
        nav_items = (
            [("beranda", "Beranda")]
            + [(k, v) for k, v in KATEGORI_LABEL.items()]
            + [("cari", "Pencarian")]
        )

        nav_row = ft.Row(spacing=2)
        for key, label in nav_items:
            lbl_txt = ft.Text(
                label,
                font_family="PlusJakartaSans",
                size=15,
                weight=ft.FontWeight.W_600,
                color=WHITE,
            )
            indicator = ft.Container(
                height=3,
                width=0,
                bgcolor=ACCENT_GOLD,
                border_radius=2,
                animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            )
            self._indicators[key] = indicator
            self._label_txts[key] = lbl_txt

            btn_col = ft.Column(
                [lbl_txt, indicator],
                spacing=4,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )

            btn = ft.TextButton(
                content=btn_col,
                on_click=lambda _, k=key: self._nav_click(k),
                style=ft.ButtonStyle(
                    overlay_color=with_alpha(WHITE, "18"),
                    padding=ft.Padding(left=14, top=10, right=14, bottom=10),
                ),
            )
            self._nav_btns[key] = btn
            nav_row.controls.append(btn)

        # ── Kanan: pencarian + layar penuh dengan ikon ft.Icons kontras tinggi
        search_btn = _icon_btn(
            ft.Icons.SEARCH_ROUNDED,
            "Pencarian Budaya",
            lambda _: self._on_search() if self._on_search else None,
        )
        fs_btn = _icon_btn(
            ft.Icons.FULLSCREEN_ROUNDED,
            "Layar Penuh (F11)",
            lambda _: self._on_fullscreen() if self._on_fullscreen else None,
        )
        right_row = ft.Row([search_btn, fs_btn], spacing=12, tight=True)

        bar_content = ft.Row(
            [
                logo_area,
                ft.Container(expand=True),
                nav_row,
                ft.Container(expand=True),
                right_row,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        super().__init__(
            content=ft.Container(
                content=bar_content,
                padding=ft.Padding(left=28, top=12, right=28, bottom=12),
            ),
            bgcolor=PRIMARY_TEAL,
            border=ft.Border(bottom=ft.BorderSide(1.5, with_alpha(ACCENT_GOLD, "55"))),
            shadow=shadow_sm(),
        )

    def did_mount(self):
        self.set_active(self._init_active)

    def set_active(self, key: str):
        self._active_key = key
        for k in self._nav_btns:
            ind = self._indicators.get(k)
            lbl = self._label_txts.get(k)
            if k == key:
                if ind:
                    ind.width = 28
                if lbl:
                    lbl.color = ACCENT_GOLD
            else:
                if ind:
                    ind.width = 0
                if lbl:
                    lbl.color = WHITE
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
