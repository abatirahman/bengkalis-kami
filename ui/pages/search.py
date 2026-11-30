"""ui/pages/search.py – Halaman pencarian dengan chip kategori, tipografi besar, & grid foto."""
from __future__ import annotations
import logging
import flet as ft
from app.config import KATEGORI_LABEL
from services.content_service import get_all_konten, search_konten
from ui.components.bento_grid import columns_for
from ui.components.photo_card import PhotoCard
from ui.components.tumpal import tumpal_divider
from ui.theme.colors import (
    ACCENT_GOLD,
    ACCENT_MAROON,
    BG_CREAM,
    BORDER_SUBTLE,
    PRIMARY_TEAL,
    SURFACE_IVORY,
    TEXT_ON_GOLD,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    WHITE,
    with_alpha,
)

log = logging.getLogger("bengkalis")
_PAD_X = 48


def _state_box(icon, title: str, subtitle: str = "", color: str | None = None) -> ft.Container:
    controls: list[ft.Control] = [
        ft.Icon(icon, size=72, color=color or ACCENT_GOLD),
        ft.Text(
            title,
            font_family="PlayfairDisplay",
            size=28,
            weight=ft.FontWeight.BOLD,
            color=TEXT_PRIMARY,
            text_align=ft.TextAlign.CENTER,
        ),
    ]
    if subtitle:
        controls.append(
            ft.Text(
                subtitle,
                font_family="PlusJakartaSans",
                size=20,
                color=TEXT_SECONDARY,
                text_align=ft.TextAlign.CENTER,
            )
        )
    return ft.Container(
        bgcolor=SURFACE_IVORY,
        border=ft.Border.all(1.5, BORDER_SUBTLE),
        border_radius=16,
        padding=40,
        content=ft.Column(
            controls,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=12,
        ),
        alignment=ft.Alignment.CENTER,
    )


