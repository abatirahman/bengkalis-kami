"""ui/pages/category.py – Halaman kategori: hero kategori + sabuk Tumpal + grid foto."""
from __future__ import annotations
import flet as ft
from app.config import KATEGORI_DESC, KATEGORI_LABEL
from services.content_service import get_all_konten
from services.image_service import build_tumpal_fallback, get_image_src, resolve_path
from ui.components.bento_grid import columns_for
from ui.components.photo_card import PhotoCard
from ui.components.tumpal import (
    CornerOrnament,
    TumpalBadge,
    tumpal_divider,
    tumpal_hero_border,
)
from ui.theme.colors import (
    ACCENT_GOLD,
    BG_CREAM,
    BORDER_SUBTLE,
    PRIMARY_TEAL,
    SURFACE_IVORY,
    TEXT_ON_DARK,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    WHITE,
    with_alpha,
)
from ui.theme.effects import grad_hero

_PAD_X = 48
_HERO_H = 340


def _pick_category_hero_image(items: list) -> str:
    for it in items:
        g = getattr(it, "gambar", "") or ""
        if g and resolve_path(g):
            return g
    return getattr(items[0], "gambar", "") if items else ""


def build_category(page: ft.Page, router, kategori: str) -> ft.Column:
    """Bangun halaman daftar konten satu kategori."""
    label = KATEGORI_LABEL.get(kategori, kategori)
    desc = KATEGORI_DESC.get(kategori, "")
    items = get_all_konten(kategori)
    win_w = int(page.window.width or page.width or 1280)
    inner_w = max(640, win_w - 2 * _PAD_X)

    sample_src = get_image_src(_pick_category_hero_image(items), kategori, max_side=1920)
    back = ft.FilledButton(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.ARROW_BACK_ROUNDED, color=WHITE, size=20),
                ft.Text(
                    "Beranda",
                    font_family="PlusJakartaSans",
                    size=16,
                    color=WHITE,
                    weight=ft.FontWeight.BOLD,
                ),
            ],
            spacing=8,
            tight=True,
        ),
        on_click=lambda _: router.go_home(),
        bgcolor=with_alpha(PRIMARY_TEAL, "D8"),
        height=50,
        left=_PAD_X,
        top=24,
        style=ft.ButtonStyle(
            side=ft.BorderSide(1.5, ACCENT_GOLD),
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding(left=18, top=0, right=18, bottom=0),
        ),
    )
    title_block = ft.Column(
        [
            TumpalBadge(f"{len(items)} KONTEN BUDAYA", variant="gold", size=14),
            ft.Text(
                label,
                font_family="PlayfairDisplay",
                size=48,
                weight=ft.FontWeight.BOLD,
                color=WHITE,
                max_lines=1,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
            ft.Text(
                desc,
                font_family="PlusJakartaSans",
                size=20,
                color=with_alpha(TEXT_ON_DARK, "EC"),
                max_lines=2,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
        ],
        spacing=8,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.START,
        left=_PAD_X,
        right=_PAD_X,
        bottom=34,
    )
    mini_hero = ft.Container(
        content=ft.Stack(
            [
                ft.Image(
                    src=sample_src,
                    fit=ft.BoxFit.COVER,
                    width=win_w,
                    height=_HERO_H,
                    error_content=build_tumpal_fallback(kategori),
                    left=0,
                    top=0,
                    right=0,
                    bottom=0,
                ),
                ft.Container(left=0, top=0, right=0, bottom=0, gradient=grad_hero()),
                CornerOrnament(size=32, corner="top_right", right=20, top=20),
                CornerOrnament(size=32, corner="bottom_right", right=20, bottom=16),
                back,
                title_block,
            ],
            height=_HERO_H,
        ),
        height=_HERO_H,
        bgcolor=PRIMARY_TEAL,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
    )
    hero_border = tumpal_hero_border(width=win_w, height=26)

    # ── Grid foto konten (setiap baris terisi penuh tanpa sel kosong)
    if not items:
        grid_content: ft.Control = ft.Container(
            bgcolor=SURFACE_IVORY,
            border=ft.Border.all(1.5, BORDER_SUBTLE),
            border_radius=16,
            padding=40,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                [
                    ft.Icon(
                        ft.Icons.PHOTO_LIBRARY_OUTLINED,
                        size=72,
                        color=with_alpha(ACCENT_GOLD, "99"),
                    ),
                    ft.Text(
                        "Belum ada yang cocok, coba kategori lain",
                        font_family="PlayfairDisplay",
                        size=28,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        f"Konten untuk kategori {label} belum tersedia saat ini.",
                        font_family="PlusJakartaSans",
                        size=20,
                        color=TEXT_SECONDARY,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=12,
            ),
        )
    else:
        ncol = columns_for(inner_w)
        rows: list[ft.Control] = []
        for i in range(0, len(items), ncol):
            chunk = items[i : i + ncol]
            rows.append(
                ft.Row(
                    [
                        PhotoCard(
                            title=it.judul,
                            kategori=it.kategori,
                            image_path=it.gambar,
                            on_click=lambda _, item=it: router.go_detail(item),
                            height=280,
                            expand=1,
                            subtitle=it.deskripsi or "",
                        )
                        for it in chunk
                    ],
                    spacing=14,
                )
            )
        grid_content = ft.Column(
            rows,
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    divider = ft.Container(
        content=tumpal_divider(max(240, min(800, inner_w)), 24),
        alignment=ft.Alignment.CENTER,
    )

    return ft.Column(
        [
            mini_hero,
            hero_border,
            ft.Container(
                content=ft.Column(
                    [
                        ft.Container(height=36),
                        grid_content,
                        ft.Container(height=36),
                        divider,
                        ft.Container(height=36),
                    ],
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=ft.Padding(left=_PAD_X, top=0, right=_PAD_X, bottom=0),
                bgcolor=BG_CREAM,
            ),
        ],
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
