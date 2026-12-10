"""ui/pages/home.py – Halaman Beranda: Hero Carousel + Bento Grid + 5 Kartu Kategori Berfoto."""
from __future__ import annotations
import flet as ft
from app.config import HERO_MAX_ITEMS, KATEGORI_DESC, KATEGORI_LABEL
from services.content_service import (
    get_all_konten,
    get_featured,
    get_hero_slides,
    get_hitung,
)
from services.image_service import resolve_path
from ui.components.bento_grid import BentoGrid
from ui.components.category_card import CategoryCard
from ui.components.hero_carousel import HeroCarousel
from ui.components.tumpal import tumpal_divider
from ui.theme.colors import ACCENT_GOLD, BG_CREAM, TEXT_PRIMARY, TEXT_SECONDARY, with_alpha

_PAD_X = 48


def _section_header(title: str, subtitle: str = "") -> ft.Column:
    """Header seksi dengan garis aksen Emas Songket."""
    children: list[ft.Control] = [
        ft.Container(height=4, width=52, bgcolor=ACCENT_GOLD, border_radius=2),
        ft.Text(
            title,
            font_family="PlayfairDisplay",
            size=34,
            weight=ft.FontWeight.BOLD,
            color=TEXT_PRIMARY,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        ),
    ]
    if subtitle:
        children.append(
            ft.Text(
                subtitle,
                font_family="PlusJakartaSans",
                size=18,
                color=TEXT_SECONDARY,
                max_lines=2,
                overflow=ft.TextOverflow.ELLIPSIS,
            )
        )
    return ft.Column(
        children,
        spacing=8,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.START,
    )


def _empty_note(text: str) -> ft.Container:
    return ft.Container(
        content=ft.Text(
            text,
            font_family="PlusJakartaSans",
            size=20,
            color=TEXT_SECONDARY,
            text_align=ft.TextAlign.CENTER,
        ),
        alignment=ft.Alignment.CENTER,
        height=160,
    )


def _pick_best_sample_image(items: list) -> str:
    """Pilih gambar pertama pada kategori yang file fotonya tersedia di disk."""
    for it in items:
        g = getattr(it, "gambar", "") or ""
        if g and resolve_path(g):
            return g
    return getattr(items[0], "gambar", "") if items else ""


def build_home(page: ft.Page, router) -> ft.Column:
    """Bangun konten halaman Beranda (ft.Column; scroll ada di luar)."""
    featured = get_featured(10)
    hitung = get_hitung()
    win_w = int(page.width or page.window.width or 1280)
    win_h = int(page.height or page.window.height or 720)
    inner_w = max(640, win_w - 2 * _PAD_X)

    # ── 1. Hero Carousel (maks HERO_MAX_ITEMS slide, framed photo split hero)
    hero_slides = get_hero_slides(max_items=HERO_MAX_ITEMS)
    hero_h = (
        max(580, min(820, int(win_h * 0.72)))
        if win_w < 1000
        else max(460, min(820, int(win_h * 0.65)))
    )
    carousel = HeroCarousel(
        items=[it for it, _ in hero_slides],
        hero_images=[h for _, h in hero_slides],
        on_item_click=lambda item: router.go_detail(item),
        height=hero_h,
        win_width=win_w,
    )

    # ── 2. Bento Grid: minimal 6 kartu bervariasi (2x2, 1x2, 2x1, 1x1) tanpa sel kosong
    hero_candidates = sorted(
        featured,
        key=lambda it: (0 if resolve_path(getattr(it, "gambar", "")) else 1, -(it.id or 0)),
    )
    bento_items: list = []
    seen: set[int] = set()
    for item in hero_candidates + [i for kat in KATEGORI_LABEL for i in get_all_konten(kat)]:
        if item.id not in seen:
            seen.add(item.id)
            bento_items.append(item)
    bento_items = bento_items[:15]

    bento_header = ft.Container(
        content=_section_header(
            "Galeri Budaya Pilihan",
            "Koleksi warisan budaya Melayu Kabupaten Bengkalis dalam tata letak majalah museum",
        ),
        padding=ft.Padding(left=_PAD_X, top=44, right=_PAD_X, bottom=22),
    )
    if bento_items:
        bento_body: ft.Control = BentoGrid(
            items=bento_items,
            on_item_click=lambda item: router.go_detail(item),
            win_width=inner_w,
        )
    else:
        bento_body = _empty_note("Belum ada konten budaya di database.")
    bento_wrap = ft.Container(
        content=bento_body,
        padding=ft.Padding(left=_PAD_X, top=0, right=_PAD_X, bottom=0),
    )

    # Pembatas motif Tumpal antar seksi
    mid_divider = ft.Container(
        content=tumpal_divider(width=min(860, inner_w), height=24),
        alignment=ft.Alignment.CENTER,
        padding=ft.Padding(left=_PAD_X, top=44, right=_PAD_X, bottom=8),
    )

    # ── 3. Seksi Kategori Berfoto (5 kartu besar dengan jumlah & nama kategori, palet tunggal)
    kat_header = ft.Container(
        content=_section_header(
            "Jelajahi Kategori Budaya",
            "Lima pilar warisan budaya Melayu Negeri Istimewa Kabupaten Bengkalis",
        ),
        padding=ft.Padding(left=_PAD_X, top=28, right=_PAD_X, bottom=22),
    )
    kat_cards: list[ft.Control] = []
    for kat, label in KATEGORI_LABEL.items():
        items_kat = get_all_konten(kat)
        sample = _pick_best_sample_image(items_kat)
        kat_cards.append(
            CategoryCard(
                kategori=kat,
                label=label,
                description=KATEGORI_DESC.get(kat, ""),
                count=hitung.get(kat, 0),
                sample_image=sample,
                on_click=lambda _, k=kat: router.go_category(k),
                height=310,
                expand=1,
            )
        )
    kat_row = ft.Container(
        content=ft.Row(
            kat_cards,
            spacing=14,
            vertical_alignment=ft.CrossAxisAlignment.START,
        ),
        padding=ft.Padding(left=_PAD_X, top=0, right=_PAD_X, bottom=0),
    )

    # ── 4. Footer
    footer = ft.Container(
        content=ft.Column(
            [
                ft.Divider(color=with_alpha(ACCENT_GOLD, "50"), thickness=1),
                ft.Row(
                    [
                        ft.Text(
                            "2026 Bengkalis Kami — Galeri Budaya Digital",
                            font_family="PlusJakartaSans",
                            size=15,
                            color=TEXT_SECONDARY,
                        ),
                        ft.Text(
                            "Warisan Budaya Melayu — Kabupaten Bengkalis",
                            font_family="PlusJakartaSans",
                            size=15,
                            weight=ft.FontWeight.W_600,
                            color=TEXT_SECONDARY,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            spacing=12,
        ),
        padding=ft.Padding(left=_PAD_X, top=24, right=_PAD_X, bottom=28),
        bgcolor=BG_CREAM,
    )

    return ft.Column(
        [
            carousel,
            bento_header,
            bento_wrap,
            mid_divider,
            kat_header,
            kat_row,
            ft.Container(height=48),
            footer,
        ],
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
