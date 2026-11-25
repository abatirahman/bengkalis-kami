"""ui/pages/search.py – Halaman pencarian dengan chip kategori & grid hasil foto."""
from __future__ import annotations
import flet as ft
from app.config import KATEGORI_LABEL
from ui.theme.colors import (BG_CREAM, PRIMARY_TEAL, ACCENT_GOLD,
                              TEXT_PRIMARY, TEXT_SECONDARY, SURFACE_IVORY, WHITE)
from ui.components.photo_card import PhotoCard
from services.content_service import search_konten


def build_search(page: ft.Page, router, kata_awal: str = "") -> ft.Column:
    """Halaman pencarian dengan grid foto hasil."""
    win_w    = int(page.width or 1280)
    _results: list = []

    # ── Kolom pencarian besar
    search_field = ft.TextField(
        value=kata_awal,
        hint_text="Cari budaya Bengkalis...",
        hint_style=ft.TextStyle(font_family="PlusJakartaSans",
                                size=20, color=TEXT_SECONDARY),
        text_style=ft.TextStyle(font_family="PlusJakartaSans",
                                size=20, color=TEXT_PRIMARY),
        bgcolor=SURFACE_IVORY,
        border_color=ACCENT_GOLD + "60",
        focused_border_color=ACCENT_GOLD,
        border_radius=12,
        height=64,
        content_padding=ft.Padding(left=24, top=16, right=24, bottom=16),
        prefix_icon=ft.Icons.SEARCH_ROUNDED,
        suffix_icon=ft.Icons.CLOSE_ROUNDED,
        expand=True,
    )

    result_col = ft.Column(spacing=16, scroll=None)

    def do_search(kata: str = ""):
        kata = kata.strip() or search_field.value.strip()
        result_col.controls.clear()
        if not kata:
            result_col.controls.append(_empty_state("Ketik kata kunci di atas untuk mencari."))
            page.update()
            return
        items = search_konten(kata)
        if not items:
            result_col.controls.append(_empty_state(
                f"Tidak ada hasil untuk '{kata}'.\nCoba kata lain atau periksa ejaan."))
            page.update()
            return
        # Header hasil
        result_col.controls.append(
            ft.Text(f"{len(items)} hasil untuk '{kata}'",
                    font_family="PlusJakartaSans",
                    size=18, color=TEXT_SECONDARY))
        # Grid 4-col
        ncol = 4 if win_w >= 1280 else (3 if win_w >= 960 else 2)
        for i in range(0, len(items), ncol):
            chunk = items[i:i + ncol]
            row   = ft.Row([
                PhotoCard(
                    title=it.judul,
                    kategori=it.kategori,
                    image_path=it.gambar,
                    on_click=lambda _, item=it: router.go_detail(item),
                    height=240,
                    expand=1,
                    subtitle=KATEGORI_LABEL.get(it.kategori, it.kategori),
                )
                for it in chunk
            ], spacing=12)
            result_col.controls.append(row)
        page.update()

    # Chip kategori (saran cepat)
    chip_row = ft.Row(spacing=8, wrap=True)
    for kat, label in KATEGORI_LABEL.items():
        chip = ft.GestureDetector(
            content=ft.Container(
                content=ft.Text(label, font_family="PlusJakartaSans",
                                size=15, color=WHITE,
                                weight=ft.FontWeight.W_600),
                bgcolor=PRIMARY_TEAL,
                border_radius=20,
                padding=ft.Padding(left=16, top=10, right=16, bottom=10),
                shadow=[ft.BoxShadow(blur_radius=6, color="#0F3D3E30",
                                     offset=ft.Offset(0, 2))],
            ),
            on_tap=lambda _, k=kat, l=label: (
                setattr(search_field, "value", l),
                do_search(l),
            ),
            mouse_cursor=ft.MouseCursor.CLICK,
        )
        chip_row.controls.append(chip)

    search_field.on_submit = lambda e: do_search()

    search_area = ft.Container(
        content=ft.Column([
            ft.Text("Cari Budaya Bengkalis",
                    font_family="PlayfairDisplay",
                    size=40, weight=ft.FontWeight.BOLD,
                    color=TEXT_PRIMARY),
            ft.Container(height=8),
            ft.Text("Temukan konten sejarah, makanan, pakaian, kesenian, dan tradisi",
                    font_family="PlusJakartaSans",
                    size=18, color=TEXT_SECONDARY),
            ft.Container(height=24),
            ft.Row([search_field,
                    ft.FilledButton(
                        "Cari",
                        on_click=lambda _: do_search(),
                        bgcolor=ACCENT_GOLD,
                        color="#14201F",
                        height=64,
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=12),
                            padding=ft.Padding(left=28, top=0, right=28, bottom=0),
                            text_style=ft.TextStyle(
                                font_family="PlusJakartaSans",
                                size=18, weight=ft.FontWeight.BOLD),
                        ),
                    )], spacing=12),
            ft.Container(height=16),
            ft.Text("Jelajahi kategori:", font_family="PlusJakartaSans",
                    size=16, color=TEXT_SECONDARY),
            ft.Container(height=8),
            chip_row,
        ], spacing=0),
        padding=ft.Padding(left=48, right=48, top=56, bottom=40),
        bgcolor=SURFACE_IVORY,
        border_radius=ft.BorderRadius(bottom_left=20, bottom_right=20),
        shadow=[ft.BoxShadow(blur_radius=16, color="#14201F14",
                             offset=ft.Offset(0, 4))],
    )

    # Jalankan pencarian awal jika ada kata
    if kata_awal:
        import threading
        threading.Timer(0.1, lambda: do_search(kata_awal)).start()
    else:
        result_col.controls.append(_empty_state(
            "Masukkan kata kunci untuk mencari budaya Bengkalis."))

    return ft.Column([
        search_area,
        ft.Container(
            content=result_col,
            padding=ft.Padding(left=48, top=32, right=48, bottom=32),
            bgcolor=BG_CREAM,
            expand=True,
        ),
    ], spacing=0, expand=True)


def _empty_state(msg: str) -> ft.Container:
    return ft.Container(
        content=ft.Column([
            ft.Icon(ft.Icons.SEARCH_OFF_ROUNDED, size=72,
                    color=ACCENT_GOLD + "60"),
            ft.Text(msg, font_family="PlusJakartaSans",
                    size=20, color=TEXT_SECONDARY,
                    text_align=ft.TextAlign.CENTER),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER,
           alignment=ft.MainAxisAlignment.CENTER, spacing=16),
        alignment=ft.Alignment.CENTER,
        height=280,
    )
