"""ui/pages/category.py – Halaman kategori: grid foto semua konten satu kategori."""
from __future__ import annotations
import flet as ft
from app.config import KATEGORI_LABEL, KATEGORI_DESC
from ui.theme.colors import BG_CREAM, PRIMARY_TEAL, ACCENT_GOLD, TEXT_PRIMARY, TEXT_SECONDARY, WHITE
from ui.theme.effects import grad_hero
from ui.components.photo_card import PhotoCard
from ui.components.tumpal import tumpal_divider
from services.content_service import get_all_konten
from services.image_service import get_image_src


def build_category(page: ft.Page, router, kategori: str) -> ft.Column:
    """Halaman daftar konten satu kategori."""
    label = KATEGORI_LABEL.get(kategori, kategori)
    desc  = KATEGORI_DESC.get(kategori, "")
    items = get_all_konten(kategori)
    win_w = int(page.width or 1280)

    # ── Mini hero banner kategori
    sample_src = get_image_src(items[0].gambar if items else "", kategori)
    mini_hero = ft.Container(
        content=ft.Stack([
            ft.Image(src=sample_src, fit=ft.BoxFit.COVER, expand=True,
                     error_content=ft.Container(bgcolor=PRIMARY_TEAL, expand=True)),
            ft.Container(expand=True, gradient=grad_hero()),
            # Tombol kembali
            ft.Container(
                content=ft.TextButton(
                    content=ft.Row([
                        ft.Icon(ft.Icons.ARROW_BACK_ROUNDED, color=WHITE, size=20),
                        ft.Text("Beranda", font_family="PlusJakartaSans",
                                size=16, color=WHITE, weight=ft.FontWeight.W_600),
                    ], spacing=6, tight=True),
                    on_click=lambda _: router.go_home(),
                    style=ft.ButtonStyle(
                        bgcolor="#FFFFFF20",
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(left=16, top=10, right=16, bottom=10),
                    ),
                ),
                alignment=ft.Alignment.TOP_LEFT,
                padding=ft.Padding(left=48, top=24),
            ),
            # Judul di bawah
            ft.Container(
                content=ft.Column([
                    ft.Text(label,
                            font_family="PlayfairDisplay",
                            size=52, weight=ft.FontWeight.BOLD, color=WHITE),
                    ft.Text(desc, font_family="PlusJakartaSans",
                            size=20, color="#F7F1E3CC"),
                    ft.Text(f"{len(items)} konten",
                            font_family="PlusJakartaSans",
                            size=16, color=ACCENT_GOLD,
                            weight=ft.FontWeight.W_600),
                ], spacing=6, tight=True),
                alignment=ft.Alignment.BOTTOM_LEFT,
                padding=ft.Padding(left=48, bottom=48),
            ),
        ], expand=True),
        height=320,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
    )

    # ── Grid foto konten
    if not items:
        grid_content = ft.Container(
            content=ft.Column([
                ft.Icon(ft.Icons.PHOTO_LIBRARY_OUTLINED,
                        size=72, color=ACCENT_GOLD + "80"),
                ft.Text("Belum ada konten",
                        font_family="PlayfairDisplay",
                        size=28, color=TEXT_PRIMARY),
                ft.Text("Konten untuk kategori ini belum tersedia.",
                        font_family="PlusJakartaSans",
                        size=18, color=TEXT_SECONDARY),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER,
               alignment=ft.MainAxisAlignment.CENTER, spacing=12),
            alignment=ft.Alignment.CENTER,
            height=320,
        )
    else:
        # Responsive: 4 col ≥1280, 3 col ≥960, 2 col <960
        ncol  = 4 if win_w >= 1280 else (3 if win_w >= 960 else 2)
        gcard_h = 280
        rows: list[ft.Row] = []
        for i in range(0, len(items), ncol):
            chunk = items[i:i + ncol]
            row   = ft.Row(
                [PhotoCard(
                    title=it.judul,
                    kategori=it.kategori,
                    image_path=it.gambar,
                    on_click=lambda _, item=it: router.go_detail(item),
                    height=gcard_h,
                    expand=1,
                    subtitle=(it.deskripsi or "")[:60],
                ) for it in chunk],
                spacing=12,
            )
            rows.append(row)
        grid_content = ft.Column(rows, spacing=12)

    divider = ft.Row(
        [tumpal_divider(600, 18)],
        alignment=ft.MainAxisAlignment.CENTER,
    )

    return ft.Column([
        mini_hero,
        ft.Container(
            content=ft.Column([
                ft.Container(height=32),
                grid_content,
                ft.Container(height=32),
                divider,
                ft.Container(height=32),
            ], spacing=0),
            padding=ft.Padding(left=48, top=0, right=48, bottom=0),
            bgcolor=BG_CREAM,
        ),
    ], spacing=0)
