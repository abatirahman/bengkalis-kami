"""ui/pages/admin.py – Panel Admin Flet 1.1.3 lengkap (CRUD Konten, Galeri, Akun, Media).

Menggantikan seluruh fitur pengelolaan dari main.py ke dalam arsitektur modular
Flet 1.1.3 tanpa akses database langsung dari UI (semua melalui services/).
Menggunakan palet tunggal (Teal, Gold, Maroon, Cream) dan bebas emoji.
"""
from __future__ import annotations
import logging
import os
from typing import Any

import flet as ft

from app.config import KATEGORI_LABEL, KATEGORI_LIST, get_logo_path
from services.content_service import (
    change_admin_password,
    create_konten,
    delete_konten,
    delete_media_file,
    extract_youtube_id,
    get_hitung,
    get_kategori_meta,
    list_admins,
    list_all_konten,
    list_media_files,
    normalize_youtube_url,
    open_external_media,
    save_admin_account,
    update_admin_profile,
    update_konten,
    upload_media_files,
)
from services.image_service import (
    build_tumpal_fallback,
    get_image_src,
    resolve_path,
)
from ui.components.tumpal import TumpalBadge, tumpal_divider, tumpal_hero_border
from ui.theme.colors import (
    ACCENT_GOLD,
    ACCENT_MAROON,
    BG_CREAM,
    BORDER_SUBTLE,
    PRIMARY_TEAL,
    PRIMARY_TEAL_DK,
    PRIMARY_TEAL_LT,
    SURFACE_HOVER,
    SURFACE_IVORY,
    TEXT_ON_DARK,
    TEXT_ON_GOLD,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    WHITE,
    with_alpha,
)
from ui.theme.effects import shadow_md, shadow_sm

log = logging.getLogger("bengkalis.admin")
_PAD_X = 48


def show_admin_snackbar(page: ft.Page, message: str, is_error: bool = False) -> None:
    """Tampilkan SnackBar status sukses (Teal) atau gagal (Maroon #8C2A2A)."""
    bg = ACCENT_MAROON if is_error else PRIMARY_TEAL
    snack = ft.SnackBar(
        content=ft.Row(
            [
                ft.Icon(
                    ft.Icons.ERROR_OUTLINE_ROUNDED if is_error else ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED,
                    color=ACCENT_GOLD,
                    size=22,
                ),
                ft.Text(
                    message,
                    font_family="PlusJakartaSans",
                    size=16,
                    weight=ft.FontWeight.W_600,
                    color=WHITE,
                    expand=True,
                ),
            ],
            spacing=12,
        ),
        bgcolor=bg,
        duration=3500,
    )
    try:
        page.show_dialog(snack)
    except Exception:
        log.exception("Gagal menampilkan SnackBar: %s", message)


