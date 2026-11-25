"""ui/pages/detail.py – Halaman detail konten: foto hero besar, teks, galeri."""
from __future__ import annotations
import flet as ft
from app.config import KATEGORI_LABEL
from ui.theme.colors import (BG_CREAM, SURFACE_IVORY, PRIMARY_TEAL, ACCENT_GOLD,
                              TEXT_PRIMARY, TEXT_SECONDARY, WHITE, ACCENT_MAROON)
from ui.theme.effects import grad_hero, shadow_sm, anim
from ui.components.tumpal import TumpalBadge, tumpal_divider
from ui.components.lightbox import Lightbox
from services.image_service import get_image_src
from services.content_service import get_all_konten


def build_detail(page: ft.Page, router, item) -> ft.Column:
    """Halaman detail satu konten."""

    lb = Lightbox(page)
    kat_label = KATEGORI_LABEL.get(item.kategori, item.kategori)

    # ── Hero foto besar
    img_src = get_image_src(item.gambar, item.kategori)
    hero_photo = ft.Image(
        src=img_src, fit=ft.BoxFit.COVER, expand=True,
        error_content=ft.Container(bgcolor=PRIMARY_TEAL, expand=True),
    )
    hero_overlay = ft.Container(expand=True, gradient=grad_hero())

    back_btn = ft.TextButton(
        content=ft.Row([
            ft.Icon(ft.Icons.ARROW_BACK_ROUNDED, color=WHITE, size=20),
            ft.Text("Kembali", font_family="PlusJakartaSans",
                    size=16, color=WHITE, weight=ft.FontWeight.W_600),
        ], spacing=6, tight=True),
        on_click=lambda _: router.go_back(),
        style=ft.ButtonStyle(
            bgcolor="#FFFFFF20",
            shape=ft.RoundedRectangleBorder(radius=8),
            padding=ft.Padding(left=16, top=10, right=16, bottom=10),
            overlay_color="#FFFFFF18",
        ),
    )

    hero_text = ft.Column([
        TumpalBadge(kat_label, variant="gold"),
        ft.Container(height=8),
        ft.Text(item.judul,
                font_family="PlayfairDisplay",
                size=48, weight=ft.FontWeight.BOLD,
                color=WHITE, max_lines=3,
                overflow=ft.TextOverflow.ELLIPSIS),
    ], spacing=4, tight=True)

    hero_stack = ft.Stack([
        hero_photo,
        hero_overlay,
        # Tombol kembali kiri atas
        ft.Container(
            content=back_btn,
            alignment=ft.Alignment.TOP_LEFT,
            padding=ft.Padding(left=48, top=24),
        ),
        # Teks di kiri bawah
        ft.Container(
            content=hero_text,
            alignment=ft.Alignment.BOTTOM_LEFT,
            padding=ft.Padding(left=48, bottom=48, right=200),
        ),
    ], expand=True)

    hero = ft.Container(content=hero_stack, height=480,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS)

    # ── Konten utama
    main_text = item.tampilkan()
    text_body = ft.Container(
        content=ft.Text(
            main_text,
            font_family="PlusJakartaSans",
            size=20, color=TEXT_PRIMARY,
            line_spacing=10,
            selectable=True,
        ),
        padding=ft.Padding(left=48, top=32, right=48, bottom=32),
        bgcolor=SURFACE_IVORY,
        border_radius=12,
    )

    # ── Galeri foto (bila ada lebih dari 1)
    galeri_items: list[str] = []
    if hasattr(item, "galeri") and item.galeri:
        galeri_items = item.galeri
    elif item.gambar:
        galeri_items = [item.gambar]

    galeri_section = _build_galeri(galeri_items, item.kategori, lb)

    # ── Konten terkait
    terkait_section = _build_terkait(item, router)

    # ── Divider tumpal
    divider = ft.Container(
        content=ft.Row([tumpal_divider(800, 20)], expand=False),
        alignment=ft.Alignment.CENTER,
        margin=ft.Margin(left=0, top=24, right=0, bottom=24),
    )

    # ── Tombol kembali bawah
    bottom_back = ft.Container(
        content=ft.FilledButton(
            content=ft.Row([
                ft.Icon(ft.Icons.ARROW_BACK_ROUNDED, color=WHITE, size=20),
                ft.Text("Kembali", font_family="PlusJakartaSans",
                        size=18, color=WHITE, weight=ft.FontWeight.BOLD),
            ], spacing=8, tight=True),
            on_click=lambda _: router.go_back(),
            bgcolor=PRIMARY_TEAL,
            height=60,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=12),
                shadow_color="#0F3D3E60",
                elevation=4,
            ),
        ),
        padding=ft.Padding(left=48, top=0, right=48, bottom=0),
        alignment=ft.Alignment.CENTER_LEFT,
    )

    return ft.Column([
        hero,
        ft.Container(
            content=ft.Column([
                ft.Container(height=32),
                text_body,
                ft.Container(height=16),
                galeri_section,
                divider,
                terkait_section,
                ft.Container(height=32),
                bottom_back,
                ft.Container(height=48),
            ], spacing=0),
            padding=ft.Padding(left=48, top=0, right=48, bottom=0),
            bgcolor=BG_CREAM,
        ),
    ], spacing=0)


def _build_galeri(paths: list[str], kategori: str, lb: Lightbox) -> ft.Container:
    """Grid galeri foto kecil, klik untuk lightbox."""
    if not paths or len(paths) <= 1:
        return ft.Container()

    thumbs: list[ft.Control] = []
    for i, p in enumerate(paths):
        src = get_image_src(p, kategori)
        idx = i  # capture
        thumb = ft.GestureDetector(
            content=ft.Container(
                content=ft.Image(src=src, fit=ft.BoxFit.COVER, expand=True),
                width=140, height=100,
                border_radius=8,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                shadow=[ft.BoxShadow(blur_radius=8, color="#14201F28",
                                     offset=ft.Offset(0, 2))],
            ),
            on_tap=lambda _, ii=idx: lb.open(paths, ii, kategori),
            mouse_cursor=ft.MouseCursor.CLICK,
        )
        thumbs.append(thumb)

    return ft.Container(
        content=ft.Column([
            ft.Text("Galeri Foto", font_family="PlayfairDisplay",
                    size=24, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
            ft.Container(height=8),
            ft.Row(thumbs, spacing=10, wrap=True),
        ], spacing=0),
        padding=ft.Padding(left=0, top=16, right=0, bottom=16),
    )


def _build_terkait(item, router) -> ft.Container:
    """Kartu konten terkait (kategori sama, beda ID)."""
    terkait = [i for i in get_all_konten(item.kategori)
               if i.id != item.id][:4]
    if not terkait:
        return ft.Container()

    from ui.components.photo_card import PhotoCard

    cards = [
        PhotoCard(
            title=t.judul,
            kategori=t.kategori,
            image_path=t.gambar,
            on_click=lambda _, ti=t: router.go_detail(ti),
            height=200,
            expand=1,
            subtitle=(t.deskripsi or "")[:60],
        )
        for t in terkait
    ]

    return ft.Container(
        content=ft.Column([
            ft.Text("Konten Terkait", font_family="PlayfairDisplay",
                    size=24, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
            ft.Container(height=12),
            ft.Row(cards, spacing=10, expand=False),
        ], spacing=0),
        padding=ft.Padding(left=0, top=16, right=0, bottom=16),
    )