def build_search(page: ft.Page, router, kata_awal: str = "") -> ft.Column:
    """Bangun halaman pencarian: kolom teks, chip filter kategori, dan grid foto hasil."""
    win_w = int(page.window.width or page.width or 1280)
    inner_w = max(640, win_w - 2 * _PAD_X)
    ncol = columns_for(inner_w)
    active: dict[str, str | None] = {"kat": None}
    chips: dict[str, ft.Container] = {}

    search_field = ft.TextField(
        value=kata_awal,
        hint_text="Ketik kata kunci budaya (misal: zapin, lempuk, penjara, lampu colok)...",
        hint_style=ft.TextStyle(
            font_family="PlusJakartaSans",
            size=20,
            color=TEXT_SECONDARY,
        ),
        text_style=ft.TextStyle(
            font_family="PlusJakartaSans",
            size=20,
            color=TEXT_PRIMARY,
        ),
        bgcolor=WHITE,
        border_color=with_alpha(ACCENT_GOLD, "AA"),
        focused_border_color=ACCENT_GOLD,
        border_radius=12,
        height=62,
        content_padding=ft.Padding(left=20, top=16, right=20, bottom=16),
        prefix_icon=ft.Icons.SEARCH_ROUNDED,
        expand=True,
    )
    result_col = ft.Column(
        spacing=18,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    def _grid(items: list) -> list[ft.Control]:
        rows: list[ft.Control] = []
        for i in range(0, len(items), ncol):
            rows.append(
                ft.Row(
                    [
                        PhotoCard(
                            title=it.judul,
                            kategori=it.kategori,
                            image_path=it.gambar,
                            on_click=lambda _, item=it: router.go_detail(item),
                            height=260,
                            expand=1,
                            subtitle=it.deskripsi or "",
                        )
                        for it in items[i : i + ncol]
                    ],
                    spacing=14,
                )
            )
        return rows

    def _render(kata: str, kat: str | None) -> None:
        result_col.controls.clear()
        try:
            if kat:
                items = get_all_konten(kat)
                judul = f"Menampilkan {len(items)} konten dalam kategori {KATEGORI_LABEL.get(kat, kat)}"
            elif kata:
                items = search_konten(kata)
                judul = f"Ditemukan {len(items)} hasil pencarian untuk '{kata}'"
            else:
                # Secara default tampilkan semua koleksi budaya agar halaman tidak terasa kosong
                all_items = []
                for k in KATEGORI_LABEL:
                    all_items.extend(get_all_konten(k))
                if all_items:
                    result_col.controls.append(
                        ft.Text(
                            f"Menampilkan seluruh koleksi budaya ({len(all_items)} konten). Ketik kata kunci atau pilih kategori untuk menyaring.",
                            font_family="PlusJakartaSans",
                            size=20,
                            color=TEXT_SECONDARY,
                        )
                    )
                    result_col.controls.extend(_grid(all_items))
                else:
                    result_col.controls.append(
                        _state_box(
                            ft.Icons.SEARCH_ROUNDED,
                            "Mulai Jelajahi Budaya Bengkalis",
                            "Ketik kata kunci atau pilih salah satu kategori di atas.",
                        )
                    )
                return
        except Exception as e:
            log.exception("Pencarian gagal")
            result_col.controls.append(
                _state_box(
                    ft.Icons.CLOUD_OFF_ROUNDED,
                    "Data tidak bisa dimuat",
                    str(e),
                    color=ACCENT_MAROON,
                )
            )
            return

        if not items:
            result_col.controls.append(
                _state_box(
                    ft.Icons.SEARCH_OFF_ROUNDED,
                    "Belum ada yang cocok, coba kata lain",
                    (
                        f"Tidak ditemukan konten untuk kata kunci '{kata}'. Periksa ejaan atau pilih kategori budaya di atas."
                        if kata
                        else "Belum ada konten pada kategori yang dipilih."
                    ),
                )
            )
            return

        result_col.controls.append(
            ft.Text(
                judul,
                font_family="PlusJakartaSans",
                size=20,
                weight=ft.FontWeight.W_600,
                color=PRIMARY_TEAL,
            )
        )
        result_col.controls.extend(_grid(items))

    def _paint_chips() -> None:
        for k, c in chips.items():
            is_sel = active["kat"] == k
            c.bgcolor = ACCENT_GOLD if is_sel else PRIMARY_TEAL
            txt = c.content
            txt.color = TEXT_ON_GOLD if is_sel else WHITE

    def _refresh() -> None:
        _paint_chips()
        try:
            page.update()
        except Exception:
            log.exception("page.update gagal di halaman pencarian")

    def do_search(_=None) -> None:
        active["kat"] = None
        _render((search_field.value or "").strip(), None)
        _refresh()

    def do_filter(kat: str | None) -> None:
        if kat is None:
            active["kat"] = None
        else:
            active["kat"] = kat if active["kat"] != kat else None
        search_field.value = ""
        _render("", active["kat"])
        _refresh()

    search_field.on_submit = do_search

    # ── Chip kategori
    chip_row = ft.Row(spacing=10, run_spacing=10, wrap=True)
    all_chip_txt = ft.Text(
        "Semua Koleksi",
        font_family="PlusJakartaSans",
        size=16,
        color=TEXT_ON_GOLD,
        weight=ft.FontWeight.BOLD,
    )
    all_chip = ft.Container(
        content=all_chip_txt,
        bgcolor=ACCENT_GOLD,
        border_radius=22,
        padding=ft.Padding(left=18, top=10, right=18, bottom=10),
        ink=True,
        on_click=lambda _: do_filter(None),
    )
    chips[None] = all_chip  # type: ignore[index]
    chip_row.controls.append(all_chip)

    for kat, label in KATEGORI_LABEL.items():
        chip_txt = ft.Text(
            label,
            font_family="PlusJakartaSans",
            size=16,
            color=WHITE,
            weight=ft.FontWeight.BOLD,
        )
        chip = ft.Container(
            content=chip_txt,
            bgcolor=PRIMARY_TEAL,
            border_radius=22,
            padding=ft.Padding(left=18, top=10, right=18, bottom=10),
            ink=True,
            on_click=lambda _, k=kat: do_filter(k),
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        )
        chips[kat] = chip
        chip_row.controls.append(chip)

    search_area = ft.Container(
        content=ft.Column(
            [
                ft.Container(width=52, height=4, bgcolor=ACCENT_GOLD, border_radius=2),
                ft.Text(
                    "Cari Budaya Bengkalis",
                    font_family="PlayfairDisplay",
                    size=40,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT_PRIMARY,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Text(
                    "Temukan khazanah sejarah, makanan khas, pakaian adat, kesenian, dan tradisi Melayu Kabupaten Bengkalis",
                    font_family="PlusJakartaSans",
                    size=20,
                    color=TEXT_SECONDARY,
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Container(height=6),
                ft.Row(
                    [
                        search_field,
                        ft.FilledButton(
                            "Cari Budaya",
                            on_click=do_search,
                            bgcolor=ACCENT_GOLD,
                            color=TEXT_ON_GOLD,
                            height=62,
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=12),
                                padding=ft.Padding(left=28, top=0, right=28, bottom=0),
                                text_style=ft.TextStyle(
                                    font_family="PlusJakartaSans",
                                    size=18,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ),
                        ),
                    ],
                    spacing=12,
                ),
                ft.Row(
                    [
                        ft.Text(
                            "Saring berdasarkan kategori:",
                            font_family="PlusJakartaSans",
                            size=17,
                            weight=ft.FontWeight.W_600,
                            color=TEXT_SECONDARY,
                        ),
                        chip_row,
                    ],
                    spacing=14,
                    wrap=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        padding=ft.Padding(left=_PAD_X, right=_PAD_X, top=40, bottom=32),
        bgcolor=SURFACE_IVORY,
        border=ft.Border(bottom=ft.BorderSide(1.5, BORDER_SUBTLE)),
    )

    _render(kata_awal.strip(), None)
    _paint_chips()

    divider = ft.Container(
        content=tumpal_divider(max(240, min(800, inner_w)), 24),
        alignment=ft.Alignment.CENTER,
        padding=ft.Padding(left=0, top=24, right=0, bottom=16),
    )

    return ft.Column(
        [
            search_area,
            ft.Container(
                content=ft.Column(
                    [result_col, divider],
                    spacing=16,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=ft.Padding(left=_PAD_X, top=32, right=_PAD_X, bottom=40),
                bgcolor=BG_CREAM,
            ),
        ],
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
