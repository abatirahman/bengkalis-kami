"""ui/pages/home.py – Halaman Beranda: hero carousel + bento grid + kategori berfoto."""
from __future__ import annotations
import flet as ft
from app.config import KATEGORI_DESC, KATEGORI_LABEL
from ui.theme.colors import BG_CREAM, PRIMARY_TEAL, ACCENT_GOLD, TEXT_PRIMARY, TEXT_SECONDARY, WHITE
from ui.theme.effects import grad_vertical
from ui.components.hero_carousel import HeroCarousel
from ui.components.bento_grid import BentoGrid
from ui.components.category_card import CategoryCard
from ui.components.tumpal import TumpalBadge
from services.content_service import get_featured, get_all_konten, get_hitung
from services.image_service import get_image_src


def _section_header(title: str, subtitle: str = "") -> ft.Column:
    """Header seksi dengan garis emas dekoratif."""
    children = [
        ft.Container(height=4, width=48, bgcolor=ACCENT_GOLD, border_radius=2),
        ft.Text(title, font_family="PlayfairDisplay", size=36,
                weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
    ]
    if subtitle:
        children.append(ft.Text(subtitle, font_family="PlusJakartaSans",
                                size=18, color=TEXT_SECONDARY))
    return ft.Column(children, spacing=8, tight=True)


def build_home(page: ft.Page, router) -> ft.Column:
    """
    Bangun konten halaman Beranda.
    Mengembalikan ft.Column yang bisa di-scroll.
    """
    # ── Data
    featured = get_featured(8)
    hitung   = get_hitung()
    win_w    = int(page.width or 1280)

    # ── Hero Carousel
    carousel = HeroCarousel(
        items=featured[:6],
        on_item_click=lambda item: router.go_detail(item),
        height=max(460, int(page.height * 0.58)) if page.height else 520,
    )

    # ── Bento Grid
    bento_items = featured[:]  # semua konten terbaru
    # Ambil lebih banyak untuk grid
    for kat in KATEGORI_LABEL:
        bento_items += get_all_konten(kat)
    # Deduplikasi berdasarkan id
    seen: set[int] = set()
    deduped = []
    for item in bento_items:
        if item.id not in seen:
            seen.add(item.id)
            deduped.append(item)
    bento_items = deduped[:18]

    bento_header = ft.Container(
        content=_section_header("Galeri Budaya",
                                "Koleksi foto budaya Kabupaten Bengkalis"),
        padding=ft.Padding(left=48, top=48, right=48, bottom=20),
    )

    bento_grid = BentoGrid(
        items=bento_items,
        on_item_click=lambda item: router.go_detail(item),
        win_width=win_w,
    )
    bento_wrap = ft.Container(
        content=bento_grid,
        padding=ft.Padding(left=48, top=0, right=48, bottom=0),
    )

    # ── Kategori berfoto
    kat_header = ft.Container(
        content=_section_header("Jelajahi Kategori",
                                "Lima warisan budaya negeri istimewa Bengkalis"),
        padding=ft.Padding(left=48, top=56, right=48, bottom=20),
    )

    kat_cards: list[ft.Control] = []
    for kat, label in KATEGORI_LABEL.items():
        # Ambil foto dari konten pertama kategori ini
        items_kat = get_all_konten(kat)
        sample    = items_kat[0].gambar if items_kat else ""
        card = CategoryCard(
            kategori=kat,
            label=label,
            description=KATEGORI_DESC.get(kat, ""),
            count=hitung.get(kat, 0),
            sample_image=sample,
            on_click=lambda _, k=kat: router.go_category(k),
            height=300,
            expand=1,
        )
        kat_cards.append(card)

    kat_row = ft.Container(
        content=ft.Row(kat_cards, spacing=12, expand=False),
        padding=ft.Padding(left=48, top=0, right=48, bottom=0),
    )

    # ── Footer minimal
    footer = ft.Container(
        content=ft.Column([
            ft.Divider(color=ACCENT_GOLD + "40", thickness=1),
            ft.Row([
                ft.Text("© 2026 Bengkalis Kami",
                        font_family="PlusJakartaSans",
                        size=14, color=TEXT_SECONDARY),
                ft.Text("Lembaga Adat Melayu Riau — Kabupaten Bengkalis",
                        font_family="PlusJakartaSans",
                        size=14, color=TEXT_SECONDARY),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ], spacing=12),
        padding=ft.Padding(left=48, top=24, right=48, bottom=24),
        bgcolor=BG_CREAM,
    )

    # ── Rakit seluruh halaman (tanpa scroll di sini, scroll ada di luar)
    content = ft.Column([
        carousel,
        bento_header,
        bento_wrap,
        kat_header,
        kat_row,
        ft.Container(height=48),
        footer,
    ], spacing=0, scroll=None,
       horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    # ── Simpan referensi bento untuk resize
    content._bento_grid = bento_grid
    content._bento_items = bento_items

    return content