class AdminPanelView(ft.Column):
    """Komponen halaman utama Panel Admin dengan header khusus & tab aktif."""

    def __init__(
        self,
        page: ft.Page,
        router,
        admin: dict[str, Any],
        file_picker: ft.FilePicker,
        initial_tab: str = "dashboard",
    ):
        self._page = page
        self._router = router
        self._admin = dict(admin)
        self._file_picker = file_picker
        self._active_tab = initial_tab

        # State filter daftar konten
        self._search_query = ""
        self._filter_kategori = ""

        # State form tambah/edit konten
        self._editing_item: Any | None = None
        self._form_kategori: str = KATEGORI_LIST[0]
        self._main_image_path: str = ""
        self._extra_image_paths: list[str] = []
        self._hero_image_path: str = ""

        self._header_container = ft.Container()
        self._body_container = ft.Container(
            expand=True,
            bgcolor=BG_CREAM,
            padding=ft.Padding(left=_PAD_X, top=32, right=_PAD_X, bottom=48),
        )

        win_w = int(self._page.window.width or self._page.width or 1280)
        super().__init__(
            controls=[
                self._header_container,
                tumpal_hero_border(width=win_w, height=24),
                self._body_container,
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self._rebuild_header()
        self._rebuild_body()

    # ── Header Khusus Admin (menggantikan TopBar publik)
    def _rebuild_header(self) -> None:
        nav_tabs = [
            ("dashboard", "Dashboard & Konten", ft.Icons.DASHBOARD_ROUNDED),
            (
                "form",
                "Ubah Konten" if self._editing_item else "Tambah Konten",
                ft.Icons.ADD_BOX_ROUNDED,
            ),
            ("account", "Pengaturan Akun", ft.Icons.MANAGE_ACCOUNTS_ROUNDED),
            ("media", "Kelola Media", ft.Icons.PERM_MEDIA_ROUNDED),
        ]

        tab_buttons: list[ft.Control] = []
        for key, label, icon in nav_tabs:
            is_active = self._active_tab == key
            tab_buttons.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(
                                icon,
                                size=18,
                                color=TEXT_ON_GOLD if is_active else ACCENT_GOLD,
                            ),
                            ft.Text(
                                label,
                                font_family="PlusJakartaSans",
                                size=15,
                                weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.W_600,
                                color=TEXT_ON_GOLD if is_active else WHITE,
                            ),
                        ],
                        spacing=8,
                        tight=True,
                    ),
                    bgcolor=ACCENT_GOLD if is_active else with_alpha(WHITE, "14"),
                    border=ft.Border.all(
                        1.5,
                        ACCENT_GOLD if is_active else with_alpha(ACCENT_GOLD, "40"),
                    ),
                    border_radius=10,
                    padding=ft.Padding(left=16, top=10, right=16, bottom=10),
                    ink=True,
                    on_click=lambda _, k=key: self.switch_tab(k),
                )
            )

        admin_logo_path = get_logo_path()
        brand_controls: list[ft.Control] = []
        if admin_logo_path:
            brand_controls.append(
                ft.Container(
                    content=ft.Image(
                        src=admin_logo_path,
                        width=44,
                        height=44,
                        fit=ft.BoxFit.COVER,
                    ),
                    width=44,
                    height=44,
                    bgcolor=with_alpha(WHITE, "18"),
                    border=ft.Border.all(1.5, ACCENT_GOLD),
                    border_radius=22,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                )
            )
        brand_controls.append(
            ft.Column(
                [
                    ft.Text(
                        "Panel Admin — Bengkalis Kami",
                        font_family="PlayfairDisplay",
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=WHITE,
                    ),
                    ft.Text(
                        f"Pengurus Aktif: {self._admin.get('nama_lengkap', 'Administrator')} (@{self._admin.get('username', 'admin')})",
                        font_family="PlusJakartaSans",
                        size=13,
                        color=ACCENT_GOLD,
                    ),
                ],
                spacing=2,
                tight=True,
            )
        )
        brand_left = ft.Row(
            brand_controls,
            spacing=12,
            tight=True,
        )

        back_to_site_btn = ft.OutlinedButton(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.PUBLIC_ROUNDED, color=ACCENT_GOLD, size=18),
                    ft.Text(
                        "Kembali ke Situs",
                        font_family="PlusJakartaSans",
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color=WHITE,
                    ),
                ],
                spacing=8,
                tight=True,
            ),
            height=46,
            on_click=lambda _: self._router.go_home(),
            style=ft.ButtonStyle(
                side=ft.BorderSide(1.5, ACCENT_GOLD),
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=ft.Padding(left=16, top=0, right=16, bottom=0),
            ),
        )

        logout_btn = ft.FilledButton(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.LOGOUT_ROUNDED, color=WHITE, size=18),
                    ft.Text(
                        "Keluar",
                        font_family="PlusJakartaSans",
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color=WHITE,
                    ),
                ],
                spacing=8,
                tight=True,
            ),
            bgcolor="#8C2A2A",
            color=WHITE,
            height=46,
            on_click=self._handle_logout,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=ft.Padding(left=18, top=0, right=18, bottom=0),
            ),
        )

        self._header_container.bgcolor = PRIMARY_TEAL
        self._header_container.padding = ft.Padding(left=_PAD_X, top=18, right=_PAD_X, bottom=18)
        self._header_container.content = ft.Column(
            [
                ft.Row(
                    [
                        brand_left,
                        ft.Container(expand=True),
                        ft.Row([back_to_site_btn, logout_btn], spacing=12, tight=True),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(height=14),
                ft.Row(tab_buttons, spacing=10, wrap=True),
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _handle_logout(self, _=None) -> None:
        self._router.logout_admin()
        show_admin_snackbar(self._page, "Anda telah keluar dari panel admin.")

    def switch_tab(self, tab_key: str, edit_item: Any | None = None, reset_form: bool = False) -> None:
        if tab_key == "form":
            if edit_item is not None:
                self._load_item_into_form(edit_item)
            elif reset_form or self._editing_item is not None:
                self._reset_form_state()
        self._active_tab = tab_key
        self._rebuild_header()
        self._rebuild_body()
        self._safe_update()

    def _safe_update(self) -> None:
        try:
            self._page.update()
        except Exception:
            log.debug("page.update dilewati", exc_info=True)

    def _rebuild_body(self) -> None:
        try:
            if self._active_tab == "form":
                self._body_container.content = self._build_form_view()
            elif self._active_tab == "account":
                self._body_container.content = self._build_account_view()
            elif self._active_tab == "media":
                self._body_container.content = self._build_media_view()
            else:
                self._body_container.content = self._build_dashboard_view()
        except Exception as exc:
            log.exception("Gagal memuat tampilan admin '%s'", self._active_tab)
            self._body_container.content = self._build_error_card(str(exc))

    def _build_error_card(self, message: str) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ACCENT_MAROON, size=48),
                    ft.Text(
                        "Terjadi Kesalahan Saat Memuat Data",
                        font_family="PlayfairDisplay",
                        size=24,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.Text(
                        message,
                        font_family="PlusJakartaSans",
                        size=16,
                        color=TEXT_SECONDARY,
                    ),
                    ft.FilledButton(
                        "Muat Ulang",
                        bgcolor=ACCENT_GOLD,
                        color=TEXT_ON_GOLD,
                        on_click=lambda _: (self._rebuild_body(), self._safe_update()),
                    ),
                ],
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=32,
            bgcolor=SURFACE_IVORY,
            border_radius=14,
            border=ft.Border.all(1, ACCENT_MAROON),
        )

    # =========================================================================
    # 1 & 2. DASHBOARD STATISTIK + TABEL/DAFTAR KONTEN (SEARCH & FILTER)
    # =========================================================================
    def _build_dashboard_view(self) -> ft.Control:
        try:
            hitung = get_hitung()
        except Exception as exc:
            log.exception("Gagal mengambil statistik")
            hitung = {k: 0 for k in KATEGORI_LIST}
            show_admin_snackbar(self._page, f"Gagal memuat statistik: {exc}", is_error=True)

        total_konten = sum(hitung.values())

        # Kartu statistik per kategori + total
        stat_cards: list[ft.Control] = [
            self._make_stat_card("Total Konten", total_konten, "Semua kategori", is_total=True)
        ]
        for kat, label in KATEGORI_LABEL.items():
            stat_cards.append(
                self._make_stat_card(
                    label,
                    hitung.get(kat, 0),
                    "Klik untuk filter",
                    on_click=lambda _, k=kat: self._apply_category_filter(k),
                )
            )

        # Baris judul & tombol "+ Tambah Konten" (Add Content)
        top_action_row = ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(
                            "Statistik & Daftar Konten Budaya",
                            font_family="PlayfairDisplay",
                            size=30,
                            weight=ft.FontWeight.BOLD,
                            color=TEXT_PRIMARY,
                        ),
                        ft.Text(
                            "Kelola seluruh konten sejarah, kuliner, pakaian adat, kesenian, dan tradisi Bengkalis",
                            font_family="PlusJakartaSans",
                            size=16,
                            color=TEXT_SECONDARY,
                        ),
                    ],
                    spacing=4,
                    expand=True,
                ),
                ft.FilledButton(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.ADD_ROUNDED, color=TEXT_ON_GOLD, size=22),
                            ft.Text(
                                "Tambah Konten",
                                font_family="PlusJakartaSans",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                color=TEXT_ON_GOLD,
                            ),
                        ],
                        spacing=8,
                        tight=True,
                    ),
                    bgcolor=ACCENT_GOLD,
                    height=52,
                    on_click=lambda _: self.switch_tab("form", reset_form=True),
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=12),
                        padding=ft.Padding(left=22, top=0, right=22, bottom=0),
                    ),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        # Filter & pencarian daftar konten
        search_tf = ft.TextField(
            value=self._search_query,
            hint_text="Cari judul, deskripsi, atau ringkasan konten...",
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            bgcolor=WHITE,
            border_color=BORDER_SUBTLE,
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
            text_style=ft.TextStyle(font_family="PlusJakartaSans", size=16, color=TEXT_PRIMARY),
            expand=True,
        )

        kat_options = [ft.DropdownOption(key="", text="Semua Kategori")] + [
            ft.DropdownOption(key=k, text=lbl) for k, lbl in KATEGORI_LABEL.items()
        ]
        kat_dropdown = ft.Dropdown(
            value=self._filter_kategori,
            options=kat_options,
            label="Filter Kategori",
            width=240,
            filled=True,
            fill_color=WHITE,
            bgcolor=WHITE,
            text_style=ft.TextStyle(font_family="PlusJakartaSans", size=15, color=TEXT_PRIMARY),
        )

        list_container = ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        count_label = ft.Text(
            "",
            font_family="PlusJakartaSans",
            size=15,
            weight=ft.FontWeight.W_600,
            color=TEXT_SECONDARY,
        )

        def refresh_table(_=None) -> None:
            self._search_query = (search_tf.value or "").strip()
            self._filter_kategori = kat_dropdown.value or ""
            self._populate_content_rows(list_container, count_label)
            self._safe_update()

        def reset_filter(_=None) -> None:
            search_tf.value = ""
            kat_dropdown.value = ""
            refresh_table()

        search_tf.on_submit = refresh_table
        search_tf.on_change = refresh_table
        kat_dropdown.on_select = refresh_table

        self._populate_content_rows(list_container, count_label)

        filter_bar = ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            search_tf,
                            kat_dropdown,
                            ft.FilledButton(
                                "Cari",
                                bgcolor=PRIMARY_TEAL,
                                color=WHITE,
                                height=48,
                                on_click=refresh_table,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                            ),
                            ft.OutlinedButton(
                                "Reset",
                                height=48,
                                on_click=reset_filter,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Row(
                        [
                            count_label,
                            ft.Container(expand=True),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                spacing=12,
            ),
            padding=20,
            bgcolor=SURFACE_IVORY,
            border_radius=14,
            border=ft.Border.all(1, BORDER_SUBTLE),
            shadow=shadow_sm(),
        )

        return ft.Column(
            [
                top_action_row,
                ft.Container(height=20),
                ft.Row(stat_cards, spacing=12),
                ft.Container(height=28),
                filter_bar,
                ft.Container(height=16),
                list_container,
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _make_stat_card(
        self,
        label: str,
        count: int,
        sub: str,
        is_total: bool = False,
        on_click=None,
    ) -> ft.Container:
        bg = PRIMARY_TEAL if is_total else SURFACE_IVORY
        num_color = ACCENT_GOLD
        lbl_color = WHITE if is_total else TEXT_PRIMARY
        sub_color = with_alpha(TEXT_ON_DARK, "CC") if is_total else TEXT_SECONDARY
        return ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        str(count),
                        font_family="PlayfairDisplay",
                        size=38,
                        weight=ft.FontWeight.BOLD,
                        color=num_color,
                    ),
                    ft.Text(
                        label,
                        font_family="PlusJakartaSans",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=lbl_color,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Text(
                        sub,
                        font_family="PlusJakartaSans",
                        size=13,
                        color=sub_color,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ],
                spacing=4,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=bg,
            border_radius=12,
            border=ft.Border.all(1.5, ACCENT_GOLD if is_total else with_alpha(ACCENT_GOLD, "50")),
            padding=ft.Padding(left=16, top=18, right=16, bottom=18),
            shadow=shadow_sm(),
            expand=1,
            ink=on_click is not None,
            on_click=on_click,
        )

    def _apply_category_filter(self, kat: str) -> None:
        self._filter_kategori = kat if self._filter_kategori != kat else ""
        self._rebuild_body()
        self._safe_update()

    def _populate_content_rows(self, container: ft.Column, count_label: ft.Text) -> None:
        container.controls.clear()
        try:
            items = list_all_konten(kata=self._search_query, kategori=self._filter_kategori)
        except Exception as exc:
            log.exception("Gagal memuat daftar konten admin")
            count_label.value = "Gagal memuat data konten"
            container.controls.append(self._build_error_card(str(exc)))
            return

        kat_info = (
            f" dalam kategori {KATEGORI_LABEL.get(self._filter_kategori, self._filter_kategori)}"
            if self._filter_kategori
            else ""
        )
        q_info = f" untuk kata kunci '{self._search_query}'" if self._search_query else ""
        count_label.value = f"Menampilkan {len(items)} konten{kat_info}{q_info}"

        if not items:
            container.controls.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Icon(
                                ft.Icons.INVENTORY_2_OUTLINED,
                                size=54,
                                color=with_alpha(ACCENT_GOLD, "99"),
                            ),
                            ft.Text(
                                "Belum ada konten yang cocok",
                                font_family="PlayfairDisplay",
                                size=22,
                                weight=ft.FontWeight.BOLD,
                                color=TEXT_PRIMARY,
                            ),
                            ft.Text(
                                "Ubah kata kunci pencarian, ganti filter kategori, atau tambahkan konten baru.",
                                font_family="PlusJakartaSans",
                                size=15,
                                color=TEXT_SECONDARY,
                            ),
                        ],
                        spacing=8,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=40,
                    bgcolor=SURFACE_IVORY,
                    border_radius=14,
                    border=ft.Border.all(1, BORDER_SUBTLE),
                    alignment=ft.Alignment.CENTER,
                )
            )
            return

        for item in items:
            thumb_src = get_image_src(item.gambar, item.kategori, max_side=240)
            galeri_cnt = len(getattr(item, "galeri", []) or [])
            ringkasan = item.ringkas()
            yt_note = ""
            if item.kategori == "kesenian":
                vid_url = (getattr(item, "extra", {}) or {}).get("path_video") or ""
                yt_id = extract_youtube_id(vid_url)
                yt_note = f"  |  Video YouTube: {'Terhubung (' + yt_id + ')' if yt_id else 'Belum diisi'}"
            meta_str = (
                f"Galeri: {galeri_cnt} foto"
                + (f"  |  Info: {ringkasan}" if ringkasan else "")
                + yt_note
            )

            row_card = ft.Container(
                bgcolor=SURFACE_IVORY,
                border=ft.Border.all(1, BORDER_SUBTLE),
                border_radius=12,
                padding=ft.Padding(left=16, top=14, right=16, bottom=14),
                shadow=shadow_sm(),
                content=ft.Row(
                    [
                        ft.Container(
                            width=96,
                            height=72,
                            border_radius=8,
                            bgcolor=PRIMARY_TEAL,
                            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                            content=ft.Image(
                                src=thumb_src,
                                fit=ft.BoxFit.COVER,
                                width=96,
                                height=72,
                                error_content=build_tumpal_fallback(item.kategori),
                            ),
                        ),
                        ft.Column(
                            [
                                ft.Row(
                                    [
                                        TumpalBadge(
                                            KATEGORI_LABEL.get(item.kategori, item.kategori),
                                            variant="gold",
                                            size=12,
                                        ),
                                        ft.Text(
                                            item.judul,
                                            font_family="PlayfairDisplay",
                                            size=20,
                                            weight=ft.FontWeight.BOLD,
                                            color=TEXT_PRIMARY,
                                            max_lines=1,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                            expand=True,
                                        ),
                                    ],
                                    spacing=10,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                ft.Text(
                                    (item.deskripsi or "").replace("\n", " "),
                                    font_family="PlusJakartaSans",
                                    size=14,
                                    color=TEXT_SECONDARY,
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Text(
                                    meta_str,
                                    font_family="PlusJakartaSans",
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                    color=PRIMARY_TEAL,
                                ),
                            ],
                            spacing=4,
                            expand=True,
                        ),
                        ft.Row(
                            [
                                ft.FilledButton(
                                    content=ft.Row(
                                        [
                                            ft.Icon(ft.Icons.EDIT_ROUNDED, color=WHITE, size=18),
                                            ft.Text(
                                                "Ubah",
                                                font_family="PlusJakartaSans",
                                                size=14,
                                                weight=ft.FontWeight.BOLD,
                                                color=WHITE,
                                            ),
                                        ],
                                        spacing=6,
                                        tight=True,
                                    ),
                                    bgcolor=PRIMARY_TEAL,
                                    height=42,
                                    on_click=lambda _, it=item: self.switch_tab("form", edit_item=it),
                                    style=ft.ButtonStyle(
                                        shape=ft.RoundedRectangleBorder(radius=8),
                                        padding=ft.Padding(left=14, top=0, right=14, bottom=0),
                                    ),
                                ),
                                ft.FilledButton(
                                    content=ft.Row(
                                        [
                                            ft.Icon(ft.Icons.DELETE_OUTLINE_ROUNDED, color=WHITE, size=18),
                                            ft.Text(
                                                "Hapus",
                                                font_family="PlusJakartaSans",
                                                size=14,
                                                weight=ft.FontWeight.BOLD,
                                                color=WHITE,
                                            ),
                                        ],
                                        spacing=6,
                                        tight=True,
                                    ),
                                    bgcolor="#8C2A2A",
                                    height=42,
                                    on_click=lambda _, it=item: self._confirm_delete_konten(it),
                                    style=ft.ButtonStyle(
                                        shape=ft.RoundedRectangleBorder(radius=8),
                                        padding=ft.Padding(left=14, top=0, right=14, bottom=0),
                                    ),
                                ),
                            ],
                            spacing=8,
                            tight=True,
                        ),
                    ],
                    spacing=16,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            )
            container.controls.append(row_card)

    def _confirm_delete_konten(self, item: Any) -> None:
        """Tampilkan dialog konfirmasi hapus konten, lalu segarkan daftar."""

        def close_dlg(_=None) -> None:
            try:
                self._page.pop_dialog()
            except Exception:
                pass

        def do_delete(_=None) -> None:
            close_dlg()
            try:
                delete_konten(item.id)
                if self._editing_item and self._editing_item.id == item.id:
                    self._reset_form_state()
                self._rebuild_body()
                self._safe_update()
                show_admin_snackbar(self._page, f"Konten '{item.judul}' berhasil dihapus.")
            except Exception as exc:
                log.exception("Gagal menghapus konten id=%s", item.id)
                show_admin_snackbar(self._page, f"Gagal menghapus konten: {exc}", is_error=True)

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor=SURFACE_IVORY,
            title=ft.Text(
                "Konfirmasi Hapus Konten",
                font_family="PlayfairDisplay",
                size=24,
                weight=ft.FontWeight.BOLD,
                color=TEXT_PRIMARY,
            ),
            content=ft.Text(
                f"Apakah Anda yakin ingin menghapus konten '{item.judul}' ({KATEGORI_LABEL.get(item.kategori, item.kategori)})?\n"
                "Tindakan ini tidak dapat dibatalkan.",
                font_family="PlusJakartaSans",
                size=16,
                color=TEXT_SECONDARY,
            ),
            actions=[
                ft.OutlinedButton(
                    "Batal",
                    height=44,
                    on_click=close_dlg,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                ),
                ft.FilledButton(
                    "Ya, Hapus",
                    bgcolor="#8C2A2A",
                    color=WHITE,
                    height=44,
                    on_click=do_delete,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self._page.show_dialog(dlg)

    # =========================================================================
    # 3. FORM TAMBAH / EDIT KONTEN + FILEPICKER GAMBAR UTAMA & GALERI
    # =========================================================================
    def _reset_form_state(self) -> None:
        self._editing_item = None
        self._form_kategori = KATEGORI_LIST[0]
        self._main_image_path = ""
        self._extra_image_paths = []
        self._hero_image_path = ""

    def _load_item_into_form(self, item: Any) -> None:
        self._editing_item = item
        self._form_kategori = item.kategori
        raw_galeri = list(getattr(item, "galeri", []) or [])
        if not raw_galeri and getattr(item, "gambar", ""):
            raw_galeri = [item.gambar]
        # Hanya muat path gambar yang benar-benar ada di disk agar simpan perubahan tanpa foto
        # tidak gagal akibat path placeholder lama di database
        galeri = [p for p in raw_galeri if resolve_path(p) is not None]
        self._main_image_path = galeri[0] if galeri else ""
        self._extra_image_paths = galeri[1:] if len(galeri) > 1 else []
        raw_hero = (getattr(item, "hero_image", "") or "").strip()
        self._hero_image_path = raw_hero if (raw_hero and resolve_path(raw_hero)) else ""

    def _build_form_view(self) -> ft.Control:
        is_edit = self._editing_item is not None
        kat_meta = get_kategori_meta()

        title_tf = ft.TextField(
            label="Judul Konten *",
            value=self._editing_item.judul if is_edit else "",
            hint_text="Contoh: Penjara Peninggalan Belanda / Lempuk Durian",
            bgcolor=WHITE,
            border_color=BORDER_SUBTLE,
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
            text_style=ft.TextStyle(font_family="PlusJakartaSans", size=16, color=TEXT_PRIMARY),
            expand=True,
        )

        kat_dd = ft.Dropdown(
            label="Kategori Budaya *",
            value=self._form_kategori,
            options=[ft.DropdownOption(key=k, text=lbl) for k, lbl in KATEGORI_LABEL.items()],
            filled=True,
            fill_color=WHITE,
            bgcolor=WHITE,
            text_style=ft.TextStyle(font_family="PlusJakartaSans", size=16, color=TEXT_PRIMARY),
            expand=True,
        )

        desc_tf = ft.TextField(
            label="Deskripsi / Cerita Lengkap *",
            value=self._editing_item.deskripsi if is_edit else "",
            hint_text="Tuliskan sejarah, deskripsi lengkap, nilai budaya, dan cerita konten (pisahkan paragraf dengan baris kosong)...",
            multiline=True,
            min_lines=6,
            max_lines=12,
            bgcolor=WHITE,
            border_color=BORDER_SUBTLE,
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
            text_style=ft.TextStyle(font_family="PlusJakartaSans", size=16, color=TEXT_PRIMARY),
        )

        # Kontainer dinamis untuk atribut khusus kategori (tahun_peristiwa, bahan_utama, dll.)
        extra_fields_map: dict[str, tuple[ft.TextField, str, str]] = {}
        extra_fields_box = ft.Column(spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

        def rebuild_extra_fields(selected_kat: str) -> None:
            extra_fields_map.clear()
            extra_fields_box.controls.clear()
            cfg = kat_meta.get(selected_kat, {})
            existing_extra = getattr(self._editing_item, "extra", {}) if is_edit else {}

            for col_name, col_label, col_type in cfg.get("kolom", []):
                init_val = existing_extra.get(col_name)
                val_str = "" if init_val is None else str(init_val)
                if col_type == "video" and val_str and not extract_youtube_id(val_str):
                    # Jangan tampilkan path .mp4 lokal warisan lama sebagai nilai valid
                    val_str = ""
                hint = (
                    "Contoh: 1883 (angka tahun)"
                    if col_type == "int"
                    else (
                        "Contoh: https://www.youtube.com/watch?v=JwPKaNTSBDw atau https://youtu.be/JwPKaNTSBDw"
                        if col_type == "video"
                        else f"Masukkan {col_label.lower()}..."
                    )
                )
                helper = (
                    "Masukkan link YouTube (video diputar daring agar tidak memakan ruang penyimpanan lokal)."
                    if col_type == "video"
                    else None
                )
                tf = ft.TextField(
                    label=f"{col_label} ({KATEGORI_LABEL.get(selected_kat, selected_kat)})",
                    value=val_str,
                    hint_text=hint,
                    helper=helper,
                    prefix_icon=ft.Icons.ONDEMAND_VIDEO_ROUNDED if col_type == "video" else None,
                    multiline=(col_type == "text"),
                    min_lines=3 if col_type == "text" else 1,
                    max_lines=6 if col_type == "text" else 1,
                    bgcolor=WHITE,
                    border_color=BORDER_SUBTLE,
                    focused_border_color=ACCENT_GOLD,
                    border_radius=10,
                    text_style=ft.TextStyle(font_family="PlusJakartaSans", size=16, color=TEXT_PRIMARY),
                    expand=True,
                )
                extra_fields_map[col_name] = (tf, col_type, col_label)

                if col_type == "video":
                    def test_youtube_link(_, target_tf=tf):
                        raw_url = (target_tf.value or "").strip()
                        if not raw_url:
                            target_tf.error = "Tempelkan link YouTube terlebih dahulu untuk diuji."
                            self._safe_update()
                            return
                        try:
                            clean_url = normalize_youtube_url(raw_url)
                            target_tf.value = clean_url
                            target_tf.error = None
                            self._safe_update()
                            open_external_media(clean_url)
                        except ValueError as exc:
                            target_tf.error = str(exc)
                            self._safe_update()
                            show_admin_snackbar(self._page, str(exc), is_error=True)

                    extra_fields_box.controls.append(
                        ft.Row(
                            [
                                tf,
                                ft.OutlinedButton(
                                    content=ft.Row(
                                        [
                                            ft.Icon(ft.Icons.OPEN_IN_NEW_ROUNDED, size=18, color=PRIMARY_TEAL),
                                            ft.Text("Uji Link YouTube", font_family="PlusJakartaSans", size=14),
                                        ],
                                        spacing=6,
                                        tight=True,
                                    ),
                                    height=48,
                                    on_click=test_youtube_link,
                                ),
                            ],
                            spacing=10,
                            vertical_alignment=ft.CrossAxisAlignment.START,
                        )
                    )
                else:
                    extra_fields_box.controls.append(tf)

        def on_kat_select(_=None) -> None:
            self._form_kategori = kat_dd.value or KATEGORI_LIST[0]
            rebuild_extra_fields(self._form_kategori)
            render_image_previews()
            self._safe_update()

        kat_dd.on_select = on_kat_select
        rebuild_extra_fields(self._form_kategori)

        # ── Area Gambar Utama, Hero Opsional, & Galeri Foto Tambahan via ft.FilePicker
        main_img_box = ft.Container()
        hero_img_box = ft.Container()
        extra_imgs_col = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        inline_error_banner = ft.Container(visible=False)

        def set_inline_error(msg: str) -> None:
            if not msg:
                inline_error_banner.visible = False
                inline_error_banner.content = None
            else:
                inline_error_banner.visible = True
                inline_error_banner.content = ft.Container(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.ERROR_OUTLINE_ROUNDED, color=WHITE, size=22),
                            ft.Text(
                                msg,
                                font_family="PlusJakartaSans",
                                size=15,
                                weight=ft.FontWeight.W_600,
                                color=WHITE,
                                expand=True,
                            ),
                        ],
                        spacing=10,
                    ),
                    bgcolor="#8C2A2A",
                    border_radius=10,
                    padding=ft.Padding(left=16, top=12, right=16, bottom=12),
                )

        def render_image_previews() -> None:
            # 1. Preview Gambar Utama
            if self._main_image_path:
                src = get_image_src(self._main_image_path, self._form_kategori, max_side=360)
                main_img_box.content = ft.Container(
                    bgcolor=WHITE,
                    border=ft.Border.all(1.5, ACCENT_GOLD),
                    border_radius=10,
                    padding=12,
                    content=ft.Row(
                        [
                            ft.Container(
                                width=88,
                                height=66,
                                border_radius=8,
                                bgcolor=PRIMARY_TEAL,
                                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                                content=ft.Image(
                                    src=src,
                                    fit=ft.BoxFit.COVER,
                                    width=88,
                                    height=66,
                                    error_content=build_tumpal_fallback(self._form_kategori),
                                ),
                            ),
                            ft.Column(
                                [
                                    TumpalBadge("GAMBAR UTAMA (SAMPUL)", variant="gold", size=12),
                                    ft.Text(
                                        os.path.basename(self._main_image_path),
                                        font_family="PlusJakartaSans",
                                        size=15,
                                        weight=ft.FontWeight.BOLD,
                                        color=TEXT_PRIMARY,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                    ft.Text(
                                        f"Target simpan: assets/images/{self._form_kategori}/",
                                        font_family="PlusJakartaSans",
                                        size=13,
                                        color=TEXT_SECONDARY,
                                    ),
                                ],
                                spacing=4,
                                expand=True,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                                icon_color="#8C2A2A",
                                tooltip="Hapus Gambar Utama",
                                on_click=lambda _: remove_main_image(),
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )
            else:
                main_img_box.content = ft.Container(
                    bgcolor=WHITE,
                    border=ft.Border.all(1, BORDER_SUBTLE),
                    border_radius=10,
                    padding=16,
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.IMAGE_OUTLINED, color=TEXT_SECONDARY, size=28),
                            ft.Text(
                                "Belum ada gambar utama dipilih (akan menggunakan fallback motif Tumpal bila dikosongkan).",
                                font_family="PlusJakartaSans",
                                size=14,
                                color=TEXT_SECONDARY,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                    ),
                )

            # 2. Preview Galeri Tambahan
            extra_imgs_col.controls.clear()
            if not self._extra_image_paths:
                extra_imgs_col.controls.append(
                    ft.Text(
                        "Belum ada foto galeri tambahan.",
                        font_family="PlusJakartaSans",
                        size=14,
                        color=TEXT_SECONDARY,
                    )
                )
            else:
                for idx, p in enumerate(self._extra_image_paths):
                    src = get_image_src(p, self._form_kategori, max_side=240)
                    extra_imgs_col.controls.append(
                        ft.Container(
                            bgcolor=WHITE,
                            border=ft.Border.all(1, BORDER_SUBTLE),
                            border_radius=10,
                            padding=10,
                            content=ft.Row(
                                [
                                    ft.Container(
                                        width=64,
                                        height=48,
                                        border_radius=6,
                                        bgcolor=PRIMARY_TEAL,
                                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                                        content=ft.Image(
                                            src=src,
                                            fit=ft.BoxFit.COVER,
                                            width=64,
                                            height=48,
                                            error_content=build_tumpal_fallback(self._form_kategori),
                                        ),
                                    ),
                                    ft.Text(
                                        os.path.basename(p),
                                        font_family="PlusJakartaSans",
                                        size=14,
                                        weight=ft.FontWeight.W_600,
                                        color=TEXT_PRIMARY,
                                        expand=True,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                    ft.TextButton(
                                        "Jadikan Utama",
                                        on_click=lambda _, i=idx: promote_to_main(i),
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                                        icon_color="#8C2A2A",
                                        tooltip="Hapus foto galeri",
                                        on_click=lambda _, i=idx: remove_extra_image(i),
                                    ),
                                ],
                                spacing=10,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        )
                    )

        def _render_hero_preview() -> None:
            if self._hero_image_path:
                src = get_image_src(self._hero_image_path, self._form_kategori, max_side=360)
                hero_img_box.content = ft.Container(
                    bgcolor=WHITE,
                    border=ft.Border.all(1.5, PRIMARY_TEAL),
                    border_radius=10,
                    padding=12,
                    content=ft.Row(
                        [
                            ft.Container(
                                width=112,
                                height=63,
                                border_radius=8,
                                bgcolor=PRIMARY_TEAL,
                                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                                content=ft.Image(
                                    src=src,
                                    fit=ft.BoxFit.COVER,
                                    width=112,
                                    height=63,
                                    error_content=build_tumpal_fallback(self._form_kategori),
                                ),
                            ),
                            ft.Column(
                                [
                                    TumpalBadge("GAMBAR HERO KHUSUS (16:9)", variant="maroon", size=12),
                                    ft.Text(
                                        os.path.basename(self._hero_image_path),
                                        font_family="PlusJakartaSans",
                                        size=15,
                                        weight=ft.FontWeight.BOLD,
                                        color=TEXT_PRIMARY,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                    ft.Text(
                                        "Target simpan: assets/images/hero/",
                                        font_family="PlusJakartaSans",
                                        size=13,
                                        color=TEXT_SECONDARY,
                                    ),
                                ],
                                spacing=4,
                                expand=True,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                                icon_color="#8C2A2A",
                                tooltip="Hapus Gambar Hero Khusus",
                                on_click=lambda _: remove_hero_image(),
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )
            else:
                hero_img_box.content = ft.Container(
                    bgcolor=WHITE,
                    border=ft.Border.all(1, BORDER_SUBTLE),
                    border_radius=10,
                    padding=14,
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.PANORAMA_WIDE_ANGLE_ROUNDED, color=TEXT_SECONDARY, size=26),
                            ft.Text(
                                "Opsional: jika kosong, sistem otomatis membuat hero 1920x1080 dari Gambar Utama (atau blur backdrop bila portrait/persegi).",
                                font_family="PlusJakartaSans",
                                size=14,
                                color=TEXT_SECONDARY,
                                expand=True,
                            ),
                        ],
                        spacing=12,
                    ),
                )

        def remove_hero_image() -> None:
            self._hero_image_path = ""
            _render_hero_preview()
            self._safe_update()

        async def pick_hero_image(_=None) -> None:
            files = await self._file_picker.pick_files(
                dialog_title="Pilih Gambar Hero (Opsional, 16:9 >= 1600px)",
                allow_multiple=False,
                file_type=ft.FilePickerFileType.IMAGE,
            )
            if files and files[0].path:
                self._hero_image_path = files[0].path
                _render_hero_preview()
                self._safe_update()

        def remove_main_image() -> None:
            if self._extra_image_paths:
                self._main_image_path = self._extra_image_paths.pop(0)
            else:
                self._main_image_path = ""
            render_image_previews()
            self._safe_update()

        def promote_to_main(idx: int) -> None:
            if 0 <= idx < len(self._extra_image_paths):
                chosen = self._extra_image_paths.pop(idx)
                if self._main_image_path:
                    self._extra_image_paths.insert(0, self._main_image_path)
                self._main_image_path = chosen
                render_image_previews()
                self._safe_update()

        def remove_extra_image(idx: int) -> None:
            if 0 <= idx < len(self._extra_image_paths):
                del self._extra_image_paths[idx]
                render_image_previews()
                self._safe_update()

        async def pick_main_image(_=None) -> None:
            files = await self._file_picker.pick_files(
                dialog_title="Pilih Gambar Utama (Sampul)",
                allow_multiple=False,
                file_type=ft.FilePickerFileType.IMAGE,
            )
            if files and files[0].path:
                chosen = files[0].path
                if chosen in self._extra_image_paths:
                    self._extra_image_paths.remove(chosen)
                self._main_image_path = chosen
                render_image_previews()
                self._safe_update()

        async def pick_extra_images(_=None) -> None:
            files = await self._file_picker.pick_files(
                dialog_title="Pilih Foto Galeri Tambahan",
                allow_multiple=True,
                file_type=ft.FilePickerFileType.IMAGE,
            )
            if files:
                for f in files:
                    if not f.path:
                        continue
                    if not self._main_image_path:
                        self._main_image_path = f.path
                    elif f.path != self._main_image_path and f.path not in self._extra_image_paths:
                        self._extra_image_paths.append(f.path)
                render_image_previews()
                self._safe_update()

        def open_library_picker(is_main: bool = True) -> None:
            """Dialog pemilih gambar dari koleksi media/assets lokal (berguna di layar sentuh kiosk)."""
            media_items = list_media_files()
            rows: list[ft.Control] = []
            for m in media_items:
                if m["is_video"]:
                    continue
                p = m.get("rel_path") or f"assets/images/uploads/{m['name']}"
                rows.append(
                    ft.Container(
                        bgcolor=WHITE,
                        border=ft.Border.all(1, BORDER_SUBTLE),
                        border_radius=8,
                        padding=8,
                        ink=True,
                        on_click=lambda _, path=p: select_from_lib(path),
                        content=ft.Row(
                            [
                                ft.Image(
                                    src=get_image_src(p, self._form_kategori, max_side=120),
                                    width=56,
                                    height=42,
                                    fit=ft.BoxFit.COVER,
                                    border_radius=6,
                                ),
                                ft.Text(
                                    m["name"],
                                    font_family="PlusJakartaSans",
                                    size=14,
                                    color=TEXT_PRIMARY,
                                    expand=True,
                                ),
                            ],
                            spacing=10,
                        ),
                    )
                )

            def select_from_lib(chosen_path: str) -> None:
                try:
                    self._page.pop_dialog()
                except Exception:
                    pass
                if is_main:
                    if chosen_path in self._extra_image_paths:
                        self._extra_image_paths.remove(chosen_path)
                    self._main_image_path = chosen_path
                else:
                    if not self._main_image_path:
                        self._main_image_path = chosen_path
                    elif chosen_path != self._main_image_path and chosen_path not in self._extra_image_paths:
                        self._extra_image_paths.append(chosen_path)
                render_image_previews()
                self._safe_update()

            dlg = ft.AlertDialog(
                bgcolor=SURFACE_IVORY,
                title=ft.Text(
                    "Pilih Foto dari Pustaka Lokal",
                    font_family="PlayfairDisplay",
                    size=22,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT_PRIMARY,
                ),
                content=ft.Container(
                    width=520,
                    height=360,
                    content=ft.ListView(controls=rows, spacing=8, expand=True),
                ),
                actions=[
                    ft.TextButton(
                        "Tutup",
                        on_click=lambda _: self._page.pop_dialog(),
                    )
                ],
            )
            self._page.show_dialog(dlg)

        render_image_previews()
        _render_hero_preview()

        def save_form(_=None) -> None:
            # Reset inline errors (Flet 1.1.3 TextField menggunakan properti .error)
            title_tf.error = None
            desc_tf.error = None
            for tf, _, _ in extra_fields_map.values():
                tf.error = None
            set_inline_error("")

            judul_val = (title_tf.value or "").strip()
            kat_val = (kat_dd.value or "").strip()
            desk_val = (desc_tf.value or "").strip()

            errors: list[str] = []
            if not judul_val:
                title_tf.error = "Judul konten wajib diisi."
                errors.append("Judul konten wajib diisi.")
            elif len(judul_val) < 3:
                title_tf.error = "Judul konten minimal 3 karakter."
                errors.append("Judul konten minimal 3 karakter.")

            if not kat_val or kat_val not in KATEGORI_LABEL:
                errors.append("Kategori wajib dipilih.")

            if not desk_val:
                desc_tf.error = "Deskripsi atau cerita konten wajib diisi."
                errors.append("Deskripsi atau cerita konten wajib diisi.")
            elif len(desk_val) < 10:
                desc_tf.error = "Deskripsi terlalu pendek (minimal 10 karakter)."
                errors.append("Deskripsi terlalu pendek (minimal 10 karakter).")

            extra_dict: dict[str, Any] = {}
            for col_name, (tf, col_type, col_label) in extra_fields_map.items():
                raw_v = (tf.value or "").strip()
                if col_type == "int" and raw_v:
                    try:
                        int(raw_v)
                    except ValueError:
                        tf.error = f"{col_label} harus berupa angka bulat (contoh: 1883)."
                        errors.append(f"{col_label} harus berupa angka bulat.")
                elif col_type == "video" and raw_v:
                    try:
                        raw_v = normalize_youtube_url(raw_v)
                        tf.value = raw_v
                    except ValueError as exc:
                        tf.error = str(exc)
                        errors.append(str(exc))
                extra_dict[col_name] = raw_v

            if errors:
                set_inline_error("Mohon perbaiki isian form: " + " ".join(errors))
                self._safe_update()
                show_admin_snackbar(self._page, errors[0], is_error=True)
                return

            try:
                if is_edit and self._editing_item is not None:
                    old_kat = getattr(self._editing_item, "kategori", kat_val)
                    update_konten(
                        konten_id=self._editing_item.id,
                        kategori=kat_val,
                        judul=judul_val,
                        deskripsi=desk_val,
                        main_image=self._main_image_path,
                        extra_images=self._extra_image_paths,
                        extra_fields=extra_dict,
                        old_kategori=old_kat,
                        hero_image=self._hero_image_path,
                    )
                    msg = f"Konten '{judul_val}' berhasil diperbarui."
                else:
                    create_konten(
                        kategori=kat_val,
                        judul=judul_val,
                        deskripsi=desk_val,
                        main_image=self._main_image_path,
                        extra_images=self._extra_image_paths,
                        extra_fields=extra_dict,
                        hero_image=self._hero_image_path,
                    )
                    msg = f"Konten '{judul_val}' berhasil ditambahkan."

                self._reset_form_state()
                self.switch_tab("dashboard")
                show_admin_snackbar(self._page, msg, is_error=False)
            except Exception as exc:
                log.exception("Gagal menyimpan konten")
                set_inline_error(f"Gagal menyimpan ke database: {exc}")
                self._safe_update()
                show_admin_snackbar(self._page, f"Gagal menyimpan: {exc}", is_error=True)

        header_row = ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(
                            f"Ubah Konten: {self._editing_item.judul}" if is_edit else "Tambah Konten Budaya Baru",
                            font_family="PlayfairDisplay",
                            size=30,
                            weight=ft.FontWeight.BOLD,
                            color=TEXT_PRIMARY,
                        ),
                        ft.Text(
                            "File gambar yang dipilih akan disalin otomatis ke assets/images/{kategori}/ dengan nama file unik & aman.",
                            font_family="PlusJakartaSans",
                            size=15,
                            color=TEXT_SECONDARY,
                        ),
                    ],
                    spacing=4,
                    expand=True,
                ),
                ft.OutlinedButton(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.ARROW_BACK_ROUNDED, size=18, color=PRIMARY_TEAL),
                            ft.Text(
                                "Kembali ke Daftar",
                                font_family="PlusJakartaSans",
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=PRIMARY_TEAL,
                            ),
                        ],
                        spacing=8,
                        tight=True,
                    ),
                    height=48,
                    on_click=lambda _: self.switch_tab("dashboard"),
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        form_card = ft.Container(
            bgcolor=SURFACE_IVORY,
            border=ft.Border.all(1, BORDER_SUBTLE),
            border_radius=16,
            padding=28,
            shadow=shadow_md(),
            content=ft.Column(
                [
                    inline_error_banner,
                    ft.Row([title_tf], vertical_alignment=ft.CrossAxisAlignment.START),
                    ft.Row([kat_dd], vertical_alignment=ft.CrossAxisAlignment.START),
                    extra_fields_box,
                    desc_tf,
                    ft.Divider(color=BORDER_SUBTLE, thickness=1),
                    ft.Text(
                        "Gambar Utama (Sampul)",
                        font_family="PlayfairDisplay",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.Row(
                        [
                            ft.FilledButton(
                                content=ft.Row(
                                    [
                                        ft.Icon(ft.Icons.UPLOAD_FILE_ROUNDED, color=TEXT_ON_GOLD, size=18),
                                        ft.Text(
                                            "Pilih Gambar Utama (FilePicker)",
                                            font_family="PlusJakartaSans",
                                            size=14,
                                            weight=ft.FontWeight.BOLD,
                                            color=TEXT_ON_GOLD,
                                        ),
                                    ],
                                    spacing=8,
                                    tight=True,
                                ),
                                bgcolor=ACCENT_GOLD,
                                height=44,
                                on_click=pick_main_image,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                            ),
                            ft.OutlinedButton(
                                "Pilih dari Pustaka Lokal",
                                height=44,
                                on_click=lambda _: open_library_picker(is_main=True),
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                            ),
                        ],
                        spacing=10,
                        wrap=True,
                    ),
                    main_img_box,
                    ft.Container(height=8),
                    ft.Text(
                        "Gambar Hero Carousel (Opsional — 16:9 >= 1600px)",
                        font_family="PlayfairDisplay",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.Row(
                        [
                            ft.OutlinedButton(
                                content=ft.Row(
                                    [
                                        ft.Icon(ft.Icons.PANORAMA_ROUNDED, color=PRIMARY_TEAL, size=18),
                                        ft.Text(
                                            "Pilih Gambar Hero (FilePicker)",
                                            font_family="PlusJakartaSans",
                                            size=14,
                                            weight=ft.FontWeight.BOLD,
                                            color=PRIMARY_TEAL,
                                        ),
                                    ],
                                    spacing=8,
                                    tight=True,
                                ),
                                height=44,
                                on_click=pick_hero_image,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                            ),
                        ],
                        spacing=10,
                    ),
                    hero_img_box,
                    ft.Container(height=8),
                    ft.Text(
                        "Galeri Foto Tambahan",
                        font_family="PlayfairDisplay",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.Row(
                        [
                            ft.FilledButton(
                                content=ft.Row(
                                    [
                                        ft.Icon(ft.Icons.ADD_PHOTO_ALTERNATE_ROUNDED, color=WHITE, size=18),
                                        ft.Text(
                                            "Tambah Foto Galeri (FilePicker)",
                                            font_family="PlusJakartaSans",
                                            size=14,
                                            weight=ft.FontWeight.BOLD,
                                            color=WHITE,
                                        ),
                                    ],
                                    spacing=8,
                                    tight=True,
                                ),
                                bgcolor=PRIMARY_TEAL,
                                height=44,
                                on_click=pick_extra_images,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                            ),
                            ft.OutlinedButton(
                                "Tambah dari Pustaka Lokal",
                                height=44,
                                on_click=lambda _: open_library_picker(is_main=False),
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                            ),
                        ],
                        spacing=10,
                        wrap=True,
                    ),
                    extra_imgs_col,
                    ft.Divider(color=BORDER_SUBTLE, thickness=1),
                    ft.Row(
                        [
                            ft.FilledButton(
                                content=ft.Row(
                                    [
                                        ft.Icon(ft.Icons.SAVE_ROUNDED, color=TEXT_ON_GOLD, size=20),
                                        ft.Text(
                                            "Simpan Perubahan" if is_edit else "Simpan Konten Baru",
                                            font_family="PlusJakartaSans",
                                            size=16,
                                            weight=ft.FontWeight.BOLD,
                                            color=TEXT_ON_GOLD,
                                        ),
                                    ],
                                    spacing=8,
                                    tight=True,
                                ),
                                bgcolor=ACCENT_GOLD,
                                height=52,
                                on_click=save_form,
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=10),
                                    padding=ft.Padding(left=24, top=0, right=24, bottom=0),
                                ),
                            ),
                            ft.OutlinedButton(
                                "Batal",
                                height=52,
                                on_click=lambda _: self.switch_tab("dashboard"),
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=10),
                                    padding=ft.Padding(left=20, top=0, right=20, bottom=0),
                                ),
                            ),
                        ],
                        spacing=12,
                    ),
                ],
                spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        )

        return ft.Column(
            [header_row, ft.Container(height=20), form_card],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    # =========================================================================
    # 5. PENGATURAN AKUN (UBAH PASSWORD, PROFIL, & KELOLA ADMIN)
    # =========================================================================
    def _build_account_view(self) -> ft.Control:
        # ── Form 1: Ubah Password (old, new, confirm)
        old_pw_tf = ft.TextField(
            label="Password Lama *",
            password=True,
            can_reveal_password=True,
            bgcolor=WHITE,
            border_color=BORDER_SUBTLE,
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
        )
        new_pw_tf = ft.TextField(
            label="Password Baru (minimal 6 karakter) *",
            password=True,
            can_reveal_password=True,
            bgcolor=WHITE,
            border_color=BORDER_SUBTLE,
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
        )
        conf_pw_tf = ft.TextField(
            label="Konfirmasi Password Baru *",
            password=True,
            can_reveal_password=True,
            bgcolor=WHITE,
            border_color=BORDER_SUBTLE,
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
        )
        pw_status_txt = ft.Text("", font_family="PlusJakartaSans", size=14)

        def handle_change_pw(_=None) -> None:
            old_pw_tf.error = None
            new_pw_tf.error = None
            conf_pw_tf.error = None
            pw_status_txt.value = ""

            old_v = old_pw_tf.value or ""
            new_v = new_pw_tf.value or ""
            conf_v = conf_pw_tf.value or ""

            has_err = False
            if not old_v:
                old_pw_tf.error = "Password lama wajib diisi."
                has_err = True
            if not new_v:
                new_pw_tf.error = "Password baru wajib diisi."
                has_err = True
            elif len(new_v) < 6:
                new_pw_tf.error = "Password baru minimal 6 karakter."
                has_err = True
            if not conf_v:
                conf_pw_tf.error = "Konfirmasi password baru wajib diisi."
                has_err = True
            elif new_v != conf_v:
                conf_pw_tf.error = "Konfirmasi password baru tidak sama."
                has_err = True

            if has_err:
                self._safe_update()
                return

            try:
                change_admin_password(self._admin["id"], old_v, new_v, conf_v)
                old_pw_tf.value = ""
                new_pw_tf.value = ""
                conf_pw_tf.value = ""
                pw_status_txt.value = "Password berhasil diperbarui."
                pw_status_txt.color = PRIMARY_TEAL
                self._safe_update()
                show_admin_snackbar(self._page, "Password berhasil diubah.")
            except Exception as exc:
                msg = str(exc)
                if "lama" in msg.lower():
                    old_pw_tf.error = msg
                else:
                    new_pw_tf.error = msg
                pw_status_txt.value = msg
                pw_status_txt.color = ACCENT_MAROON
                self._safe_update()
                show_admin_snackbar(self._page, msg, is_error=True)

        pw_card = ft.Container(
            col={"xs": 12, "md": 6},
            bgcolor=SURFACE_IVORY,
            border=ft.Border.all(1, BORDER_SUBTLE),
            border_radius=14,
            padding=24,
            shadow=shadow_sm(),
            content=ft.Column(
                [
                    ft.Text(
                        "Ubah Password Akun",
                        font_family="PlayfairDisplay",
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.Text(
                        "Gunakan kombinasi password minimal 6 karakter.",
                        font_family="PlusJakartaSans",
                        size=14,
                        color=TEXT_SECONDARY,
                    ),
                    old_pw_tf,
                    new_pw_tf,
                    conf_pw_tf,
                    pw_status_txt,
                    ft.FilledButton(
                        "Simpan Password Baru",
                        bgcolor=ACCENT_GOLD,
                        color=TEXT_ON_GOLD,
                        height=48,
                        on_click=handle_change_pw,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                    ),
                ],
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        )

        # ── Form 2: Informasi Profil Admin Aktif
        user_tf = ft.TextField(
            label="Username *",
            value=self._admin.get("username", ""),
            bgcolor=WHITE,
            border_color=BORDER_SUBTLE,
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
        )
        name_tf = ft.TextField(
            label="Nama Lengkap *",
            value=self._admin.get("nama_lengkap", ""),
            bgcolor=WHITE,
            border_color=BORDER_SUBTLE,
            focused_border_color=ACCENT_GOLD,
            border_radius=10,
        )

        def handle_save_profile(_=None) -> None:
            user_tf.error = None
            name_tf.error = None
            u = (user_tf.value or "").strip()
            n = (name_tf.value or "").strip()
            if not u:
                user_tf.error = "Username wajib diisi."
            if not n:
                name_tf.error = "Nama lengkap wajib diisi."
            if not u or not n:
                self._safe_update()
                return
            try:
                updated = update_admin_profile(
                    self._admin["id"],
                    u,
                    n,
                    self._admin.get("status", "aktif"),
                )
                self._admin.update(updated)
                self._router._admin = self._admin
                self._rebuild_header()
                self._safe_update()
                show_admin_snackbar(self._page, "Profil akun berhasil diperbarui.")
            except Exception as exc:
                show_admin_snackbar(self._page, str(exc), is_error=True)

        profile_card = ft.Container(
            col={"xs": 12, "md": 6},
            bgcolor=SURFACE_IVORY,
            border=ft.Border.all(1, BORDER_SUBTLE),
            border_radius=14,
            padding=24,
            shadow=shadow_sm(),
            content=ft.Column(
                [
                    ft.Text(
                        "Informasi Profil Pengurus",
                        font_family="PlayfairDisplay",
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.Text(
                        "Perbarui identitas akun pengurus yang sedang aktif.",
                        font_family="PlusJakartaSans",
                        size=14,
                        color=TEXT_SECONDARY,
                    ),
                    user_tf,
                    name_tf,
                    ft.FilledButton(
                        "Simpan Profil",
                        bgcolor=PRIMARY_TEAL,
                        color=WHITE,
                        height=48,
                        on_click=handle_save_profile,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                    ),
                ],
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        )

        # ── Form 3: Kelola Daftar Pengurus / Admin (fitur dari main.py)
        admin_manage_section = self._build_admin_accounts_section()

        return ft.Column(
            [
                ft.Text(
                    "Pengaturan Akun & Keamanan",
                    font_family="PlayfairDisplay",
                    size=30,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT_PRIMARY,
                ),
                ft.Container(height=16),
                ft.ResponsiveRow([pw_card, profile_card], spacing=16, run_spacing=16),
                ft.Container(height=28),
                admin_manage_section,
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _build_admin_accounts_section(self) -> ft.Control:
        state: dict[str, Any] = {"edit_id": None}
        adm_user_tf = ft.TextField(label="Username Pengurus", bgcolor=WHITE, border_radius=10)
        adm_name_tf = ft.TextField(label="Nama Lengkap", bgcolor=WHITE, border_radius=10)
        adm_pw_tf = ft.TextField(
            label="Password (kosongkan bila tidak diubah saat edit)",
            password=True,
            can_reveal_password=True,
            bgcolor=WHITE,
            border_radius=10,
        )
        adm_status_dd = ft.Dropdown(
            label="Status Akun",
            value="aktif",
            options=[
                ft.DropdownOption(key="aktif", text="Aktif"),
                ft.DropdownOption(key="nonaktif", text="Nonaktif"),
            ],
            filled=True,
            fill_color=WHITE,
            bgcolor=WHITE,
        )
        save_adm_txt = ft.Text("Tambah Pengurus", font_family="PlusJakartaSans", size=15, weight=ft.FontWeight.BOLD, color=WHITE)
        admins_list_col = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

        def reset_adm_form(_=None) -> None:
            state["edit_id"] = None
            adm_user_tf.value = ""
            adm_name_tf.value = ""
            adm_pw_tf.value = ""
            adm_user_tf.error = None
            adm_name_tf.error = None
            adm_pw_tf.error = None
            adm_status_dd.value = "aktif"
            save_adm_txt.value = "Tambah Pengurus"
            self._safe_update()

        def load_admins() -> None:
            admins_list_col.controls.clear()
            try:
                rows = list_admins()
            except Exception as exc:
                admins_list_col.controls.append(ft.Text(f"Gagal memuat daftar admin: {exc}", color=ACCENT_MAROON))
                return
            for a in rows:
                is_active = a.get("status") == "aktif"
                admins_list_col.controls.append(
                    ft.Container(
                        bgcolor=WHITE,
                        border=ft.Border.all(1, BORDER_SUBTLE),
                        border_radius=10,
                        padding=12,
                        content=ft.Row(
                            [
                                ft.Container(
                                    width=38,
                                    height=38,
                                    border_radius=19,
                                    bgcolor=PRIMARY_TEAL,
                                    alignment=ft.Alignment.CENTER,
                                    content=ft.Text(
                                        (a.get("nama_lengkap") or "A")[:1].upper(),
                                        font_family="PlayfairDisplay",
                                        size=16,
                                        weight=ft.FontWeight.BOLD,
                                        color=ACCENT_GOLD,
                                    ),
                                ),
                                ft.Column(
                                    [
                                        ft.Text(
                                            a.get("nama_lengkap", ""),
                                            font_family="PlusJakartaSans",
                                            size=15,
                                            weight=ft.FontWeight.BOLD,
                                            color=TEXT_PRIMARY,
                                        ),
                                        ft.Text(
                                            f"@{a.get('username', '')}",
                                            font_family="PlusJakartaSans",
                                            size=13,
                                            color=TEXT_SECONDARY,
                                        ),
                                    ],
                                    spacing=2,
                                    expand=True,
                                ),
                                TumpalBadge(
                                    a.get("status", "aktif"),
                                    variant="gold" if is_active else "maroon",
                                    size=12,
                                ),
                                ft.OutlinedButton(
                                    "Ubah",
                                    height=36,
                                    on_click=lambda _, rec=a: edit_adm(rec),
                                ),
                            ],
                            spacing=12,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    )
                )

        def edit_adm(rec: dict[str, Any]) -> None:
            state["edit_id"] = rec["id"]
            adm_user_tf.value = rec.get("username", "")
            adm_name_tf.value = rec.get("nama_lengkap", "")
            adm_pw_tf.value = ""
            adm_status_dd.value = rec.get("status", "aktif")
            save_adm_txt.value = "Simpan Perubahan Pengurus"
            self._safe_update()

        def save_adm(_=None) -> None:
            adm_user_tf.error = None
            adm_name_tf.error = None
            adm_pw_tf.error = None
            u_val = (adm_user_tf.value or "").strip()
            n_val = (adm_name_tf.value or "").strip()
            p_val = adm_pw_tf.value or ""
            has_err = False
            if not u_val:
                adm_user_tf.error = "Username pengurus wajib diisi."
                has_err = True
            if not n_val:
                adm_name_tf.error = "Nama lengkap pengurus wajib diisi."
                has_err = True
            if not state["edit_id"] and len(p_val) < 6:
                adm_pw_tf.error = "Password minimal 6 karakter."
                has_err = True
            elif state["edit_id"] and p_val and len(p_val) < 6:
                adm_pw_tf.error = "Password baru minimal 6 karakter."
                has_err = True
            if has_err:
                self._safe_update()
                return
            try:
                save_admin_account(
                    username=u_val,
                    nama_lengkap=n_val,
                    status=adm_status_dd.value or "aktif",
                    password=p_val,
                    edit_id=state["edit_id"],
                    current_admin_id=self._admin.get("id"),
                )
                reset_adm_form()
                load_admins()
                self._safe_update()
                show_admin_snackbar(self._page, "Data akun pengurus berhasil disimpan.")
            except Exception as exc:
                show_admin_snackbar(self._page, str(exc), is_error=True)

        load_admins()

        return ft.Container(
            bgcolor=SURFACE_IVORY,
            border=ft.Border.all(1, BORDER_SUBTLE),
            border_radius=14,
            padding=24,
            shadow=shadow_sm(),
            content=ft.Column(
                [
                    ft.Text(
                        "Kelola Daftar Pengurus / Admin",
                        font_family="PlayfairDisplay",
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.ResponsiveRow(
                        [
                            ft.Container(
                                col={"xs": 12, "md": 5},
                                content=ft.Column(
                                    [
                                        adm_user_tf,
                                        adm_name_tf,
                                        adm_pw_tf,
                                        adm_status_dd,
                                        ft.Row(
                                            [
                                                ft.FilledButton(
                                                    content=save_adm_txt,
                                                    bgcolor=PRIMARY_TEAL,
                                                    height=44,
                                                    on_click=save_adm,
                                                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                                                ),
                                                ft.OutlinedButton(
                                                    "Reset",
                                                    height=44,
                                                    on_click=reset_adm_form,
                                                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                                                ),
                                            ],
                                            spacing=10,
                                        ),
                                    ],
                                    spacing=10,
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "md": 7},
                                content=admins_list_col,
                            ),
                        ],
                        spacing=20,
                        run_spacing=16,
                    ),
                ],
                spacing=14,
            ),
        )

    # =========================================================================
    # KELOLA MEDIA LOKAL (DARI main.py)
    # =========================================================================
    def _build_media_view(self) -> ft.Control:
        media_col = ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

        def load_media() -> None:
            media_col.controls.clear()
            try:
                files = list_media_files()
            except Exception as exc:
                media_col.controls.append(self._build_error_card(str(exc)))
                return
            if not files:
                media_col.controls.append(
                    ft.Text("Folder media masih kosong.", font_family="PlusJakartaSans", size=16, color=TEXT_SECONDARY)
                )
                return
            for info in files:
                nama = info["name"]
                media_col.controls.append(
                    ft.Container(
                        bgcolor=SURFACE_IVORY,
                        border=ft.Border.all(1, BORDER_SUBTLE),
                        border_radius=10,
                        padding=14,
                        content=ft.Row(
                            [
                                ft.Icon(
                                    ft.Icons.VIDEO_FILE_ROUNDED if info["is_video"] else ft.Icons.IMAGE_ROUNDED,
                                    color=PRIMARY_TEAL,
                                    size=28,
                                ),
                                ft.Column(
                                    [
                                        ft.Text(
                                            nama,
                                            font_family="PlusJakartaSans",
                                            size=15,
                                            weight=ft.FontWeight.BOLD,
                                            color=TEXT_PRIMARY,
                                        ),
                                        ft.Text(
                                            f"{info['size_kb']:,.0f} KB  |  Digunakan pada {info['used_count']} konten",
                                            font_family="PlusJakartaSans",
                                            size=13,
                                            color=TEXT_SECONDARY,
                                        ),
                                    ],
                                    spacing=2,
                                    expand=True,
                                ),
                                ft.OutlinedButton(
                                    "Buka",
                                    height=38,
                                    on_click=lambda _, p=info["full_path"]: open_external_media(p),
                                ),
                                ft.FilledButton(
                                    "Hapus",
                                    bgcolor="#8C2A2A",
                                    color=WHITE,
                                    height=38,
                                    on_click=lambda _, n=nama, u=info["used_count"]: confirm_del_media(n, u),
                                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                                ),
                            ],
                            spacing=12,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    )
                )

        async def handle_upload(_=None) -> None:
            files = await self._file_picker.pick_files(
                dialog_title="Unggah Foto ke Pustaka Lokal",
                allow_multiple=True,
                file_type=ft.FilePickerFileType.IMAGE,
            )
            if files:
                try:
                    upload_media_files([f.path for f in files if f.path])
                    load_media()
                    self._safe_update()
                    show_admin_snackbar(self._page, "Foto media berhasil diunggah.")
                except Exception as exc:
                    show_admin_snackbar(self._page, f"Gagal mengunggah media: {exc}", is_error=True)

        def confirm_del_media(nama: str, used_count: int) -> None:
            msg = f"Hapus file '{nama}' dari folder media?"
            if used_count:
                msg += f"\nFile ini sedang dipakai pada {used_count} konten dan referensinya akan dilepas."

            def do_del(_=None) -> None:
                try:
                    self._page.pop_dialog()
                except Exception:
                    pass
                try:
                    delete_media_file(nama)
                    load_media()
                    self._safe_update()
                    show_admin_snackbar(self._page, f"File '{nama}' berhasil dihapus.")
                except Exception as exc:
                    show_admin_snackbar(self._page, f"Gagal menghapus file: {exc}", is_error=True)

            dlg = ft.AlertDialog(
                bgcolor=SURFACE_IVORY,
                title=ft.Text("Konfirmasi Hapus Media", font_family="PlayfairDisplay", size=22, weight=ft.FontWeight.BOLD),
                content=ft.Text(msg, font_family="PlusJakartaSans", size=15),
                actions=[
                    ft.OutlinedButton("Batal", on_click=lambda _: self._page.pop_dialog()),
                    ft.FilledButton("Hapus", bgcolor="#8C2A2A", color=WHITE, on_click=do_del),
                ],
            )
            self._page.show_dialog(dlg)

        load_media()

        return ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(
                                    "Kelola File Media Lokal",
                                    font_family="PlayfairDisplay",
                                    size=30,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXT_PRIMARY,
                                ),
                                ft.Text(
                                    "Daftar berkas foto pada penyimpanan lokal (video kesenian diputar daring melalui link YouTube agar hemat penyimpanan)",
                                    font_family="PlusJakartaSans",
                                    size=15,
                                    color=TEXT_SECONDARY,
                                ),
                            ],
                            spacing=4,
                            expand=True,
                        ),
                        ft.FilledButton(
                            content=ft.Row(
                                [
                                    ft.Icon(ft.Icons.UPLOAD_FILE_ROUNDED, color=TEXT_ON_GOLD, size=20),
                                    ft.Text(
                                        "Unggah Media",
                                        font_family="PlusJakartaSans",
                                        size=15,
                                        weight=ft.FontWeight.BOLD,
                                        color=TEXT_ON_GOLD,
                                    ),
                                ],
                                spacing=8,
                                tight=True,
                            ),
                            bgcolor=ACCENT_GOLD,
                            height=48,
                            on_click=handle_upload,
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(height=20),
                media_col,
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )


def build_admin_panel(
    page: ft.Page,
    router,
    admin: dict[str, Any],
    file_picker: ft.FilePicker,
    initial_tab: str = "dashboard",
) -> AdminPanelView:
    """Bangun halaman Panel Admin lengkap."""
    return AdminPanelView(
        page=page,
        router=router,
        admin=admin,
        file_picker=file_picker,
        initial_tab=initial_tab,
    )
