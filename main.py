"""main.py - Aplikasi Desktop "Bengkalis Kami" (Budaya Kabupaten Bengkalis).

Didesain untuk pameran / kiosk informasi Lembaga Adat Melayu Riau (LAMR)
menggunakan framework Flet.

Cara menjalankan:
    env_linux/bin/python main.py   (Linux)
    env\\Scripts\\python main.py    (Windows)

Login admin bawaan:  username = admin   |   password = admin123
"""
import math
import os
import re
from urllib.parse import parse_qs, urlparse

import flet as ft
import flet.canvas as cv

from database import BASE_DIR, KATEGORI, KELAS, MEDIA_DIR, Database, buka_file

# ================================================================ PALET WARNA
# Royal Melayu Riau (Lembaga Adat Melayu Riau)
ZAMRUD      = "#0B3B2E"   # Hijau Zamrud Tua — sidebar & hero banner
ZAMRUD_MED  = "#0F4D3A"   # Zamrud medium — hover sidebar
ZAMRUD_LT   = "#145C45"   # Zamrud terang — aksen aktif
EMAS        = "#D4AF37"   # Emas Songket utama
EMAS_LT     = "#E5A93C"   # Emas muda — sub-judul, aksen teks
KREM        = "#F8F6F0"   # Krem Gading Hangat — latar utama pameran
KARTU_BG    = "#FFFFFF"   # Putih bersih — kartu konten
BORDER      = "#E2DDD2"   # Garis tepi halus
TEKS        = "#1A1A2E"   # Teks utama gelap
REDUP       = "#6B7060"   # Teks sekunder
PUTIH       = "#FFFFFF"

MAROON      = "#8B1A2A"   # Merah Tenun / Hapus / Keluar
ORANYE      = "#C87A1E"   # Ubah
HIJAU_OK    = "#1E6B3A"   # Sukses
ABU         = "#7A8080"

WARNA = {
    "sejarah":      "#8B1A2A",
    "makanan_khas": "#B87018",
    "pakaian_adat": "#1A6070",
    "kesenian":     "#1E6B3A",
    "tradisi":      "#4A3A80",
}

IKON_KAT = {
    "sejarah":      ft.Icons.ACCOUNT_BALANCE_ROUNDED,
    "makanan_khas": ft.Icons.RESTAURANT_MENU_ROUNDED,
    "pakaian_adat": ft.Icons.CHECKROOM_ROUNDED,
    "kesenian":     ft.Icons.THEATER_COMEDY_ROUNDED,
    "tradisi":      ft.Icons.FESTIVAL_ROUNDED,
}

DESKRIPSI_KAT = {
    "sejarah":      "Warisan & peristiwa bersejarah",
    "makanan_khas": "Kuliner ciri khas Bengkalis",
    "pakaian_adat": "Busana tradisional Melayu",
    "kesenian":     "Seni pertunjukan & musik",
    "tradisi":      "Upacara & adat istiadat",
}

SERIF = "Georgia"
SANS  = "Segoe UI"


# ============================================================== HELPER VISUAL
def ekstraksi_youtube_id(url: str) -> str:
    """Ambil ID video YouTube dari berbagai format URL (watch, youtu.be, shorts, embed)."""
    if not url:
        return ""
    u = url.strip()
    if not u.lower().startswith(("http://", "https://")):
        return ""
    parsed = urlparse(u)
    host = parsed.netloc.lower()
    if "youtu.be" in host:
        return parsed.path.lstrip("/").split("/")[0]
    if "youtube.com" in host:
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [""])[0]
        m = re.match(r"^/(embed|shorts|v)/([^/?]+)", parsed.path)
        if m:
            return m.group(2)
    return ""


def strip_pucuk_rebung(lebar: int = 1200, tinggi: int = 14, lebar_motif: int = 28) -> cv.Canvas:
    """Gambar ornamen pucuk rebung Melayu Riau menggunakan Flet Canvas."""
    shapes = []
    jumlah = math.ceil(lebar / lebar_motif) + 2
    for i in range(jumlah):
        x = i * lebar_motif
        # Segitiga luar Emas Songket
        shapes.append(
            cv.Path(
                elements=[
                    cv.Path.MoveTo(x, tinggi),
                    cv.Path.LineTo(x + lebar_motif / 2, 2),
                    cv.Path.LineTo(x + lebar_motif, tinggi),
                    cv.Path.Close(),
                ],
                paint=ft.Paint(color=EMAS, style=ft.PaintingStyle.FILL),
            )
        )
        # Segitiga dalam Merah Tenun
        shapes.append(
            cv.Path(
                elements=[
                    cv.Path.MoveTo(x + lebar_motif * 0.28, tinggi),
                    cv.Path.LineTo(x + lebar_motif / 2, tinggi * 0.45),
                    cv.Path.LineTo(x + lebar_motif * 0.72, tinggi),
                    cv.Path.Close(),
                ],
                paint=ft.Paint(color=MAROON, style=ft.PaintingStyle.FILL),
            )
        )
    return cv.Canvas(
        shapes=shapes,
        width=lebar,
        height=tinggi,
    )


def hero_banner(judul: str, subjudul: str, tinggi_pad: int = 26) -> ft.Container:
    """Hero banner zamrud tua dengan garis aksen emas dan strip pucuk rebung di bawah."""
    return ft.Container(
        bgcolor=ZAMRUD,
        border_radius=16,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        shadow=ft.BoxShadow(
            spread_radius=0,
            blur_radius=14,
            color=ft.Colors.with_opacity(0.12, "#000000"),
            offset=ft.Offset(0, 4),
        ),
        content=ft.Column(
            spacing=0,
            controls=[
                ft.Container(
                    padding=ft.Padding.only(left=32, right=32, top=tinggi_pad, bottom=tinggi_pad),
                    gradient=ft.LinearGradient(
                        begin=ft.Alignment.TOP_LEFT,
                        end=ft.Alignment.BOTTOM_RIGHT,
                        colors=[ZAMRUD, "#0F4D3B"],
                    ),
                    content=ft.Column(
                        spacing=8,
                        horizontal_alignment=ft.CrossAxisAlignment.START,
                        controls=[
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.Container(width=44, height=3, bgcolor=EMAS, border_radius=2),
                                    ft.Text(
                                        "LEMBAGA ADAT MELAYU RIAU • KABUPATEN BENGKALIS",
                                        size=11,
                                        weight=ft.FontWeight.W_600,
                                        color=EMAS_LT,
                                    ),
                                ],
                            ),
                            ft.Text(
                                judul,
                                size=28,
                                weight=ft.FontWeight.BOLD,
                                font_family=SERIF,
                                color=PUTIH,
                            ),
                            ft.Text(
                                subjudul,
                                size=14,
                                color="#D7E6DF",
                            ),
                        ],
                    ),
                ),
                ft.Container(
                    height=16,
                    bgcolor=ZAMRUD,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    content=strip_pucuk_rebung(lebar=1600, tinggi=16, lebar_motif=32),
                ),
            ],
        ),
    )


# ============================================================== APLIKASI UTAMA
class BengkalisKamiApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.db = Database()
        self.admin = None
        self.active_key = "beranda"

        # Pengaturan Jendela Desktop
        self.page.title = "Bengkalis Kami — Budaya Negeri Istimewa (LAMR)"
        self.page.bgcolor = KREM
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.padding = 0
        self.page.window.width = 1280
        self.page.window.height = 780
        self.page.window.min_width = 960
        self.page.window.min_height = 640

        ikon = os.path.join(BASE_DIR, "polbeng.ico")
        if os.path.isfile(ikon):
            self.page.window.icon = ikon

        # FilePicker global untuk unggah foto/media admin
        self.file_picker = ft.FilePicker()
        self.page.services.append(self.file_picker)

        # Kontainer Utama
        self.sidebar_container = ft.Container(
            width=250,
            bgcolor=ZAMRUD,
            padding=0,
        )
        self.content_container = ft.Container(
            expand=True,
            bgcolor=KREM,
            padding=ft.Padding.all(22),
        )

        self.page.add(
            ft.Row(
                expand=True,
                spacing=0,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    self.sidebar_container,
                    self.content_container,
                ],
            )
        )

        self.page.on_disconnect = lambda _: self._tutup_db()
        self.bangun_sidebar()
        self.tampil_beranda()

    def _tutup_db(self):
        try:
            self.db.conn.close()
        except Exception:
            pass

    def notif(self, pesan: str, warna: str = HIJAU_OK):
        snack = ft.SnackBar(
            content=ft.Text(pesan, color=PUTIH, weight=ft.FontWeight.W_500),
            bgcolor=warna,
            duration=3000,
        )
        self.page.show_dialog(snack)

    # ------------------------------------------------------------- SIDEBAR
    def _nav_item(self, key: str, ikon, label: str, on_click):
        aktif = self.active_key == key
        item = ft.Container(
            border_radius=10,
            bgcolor=ZAMRUD_LT if aktif else ft.Colors.TRANSPARENT,
            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            margin=ft.Margin.symmetric(horizontal=10, vertical=2),
            ink=True,
            on_click=on_click,
            content=ft.Row(
                spacing=12,
                controls=[
                    ft.Icon(
                        ikon,
                        size=19,
                        color=EMAS if aktif else "#B8D0C6",
                    ),
                    ft.Text(
                        label,
                        size=13,
                        weight=ft.FontWeight.BOLD if aktif else ft.FontWeight.W_400,
                        color=EMAS if aktif else "#E2EFE9",
                    ),
                ],
            ),
        )
        return item

    def bangun_sidebar(self):
        # 1. Header Brand (Zona Teks & Ornamen Terpisah Tegas - Anti Tabrakan)
        header_brand = ft.Container(
            bgcolor=ZAMRUD,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            content=ft.Column(
                spacing=0,
                controls=[
                    ft.Container(
                        padding=ft.Padding.only(left=16, right=16, top=22, bottom=18),
                        alignment=ft.Alignment.CENTER,
                        content=ft.Column(
                            spacing=4,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Text(
                                    "Bengkalis Kami",
                                    size=19,
                                    weight=ft.FontWeight.BOLD,
                                    font_family=SERIF,
                                    color=PUTIH,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Text(
                                    "Budaya Negeri Istimewa",
                                    size=11,
                                    weight=ft.FontWeight.W_600,
                                    color=EMAS_LT,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                            ],
                        ),
                    ),
                    # Garis emas tipis pemisah teks & pucuk rebung
                    ft.Container(height=2, bgcolor=EMAS),
                    # Ornamen pucuk rebung sebagai strip pembatas bawah (tidak menyentuh teks)
                    ft.Container(
                        height=14,
                        bgcolor=ZAMRUD,
                        clip_behavior=ft.ClipBehavior.HARD_EDGE,
                        content=strip_pucuk_rebung(lebar=260, tinggi=14, lebar_motif=26),
                    ),
                ],
            ),
        )

        # 2. Daftar Menu Navigasi
        menu_items = [
            ft.Container(
                padding=ft.Padding.only(left=22, top=14, bottom=4),
                content=ft.Text("JELAJAHI", size=10, weight=ft.FontWeight.BOLD, color="#6D9485"),
            ),
            self._nav_item("beranda", ft.Icons.HOME_ROUNDED, "Beranda", lambda _: self.tampil_beranda()),
        ]

        for kat, cfg in KATEGORI.items():
            menu_items.append(
                self._nav_item(
                    f"kat:{kat}",
                    IKON_KAT[kat],
                    cfg["label"],
                    lambda _, k=kat: self.tampil_kategori(k),
                )
            )

        menu_items.append(
            self._nav_item("cari", ft.Icons.SEARCH_ROUNDED, "Pencarian", lambda _: self.tampil_pencarian())
        )

        # Menu Pengelolaan jika Admin sudah login
        if self.admin:
            menu_items.append(
                ft.Container(
                    padding=ft.Padding.only(left=22, top=16, bottom=4),
                    content=ft.Text("PENGELOLAAN", size=10, weight=ft.FontWeight.BOLD, color="#6D9485"),
                )
            )
            menu_items.append(
                self._nav_item("dashboard", ft.Icons.DASHBOARD_ROUNDED, "Dashboard", lambda _: self.tampil_dashboard())
            )
            for kat, cfg in KATEGORI.items():
                menu_items.append(
                    self._nav_item(
                        f"kelola:{kat}",
                        ft.Icons.EDIT_NOTE_ROUNDED,
                        f"Kelola {cfg['label']}",
                        lambda _, k=kat: self.tampil_kelola_konten(k),
                    )
                )
            menu_items.append(
                self._nav_item("media", ft.Icons.PERM_MEDIA_ROUNDED, "Kelola Media", lambda _: self.tampil_kelola_media())
            )
            menu_items.append(
                self._nav_item("admin", ft.Icons.PEOPLE_ALT_ROUNDED, "Kelola Admin", lambda _: self.tampil_kelola_admin())
            )
            menu_items.append(
                self._nav_item("akun", ft.Icons.SETTINGS_ROUNDED, "Pengaturan Akun", lambda _: self.tampil_pengaturan_akun())
            )

        # 3. Footer Sidebar (Tentang Aplikasi & Login Admin Subtle)
        footer_controls = [
            ft.Divider(height=1, color="#1D5242"),
            self._nav_item("tentang", ft.Icons.INFO_OUTLINE_ROUNDED, "Tentang Aplikasi", lambda _: self.tampil_tentang()),
        ]

        if self.admin:
            footer_controls.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=18, vertical=4),
                    content=ft.Text(
                        f"Admin: {self.admin['nama_lengkap']}",
                        size=11,
                        color="#8FB3A6",
                    ),
                )
            )
            footer_controls.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=6),
                    content=ft.Button(
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=6,
                            controls=[
                                ft.Icon(ft.Icons.LOGOUT_ROUNDED, size=16, color=PUTIH),
                                ft.Text("Keluar Admin", size=12, weight=ft.FontWeight.BOLD, color=PUTIH),
                            ],
                        ),
                        bgcolor=MAROON,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                        on_click=lambda _: self._logout(),
                    ),
                )
            )
        else:
            footer_controls.append(
                ft.Container(
                    padding=ft.Padding.only(left=14, right=14, top=6, bottom=14),
                    content=ft.OutlinedButton(
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=6,
                            controls=[
                                ft.Icon(ft.Icons.LOCK_OUTLINE_ROUNDED, size=15, color="#94B0A7"),
                                ft.Text("Login Admin", size=12, color="#94B0A7"),
                            ],
                        ),
                        style=ft.ButtonStyle(
                            side=ft.BorderSide(1, "#2A4D43"),
                            shape=ft.RoundedRectangleBorder(radius=8),
                        ),
                        on_click=lambda _: self.tampil_login(),
                    ),
                )
            )

        self.sidebar_container.content = ft.Column(
            expand=True,
            spacing=0,
            controls=[
                header_brand,
                ft.ListView(
                    expand=True,
                    spacing=0,
                    padding=ft.Padding.symmetric(vertical=6),
                    controls=menu_items,
                ),
                ft.Column(spacing=2, controls=footer_controls),
            ],
        )
        self.page.update()

    def _set_halaman(self, key: str, kontrol: ft.Control):
        self.active_key = key
        self.bangun_sidebar()
        self.content_container.content = kontrol
        self.page.update()

    # ============================================================= BERANDA
    def tampil_beranda(self):
        input_cari = ft.TextField(
            hint_text="Ketik kata kunci budaya... (misal: zapin, lempuk, lampu colok)",
            border_color="#D4CFC4",
            focused_border_color=EMAS,
            bgcolor=KARTU_BG,
            border_radius=10,
            text_size=14,
            expand=True,
            on_submit=lambda e: self.tampil_pencarian(e.control.value.strip()),
        )

        search_card = ft.Container(
            bgcolor=KARTU_BG,
            border=ft.Border.all(1, BORDER),
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=20, vertical=14),
            shadow=ft.BoxShadow(
                blur_radius=8,
                color=ft.Colors.with_opacity(0.04, "#000000"),
                offset=ft.Offset(0, 2),
            ),
            content=ft.Row(
                spacing=14,
                controls=[
                    ft.Icon(ft.Icons.SEARCH_ROUNDED, color=ZAMRUD, size=22),
                    ft.Text("Mau tahu apa hari ini?", size=14, weight=ft.FontWeight.BOLD, color=TEKS),
                    input_cari,
                    ft.Button(
                        content=ft.Text("Cari Budaya", size=13, weight=ft.FontWeight.BOLD, color=ZAMRUD),
                        bgcolor=EMAS,
                        height=44,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                        on_click=lambda _: self.tampil_pencarian(input_cari.value.strip()),
                    ),
                ],
            ),
        )

        # 5 Kartu Kategori Responsif (ResponsiveRow)
        jumlah = self.db.hitung()
        kartu_kategori = []
        for kat, cfg in KATEGORI.items():
            warna = WARNA[kat]
            card = ft.Container(
                col={"xs": 12, "sm": 6, "md": 4, "lg": 2.4},
                bgcolor=KARTU_BG,
                border=ft.Border.all(1, BORDER),
                border_radius=14,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                ink=True,
                on_click=lambda _, k=kat: self.tampil_kategori(k),
                shadow=ft.BoxShadow(
                    blur_radius=8,
                    color=ft.Colors.with_opacity(0.05, "#000000"),
                    offset=ft.Offset(0, 2),
                ),
                content=ft.Column(
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(height=5, bgcolor=warna),
                        ft.Container(
                            padding=ft.Padding.symmetric(horizontal=14, vertical=16),
                            content=ft.Column(
                                spacing=6,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Container(
                                        width=52,
                                        height=52,
                                        border_radius=26,
                                        bgcolor=ft.Colors.with_opacity(0.12, warna),
                                        alignment=ft.Alignment.CENTER,
                                        content=ft.Icon(IKON_KAT[kat], size=28, color=warna),
                                    ),
                                    ft.Text(
                                        cfg["label"],
                                        size=15,
                                        weight=ft.FontWeight.BOLD,
                                        color=TEKS,
                                        text_align=ft.TextAlign.CENTER,
                                    ),
                                    ft.Text(
                                        DESKRIPSI_KAT[kat],
                                        size=11,
                                        color=REDUP,
                                        text_align=ft.TextAlign.CENTER,
                                    ),
                                    ft.Container(
                                        margin=ft.Margin.only(top=4),
                                        padding=ft.Padding.symmetric(horizontal=12, vertical=4),
                                        border_radius=20,
                                        bgcolor=warna,
                                        content=ft.Text(
                                            f"{jumlah[kat]} konten",
                                            size=11,
                                            weight=ft.FontWeight.BOLD,
                                            color=PUTIH,
                                        ),
                                    ),
                                ],
                            ),
                        ),
                    ],
                ),
            )
            # Efek hover border emas
            card.on_hover = lambda e, c=card: self._hover_card(c, e.data == "true")
            kartu_kategori.append(card)

        # Daftar Konten Terbaru
        list_terbaru = []
        for kat, judul in self.db.terbaru(5):
            warna = WARNA[kat]
            row_card = ft.Container(
                bgcolor=KARTU_BG,
                border=ft.Border.all(1, BORDER),
                border_radius=12,
                padding=ft.Padding.symmetric(horizontal=16, vertical=12),
                ink=True,
                on_click=lambda _, k=kat, j=judul: self.tampil_kategori(k, pilih_judul=j),
                content=ft.Row(
                    spacing=14,
                    controls=[
                        ft.Container(width=4, height=32, bgcolor=warna, border_radius=2),
                        ft.Icon(IKON_KAT[kat], size=20, color=warna),
                        ft.Text(
                            judul,
                            size=14,
                            weight=ft.FontWeight.W_600,
                            color=TEKS,
                            expand=True,
                        ),
                        ft.Container(
                            padding=ft.Padding.symmetric(horizontal=12, vertical=4),
                            border_radius=20,
                            bgcolor=warna,
                            content=ft.Text(
                                KATEGORI[kat]["label"],
                                size=11,
                                weight=ft.FontWeight.BOLD,
                                color=PUTIH,
                            ),
                        ),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, color=REDUP, size=20),
                    ],
                ),
            )
            row_card.on_hover = lambda e, c=row_card: self._hover_card(c, e.data == "true")
            list_terbaru.append(row_card)

        beranda_view = ft.ListView(
            expand=True,
            spacing=14,
            controls=[
                hero_banner(
                    "Selamat Datang di Bengkalis Kami",
                    "Jelajahi kekayaan sejarah, kuliner, busana adat, kesenian, dan tradisi Melayu Kabupaten Bengkalis.",
                ),
                search_card,
                ft.Container(
                    padding=ft.Padding.only(top=6, left=4),
                    content=ft.Text("Jelajahi Budaya", size=20, weight=ft.FontWeight.BOLD, font_family=SERIF, color=ZAMRUD),
                ),
                ft.ResponsiveRow(
                    spacing=12,
                    run_spacing=12,
                    controls=kartu_kategori,
                ),
                ft.Container(
                    padding=ft.Padding.only(top=10, left=4),
                    content=ft.Text("Konten Terbaru", size=20, weight=ft.FontWeight.BOLD, font_family=SERIF, color=ZAMRUD),
                ),
                ft.Column(spacing=8, controls=list_terbaru),
            ],
        )
        self._set_halaman("beranda", beranda_view)

    def _hover_card(self, card: ft.Container, hovered: bool):
        card.border = ft.Border.all(1.5 if hovered else 1, EMAS if hovered else BORDER)
        card.bgcolor = "#FFFDF6" if hovered else KARTU_BG
        card.update()

    # ==================================================== KATEGORI & PENCARIAN
    def tampil_kategori(self, kat: str, pilih_judul: str = ""):
        self._halaman_eksplorasi(kategori=kat, kata="", pilih_judul=pilih_judul)

    def tampil_pencarian(self, kata: str = ""):
        self._halaman_eksplorasi(kategori=None, kata=kata)

    def _halaman_eksplorasi(self, kategori=None, kata: str = "", pilih_judul: str = ""):
        warna_tema = WARNA.get(kategori, ZAMRUD_LT)
        list_kolom = ft.ListView(expand=True, spacing=6)
        panel_detail = ft.Container(
            expand=True,
            bgcolor=KARTU_BG,
            border=ft.Border.all(1, BORDER),
            border_radius=14,
            padding=24,
        )

        def tampilkan_kosong():
            panel_detail.content = ft.Column(
                expand=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
                controls=[
                    ft.Icon(ft.Icons.MENU_BOOK_ROUNDED, size=64, color="#C5C0B5"),
                    ft.Text("Pilih Konten di Sebelah Kiri", size=18, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                    ft.Text("Detail informasi, galeri foto, dan video budaya akan tampil di sini.", size=13, color=REDUP),
                ],
            )
            self.page.update()

        def tampilkan_detail(obj):
            w = WARNA[obj.kategori]
            konten_detail = [
                # Header Detail
                ft.Container(
                    bgcolor=w,
                    border_radius=12,
                    padding=20,
                    content=ft.Column(
                        spacing=8,
                        horizontal_alignment=ft.CrossAxisAlignment.START,
                        controls=[
                            ft.Container(
                                padding=ft.Padding.symmetric(horizontal=12, vertical=4),
                                border_radius=20,
                                bgcolor=PUTIH,
                                content=ft.Row(
                                    tight=True,
                                    spacing=6,
                                    controls=[
                                        ft.Icon(IKON_KAT[obj.kategori], size=15, color=w),
                                        ft.Text(KATEGORI[obj.kategori]["label"], size=11, weight=ft.FontWeight.BOLD, color=w),
                                    ],
                                ),
                            ),
                            ft.Text(obj.judul, size=24, weight=ft.FontWeight.BOLD, font_family=SERIF, color=PUTIH),
                        ],
                    ),
                )
            ]

            # Galeri Foto
            foto_valid = [
                self.db.resolve(p)
                for p in obj.galeri
                if os.path.isfile(self.db.resolve(p))
            ]
            if foto_valid:
                idx_state = {"i": 0}
                img_utama = ft.Image(
                    src=foto_valid[0],
                    height=320,
                    fit=ft.ImageFit.CONTAIN,
                    border_radius=10,
                )
                lbl_foto = ft.Text(f"Foto 1 dari {len(foto_valid)}", size=12, color=REDUP)

                def ganti_foto(delta):
                    idx_state["i"] = (idx_state["i"] + delta) % len(foto_valid)
                    img_utama.src = foto_valid[idx_state["i"]]
                    lbl_foto.value = f"Foto {idx_state['i'] + 1} dari {len(foto_valid)}"
                    self.page.update()

                galeri_controls = [
                    ft.Container(
                        alignment=ft.Alignment.CENTER,
                        bgcolor="#F5F3EE",
                        border_radius=12,
                        padding=10,
                        content=img_utama,
                    )
                ]
                if len(foto_valid) > 1:
                    galeri_controls.append(
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=16,
                            controls=[
                                ft.IconButton(ft.Icons.CHEVRON_LEFT_ROUNDED, icon_color=w, on_click=lambda _: ganti_foto(-1)),
                                lbl_foto,
                                ft.IconButton(ft.Icons.CHEVRON_RIGHT_ROUNDED, icon_color=w, on_click=lambda _: ganti_foto(1)),
                            ],
                        )
                    )
                konten_detail.append(ft.Column(spacing=6, controls=galeri_controls))

            # Teks Deskripsi & Atribut Khusus OOP
            konten_detail.append(
                ft.Container(
                    padding=ft.Padding.only(top=8),
                    content=ft.Text(obj.tampilkan(), size=15, color=TEKS, selectable=True),
                )
            )

            # Video Khusus Kesenian (Mendukung YouTube & File/URL eksternal)
            if obj.kategori == "kesenian":
                video_url = (obj.extra.get("path_video") or "").strip()
                yt_id = ekstraksi_youtube_id(video_url)

                if yt_id:
                    embed_url = f"https://www.youtube.com/embed/{yt_id}"
                    konten_detail.append(
                        ft.Container(
                            margin=ft.Margin.only(top=10),
                            padding=14,
                            bgcolor="#F5F3EE",
                            border_radius=12,
                            border=ft.Border.all(1, BORDER),
                            content=ft.Column(
                                spacing=10,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Row(
                                                spacing=8,
                                                controls=[
                                                    ft.Icon(ft.Icons.PLAY_CIRCLE_FILL_ROUNDED, color=MAROON, size=22),
                                                    ft.Text("Video Dokumentasi Kesenian (YouTube)", size=14, weight=ft.FontWeight.BOLD, color=TEKS),
                                                ],
                                            ),
                                            ft.OutlinedButton(
                                                content=ft.Text("Buka di Browser", size=12, color=ZAMRUD),
                                                on_click=lambda _: buka_file(video_url),
                                            ),
                                        ],
                                    ),
                                    ft.Container(
                                        height=320,
                                        border_radius=10,
                                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                                        content=ft.WebView(url=embed_url, expand=True),
                                    ),
                                ],
                            ),
                        )
                    )
                else:
                    def putar_fallback(_):
                        try:
                            obj.putarVideo(self.db)
                        except Exception as ex:
                            self.notif(str(ex), MAROON)

                    konten_detail.append(
                        ft.Container(
                            margin=ft.Margin.only(top=8),
                            content=ft.Button(
                                content=ft.Row(
                                    tight=True,
                                    spacing=8,
                                    controls=[
                                        ft.Icon(ft.Icons.PLAY_ARROW_ROUNDED, color=PUTIH),
                                        ft.Text("Putar Video Kesenian", weight=ft.FontWeight.BOLD, color=PUTIH),
                                    ],
                                ),
                                bgcolor=HIJAU_OK,
                                height=42,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                                on_click=putar_fallback,
                            ),
                        )
                    )

            panel_detail.content = ft.ListView(expand=True, spacing=14, controls=konten_detail)
            self.page.update()

        input_search = ft.TextField(
            value=kata,
            hint_text="Cari budaya Bengkalis...",
            border_color="#D4CFC4",
            focused_border_color=EMAS,
            border_radius=10,
            text_size=13,
            expand=True,
            on_submit=lambda _: muat_daftar(),
        )

        def muat_daftar():
            list_kolom.controls.clear()
            tampilkan_kosong()

            if kategori:
                data = self.db.daftar(kategori)
            else:
                q = input_search.value.strip()
                if not q:
                    list_kolom.controls.append(
                        ft.Container(
                            padding=24,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text("Ketik kata kunci lalu tekan Cari.", size=13, color=REDUP, text_align=ft.TextAlign.CENTER),
                        )
                    )
                    self.page.update()
                    return
                data = self.db.cari(q)

            if not data:
                list_kolom.controls.append(
                    ft.Container(
                        padding=24,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Text("Tidak ada konten yang cocok.", size=13, color=REDUP, text_align=ft.TextAlign.CENTER),
                    )
                )

            obj_terpilih = None
            for obj in data:
                if pilih_judul and obj.judul == pilih_judul:
                    obj_terpilih = obj

                sub_badge = (
                    ft.Text(KATEGORI[obj.kategori]["label"], size=11, color=WARNA[obj.kategori], weight=ft.FontWeight.W_600)
                    if not kategori
                    else ft.Container()
                )
                item_btn = ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                    border_radius=10,
                    bgcolor="#F7F5F0",
                    border=ft.Border.all(1, BORDER),
                    ink=True,
                    on_click=lambda _, o=obj: tampilkan_detail(o),
                    content=ft.Row(
                        spacing=10,
                        controls=[
                            ft.Icon(IKON_KAT[obj.kategori], size=18, color=WARNA[obj.kategori]),
                            ft.Column(
                                spacing=2,
                                expand=True,
                                controls=[
                                    ft.Text(obj.judul, size=13, weight=ft.FontWeight.W_600, color=TEKS),
                                    sub_badge,
                                ],
                            ),
                        ],
                    ),
                )
                list_kolom.controls.append(item_btn)

            self.page.update()
            if obj_terpilih:
                tampilkan_detail(obj_terpilih)

        header_kiri = [
            ft.Container(height=5, bgcolor=warna_tema),
            ft.Container(
                padding=ft.Padding.only(left=18, right=18, top=14, bottom=6),
                content=ft.Row(
                    spacing=10,
                    controls=[
                        ft.Icon(
                            IKON_KAT[kategori] if kategori else ft.Icons.SEARCH_ROUNDED,
                            color=warna_tema,
                            size=24,
                        ),
                        ft.Text(
                            KATEGORI[kategori]["label"] if kategori else "Pencarian Budaya",
                            size=20,
                            weight=ft.FontWeight.BOLD,
                            font_family=SERIF,
                            color=TEKS,
                        ),
                    ],
                ),
            ),
        ]

        if not kategori:
            header_kiri.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=6),
                    content=ft.Row(
                        spacing=6,
                        controls=[
                            input_search,
                            ft.Button(
                                content=ft.Text("Cari", color=PUTIH, weight=ft.FontWeight.BOLD),
                                bgcolor=ZAMRUD_LT,
                                height=44,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                                on_click=lambda _: muat_daftar(),
                            ),
                        ],
                    ),
                )
            )

        panel_kiri = ft.Container(
            width=330,
            bgcolor=KARTU_BG,
            border=ft.Border.all(1, BORDER),
            border_radius=14,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Column(
                spacing=0,
                controls=[
                    *header_kiri,
                    ft.Container(
                        expand=True,
                        padding=ft.Padding.all(10),
                        content=list_kolom,
                    ),
                ],
            ),
        )

        tampilkan_kosong()
        if kategori or kata:
            muat_daftar()

        key = f"kat:{kategori}" if kategori else "cari"
        self._set_halaman(
            key,
            ft.Row(
                expand=True,
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[panel_kiri, panel_detail],
            ),
        )

    # ============================================================== TENTANG
    def tampil_tentang(self):
        tim = [
            ("Fitrizalina", "6404250028"),
            ("Farhan Ikhwan", "6404250057"),
            ("Ikhwanul Fahmy", "6404250048"),
        ]
        kartu_tim = []
        for nama, nim in tim:
            kartu_tim.append(
                ft.Container(
                    col={"xs": 12, "md": 4},
                    bgcolor=KARTU_BG,
                    border=ft.Border.all(1, BORDER),
                    border_radius=14,
                    padding=22,
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8,
                        controls=[
                            ft.CircleAvatar(
                                radius=28,
                                bgcolor=ZAMRUD_LT,
                                content=ft.Text(nama[0], size=22, weight=ft.FontWeight.BOLD, font_family=SERIF, color=PUTIH),
                            ),
                            ft.Text(nama, size=15, weight=ft.FontWeight.BOLD, color=TEKS),
                            ft.Text(nim, size=12, color=REDUP),
                        ],
                    ),
                )
            )

        view = ft.ListView(
            expand=True,
            spacing=16,
            controls=[
                hero_banner("Tentang Aplikasi", "Budaya Negeri Istimewa dalam satu genggaman", tinggi_pad=22),
                ft.Container(
                    bgcolor=KARTU_BG,
                    border=ft.Border.all(1, BORDER),
                    border_radius=14,
                    padding=24,
                    content=ft.Text(
                        "Bengkalis Kami adalah aplikasi desktop edukasi dan informasi budaya yang dirancang untuk memperkenalkan serta melestarikan warisan Melayu Kabupaten Bengkalis: Sejarah, Makanan Khas, Pakaian Adat, Kesenian, dan Tradisi.\n\n"
                        "Pengunjung dapat menjelajahi dan mencari seluruh khazanah budaya secara bebas tanpa login, sementara pengurus/admin dapat mengelola konten, galeri media, dan video dokumentasi.",
                        size=14,
                        color=TEKS,
                    ),
                ),
                ft.Text("Tim Pengembang", size=20, weight=ft.FontWeight.BOLD, font_family=SERIF, color=ZAMRUD),
                ft.ResponsiveRow(spacing=12, run_spacing=12, controls=kartu_tim),
                ft.Container(
                    padding=ft.Padding.only(top=6, left=4),
                    content=ft.Text(
                        "Dosen Pengampu: Zuliar Effendi, M.Kom\n"
                        "Program Studi Keamanan Sistem Informasi — Politeknik Negeri Bengkalis",
                        size=13,
                        color=REDUP,
                    ),
                ),
            ],
        )
        self._set_halaman("tentang", view)

    # ================================================================ LOGIN
    def tampil_login(self):
        user_tf = ft.TextField(
            label="Username",
            prefix_icon=ft.Icons.PERSON_OUTLINE_ROUNDED,
            border_radius=10,
            focused_border_color=ZAMRUD,
            autofocus=True,
        )
        pw_tf = ft.TextField(
            label="Password",
            prefix_icon=ft.Icons.LOCK_OUTLINE_ROUNDED,
            password=True,
            can_reveal_password=True,
            border_radius=10,
            focused_border_color=ZAMRUD,
            on_submit=lambda _: proses_login(),
        )
        err_txt = ft.Text("", color=MAROON, size=12)

        def proses_login():
            adm, err = self.db.login(user_tf.value.strip(), pw_tf.value)
            if adm:
                self.admin = adm
                self.notif(f"Selamat datang, {adm['nama_lengkap']}!")
                self.tampil_dashboard()
            else:
                err_txt.value = err
                self.page.update()

        card_login = ft.Container(
            width=420,
            bgcolor=KARTU_BG,
            border=ft.Border.all(1, BORDER),
            border_radius=16,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            shadow=ft.BoxShadow(
                blur_radius=16,
                color=ft.Colors.with_opacity(0.1, "#000000"),
                offset=ft.Offset(0, 6),
            ),
            content=ft.Column(
                spacing=0,
                controls=[
                    ft.Container(
                        bgcolor=ZAMRUD,
                        padding=24,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=4,
                            controls=[
                                ft.Icon(ft.Icons.ADMIN_PANEL_SETTINGS_ROUNDED, color=EMAS, size=36),
                                ft.Text("Login Pengurus / Admin", size=20, weight=ft.FontWeight.BOLD, font_family=SERIF, color=PUTIH),
                                ft.Text("Kelola konten budaya Bengkalis Kami", size=12, color=EMAS_LT),
                            ],
                        ),
                    ),
                    ft.Container(height=12, bgcolor=ZAMRUD, content=strip_pucuk_rebung(lebar=440, tinggi=12, lebar_motif=24)),
                    ft.Container(
                        padding=28,
                        content=ft.Column(
                            spacing=14,
                            controls=[
                                user_tf,
                                pw_tf,
                                err_txt,
                                ft.Button(
                                    content=ft.Text("Masuk ke Panel Admin", size=14, weight=ft.FontWeight.BOLD, color=PUTIH),
                                    bgcolor=ZAMRUD_LT,
                                    height=44,
                                    width=364,
                                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                                    on_click=lambda _: proses_login(),
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )

        self._set_halaman(
            "login",
            ft.Container(
                expand=True,
                alignment=ft.Alignment.CENTER,
                content=card_login,
            ),
        )

    def _logout(self):
        self.admin = None
        self.notif("Anda telah keluar dari mode admin.", ZAMRUD_LT)
        self.tampil_beranda()

    # ============================================================ DASHBOARD
    def tampil_dashboard(self):
        if not self.admin:
            return self.tampil_login()

        jumlah = self.db.hitung()
        total = sum(jumlah.values())
        maks = max(max(jumlah.values()), 1)

        stat_items = [("Total Konten", total, ZAMRUD, ft.Icons.LIBRARY_BOOKS_ROUNDED)] + [
            (cfg["label"], jumlah[k], WARNA[k], IKON_KAT[k]) for k, cfg in KATEGORI.items()
        ]
        stat_cards = []
        for label, n, warna, ikon in stat_items:
            stat_cards.append(
                ft.Container(
                    col={"xs": 6, "md": 4, "lg": 2},
                    bgcolor=KARTU_BG,
                    border=ft.Border.all(1, BORDER),
                    border_radius=12,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    content=ft.Column(
                        spacing=0,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(height=4, bgcolor=warna),
                            ft.Container(
                                padding=14,
                                content=ft.Column(
                                    spacing=4,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Icon(ikon, color=warna, size=22),
                                        ft.Text(str(n), size=26, weight=ft.FontWeight.BOLD, font_family=SERIF, color=warna),
                                        ft.Text(label, size=11, color=REDUP, text_align=ft.TextAlign.CENTER),
                                    ],
                                ),
                            ),
                        ],
                    ),
                )
            )

        # Sebaran konten
        bar_sebaran = []
        for kat, cfg in KATEGORI.items():
            bar_sebaran.append(
                ft.Row(
                    spacing=10,
                    controls=[
                        ft.Text(cfg["label"], width=110, size=13, color=TEKS),
                        ft.ProgressBar(
                            value=jumlah[kat] / maks,
                            color=WARNA[kat],
                            bgcolor="#E6E0D6",
                            height=10,
                            border_radius=5,
                            expand=True,
                        ),
                        ft.Text(str(jumlah[kat]), width=28, size=13, weight=ft.FontWeight.BOLD, color=TEKS),
                    ],
                )
            )

        # Aktivitas terbaru
        list_akt = [
            ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(IKON_KAT[kat], size=18, color=WARNA[kat]),
                    ft.Text(judul, size=13, color=TEKS, expand=True),
                ],
            )
            for kat, judul in self.db.terbaru(5)
        ]

        # Aksi cepat
        aksi_btns = [
            ft.Button(
                content=ft.Text(f"+ {cfg['label']}", color=PUTIH, weight=ft.FontWeight.BOLD, size=12),
                bgcolor=WARNA[kat],
                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
                on_click=lambda _, k=kat: self.tampil_kelola_konten(k),
            )
            for kat, cfg in KATEGORI.items()
        ]

        view = ft.ListView(
            expand=True,
            spacing=16,
            controls=[
                hero_banner(
                    f"Selamat Datang, {self.admin['nama_lengkap']}",
                    "Panel pengelolaan informasi budaya Bengkalis Kami",
                    tinggi_pad=20,
                ),
                ft.ResponsiveRow(spacing=10, run_spacing=10, controls=stat_cards),
                ft.ResponsiveRow(
                    spacing=14,
                    run_spacing=14,
                    controls=[
                        ft.Container(
                            col={"xs": 12, "md": 6},
                            bgcolor=KARTU_BG,
                            border=ft.Border.all(1, BORDER),
                            border_radius=14,
                            padding=20,
                            content=ft.Column(
                                spacing=12,
                                controls=[
                                    ft.Text("Sebaran Konten Budaya", size=16, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                                    *bar_sebaran,
                                ],
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "md": 6},
                            bgcolor=KARTU_BG,
                            border=ft.Border.all(1, BORDER),
                            border_radius=14,
                            padding=20,
                            content=ft.Column(
                                spacing=10,
                                controls=[
                                    ft.Text("Konten Terbaru Ditambahkan", size=16, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                                    *list_akt,
                                ],
                            ),
                        ),
                    ],
                ),
                ft.Text("Aksi Cepat Tambah Konten", size=16, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                ft.Row(wrap=True, spacing=10, run_spacing=10, controls=aksi_btns),
            ],
        )
        self._set_halaman("dashboard", view)

    # ======================================================= KELOLA KONTEN
    def tampil_kelola_konten(self, kat: str):
        if not self.admin:
            return self.tampil_login()

        cfg = KATEGORI[kat]
        warna = WARNA[kat]
        state = {"edit_id": None, "galeri": []}

        judul_tf = ft.TextField(label="Judul Konten", border_radius=10, text_size=13)
        desk_tf = ft.TextField(label="Deskripsi Lengkap", multiline=True, min_lines=4, max_lines=6, border_radius=10, text_size=13)

        galeri_col = ft.Column(spacing=6)

        def render_galeri():
            galeri_col.controls.clear()
            if not state["galeri"]:
                galeri_col.controls.append(ft.Text("Belum ada foto dipilih.", size=12, color=REDUP))
            for idx, p in enumerate(state["galeri"]):
                asal = p if os.path.isabs(p) else os.path.join(BASE_DIR, p)
                nama = os.path.basename(p)
                galeri_col.controls.append(
                    ft.Container(
                        bgcolor="#F5F3EE",
                        border_radius=8,
                        padding=6,
                        content=ft.Row(
                            spacing=8,
                            controls=[
                                ft.Image(src=asal, width=40, height=40, fit=ft.ImageFit.COVER, border_radius=6)
                                if os.path.isfile(asal)
                                else ft.Icon(ft.Icons.IMAGE_ROUNDED, size=24, color=REDUP),
                                ft.Text(nama, size=12, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                ft.Container(
                                    bgcolor=EMAS,
                                    border_radius=10,
                                    padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                                    content=ft.Text("Sampul", size=10, weight=ft.FontWeight.BOLD, color=PUTIH),
                                )
                                if idx == 0
                                else ft.IconButton(
                                    ft.Icons.STAR_OUTLINE_ROUNDED,
                                    tooltip="Jadikan Sampul",
                                    icon_size=18,
                                    on_click=lambda _, i=idx: jadikan_sampul(i),
                                ),
                                ft.IconButton(
                                    ft.Icons.DELETE_OUTLINE_ROUNDED,
                                    icon_color=MAROON,
                                    icon_size=18,
                                    on_click=lambda _, i=idx: hapus_foto(i),
                                ),
                            ],
                        ),
                    )
                )
            self.page.update()

        def jadikan_sampul(i: int):
            state["galeri"].insert(0, state["galeri"].pop(i))
            render_galeri()

        def hapus_foto(i: int):
            del state["galeri"][i]
            render_galeri()

        async def pilih_foto(_):
            files = await self.file_picker.pick_files(
                dialog_title="Pilih Foto Budaya",
                allow_multiple=True,
                file_type=ft.FilePickerFileType.IMAGE,
            )
            if files:
                for f in files:
                    if f.path and f.path not in state["galeri"]:
                        state["galeri"].append(f.path)
                render_galeri()

        extra_fields = {}
        extra_controls = []
        for kolom, label, tipe in cfg["kolom"]:
            if tipe == "video":
                tf = ft.TextField(
                    label="URL Video YouTube (disarankan) / Path Video",
                    hint_text="https://www.youtube.com/watch?v=...",
                    border_radius=10,
                    text_size=13,
                    expand=True,
                )

                async def pilih_video(_, target_tf=tf):
                    files = await self.file_picker.pick_files(
                        dialog_title="Pilih File Video",
                        allow_multiple=False,
                        file_type=ft.FilePickerFileType.VIDEO,
                    )
                    if files and files[0].path:
                        target_tf.value = files[0].path
                        self.page.update()

                extra_controls.append(
                    ft.Row(
                        spacing=6,
                        controls=[
                            tf,
                            ft.IconButton(
                                ft.Icons.FOLDER_OPEN_ROUNDED,
                                tooltip="Pilih file lokal",
                                on_click=pilih_video,
                            ),
                        ],
                    )
                )
            else:
                tf = ft.TextField(
                    label=label,
                    multiline=(tipe == "text"),
                    min_lines=2 if tipe == "text" else 1,
                    border_radius=10,
                    text_size=13,
                )
                extra_controls.append(tf)
            extra_fields[kolom] = (tf, tipe, label)

        btn_simpan = ft.Button(
            content=ft.Text("Simpan ke Database", color=PUTIH, weight=ft.FontWeight.BOLD),
            bgcolor=warna,
            height=42,
            width=320,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
            on_click=lambda _: simpan_data(),
        )

        def bersihkan_form():
            state["edit_id"] = None
            state["galeri"] = []
            judul_tf.value = ""
            desk_tf.value = ""
            for tf, _, _ in extra_fields.values():
                tf.value = ""
            btn_simpan.content.value = "Simpan ke Database"
            render_galeri()

        def simpan_data():
            judul = (judul_tf.value or "").strip()
            if not judul:
                self.notif("Judul wajib diisi!", MAROON)
                return
            extra = {}
            try:
                galeri_saved = [self.db.simpan_media(p) for p in state["galeri"]]
                for kolom, (tf, tipe, label) in extra_fields.items():
                    v = (tf.value or "").strip()
                    if tipe == "int":
                        v = int(v) if v else None
                    elif tipe == "video" and v and not v.lower().startswith(("http://", "https://")):
                        v = self.db.simpan_media(v)
                    extra[kolom] = v
            except ValueError:
                self.notif("Kolom angka harus diisi bilangan bulat!", MAROON)
                return
            except FileNotFoundError as ex:
                self.notif(str(ex), MAROON)
                return

            obj = KELAS[kat](
                state["edit_id"],
                judul,
                (desk_tf.value or "").strip(),
                galeri_saved[0] if galeri_saved else "",
                galeri=galeri_saved,
                **extra,
            )
            obj.simpanKeDatabase(self.db)
            bersihkan_form()
            muat_list()
            self.notif("Data berhasil disimpan ke database!")

        def isi_edit(obj):
            bersihkan_form()
            state["edit_id"] = obj.id
            judul_tf.value = obj.judul
            desk_tf.value = obj.deskripsi
            state["galeri"] = list(obj.galeri)
            for kolom, (tf, _, _) in extra_fields.items():
                val = obj.extra.get(kolom)
                tf.value = "" if val is None else str(val)
            btn_simpan.content.value = "Simpan Perubahan"
            render_galeri()

        def konfirmasi_hapus(obj):
            def do_hapus(_):
                self.page.pop_dialog(dlg)
                self.db.hapus(obj.id)
                if state["edit_id"] == obj.id:
                    bersihkan_form()
                muat_list()
                self.notif(f"'{obj.judul}' berhasil dihapus.", MAROON)

            dlg = ft.AlertDialog(
                title=ft.Text("Konfirmasi Hapus"),
                content=ft.Text(f"Yakin ingin menghapus konten '{obj.judul}'?"),
                actions=[
                    ft.TextButton(content="Batal", on_click=lambda _: self.page.pop_dialog(dlg)),
                    ft.Button(content="Hapus", bgcolor=MAROON, color=PUTIH, on_click=do_hapus),
                ],
            )
            self.page.show_dialog(dlg)

        list_data = ft.ListView(expand=True, spacing=8)

        def muat_list():
            list_data.controls.clear()
            data = self.db.daftar(kat)
            if not data:
                list_data.controls.append(
                    ft.Container(
                        padding=30,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Text("Belum ada data pada kategori ini.", color=REDUP),
                    )
                )
            for obj in data:
                list_data.controls.append(
                    ft.Container(
                        bgcolor="#F7F5F0",
                        border=ft.Border.all(1, BORDER),
                        border_radius=10,
                        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                        content=ft.Row(
                            spacing=10,
                            controls=[
                                ft.Container(width=4, height=30, bgcolor=warna, border_radius=2),
                                ft.Column(
                                    spacing=2,
                                    expand=True,
                                    controls=[
                                        ft.Text(obj.judul, size=14, weight=ft.FontWeight.BOLD, color=TEKS),
                                        ft.Text(obj.ringkas(), size=12, color=REDUP),
                                    ],
                                ),
                                ft.Button(content="Ubah",
                                    bgcolor=ORANYE,
                                    color=PUTIH,
                                    height=32,
                                    on_click=lambda _, o=obj: isi_edit(o),
                                ),
                                ft.Button(content="Hapus",
                                    bgcolor=MAROON,
                                    color=PUTIH,
                                    height=32,
                                    on_click=lambda _, o=obj: konfirmasi_hapus(o),
                                ),
                            ],
                        ),
                    )
                )
            self.page.update()

        panel_form = ft.Container(
            width=360,
            bgcolor=KARTU_BG,
            border=ft.Border.all(1, BORDER),
            border_radius=14,
            padding=18,
            content=ft.ListView(
                expand=True,
                spacing=12,
                controls=[
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Icon(IKON_KAT[kat], color=warna, size=22),
                            ft.Text(f"Form {cfg['label']}", size=18, weight=ft.FontWeight.BOLD, font_family=SERIF, color=warna),
                        ],
                    ),
                    judul_tf,
                    desk_tf,
                    ft.Text("Galeri Foto", size=12, weight=ft.FontWeight.BOLD, color=REDUP),
                    ft.OutlinedButton(
                        content=ft.Row(
                            tight=True,
                            spacing=6,
                            controls=[
                                ft.Icon(ft.Icons.ADD_PHOTO_ALTERNATE_ROUNDED, size=18),
                                ft.Text("Tambah Foto"),
                            ],
                        ),
                        on_click=pilih_foto,
                    ),
                    galeri_col,
                    *extra_controls,
                    btn_simpan,
                    ft.OutlinedButton(content="Bersihkan Form",
                        width=320,
                        on_click=lambda _: bersihkan_form(),
                    ),
                ],
            ),
        )

        panel_list = ft.Container(
            expand=True,
            bgcolor=KARTU_BG,
            border=ft.Border.all(1, BORDER),
            border_radius=14,
            padding=20,
            content=ft.Column(
                spacing=12,
                controls=[
                    ft.Text(f"Daftar Data {cfg['label']}", size=18, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                    list_data,
                ],
            ),
        )

        render_galeri()
        muat_list()
        self._set_halaman(
            f"kelola:{kat}",
            ft.Row(
                expand=True,
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[panel_form, panel_list],
            ),
        )

    # ======================================================== KELOLA MEDIA
    def tampil_kelola_media(self):
        if not self.admin:
            return self.tampil_login()

        list_media = ft.ListView(expand=True, spacing=8)

        async def unggah_media(_):
            files = await self.file_picker.pick_files(
                dialog_title="Unggah Gambar / Video",
                allow_multiple=True,
            )
            if files:
                try:
                    for f in files:
                        if f.path:
                            self.db.simpan_media(f.path)
                    self.notif("Media berhasil diunggah.")
                    muat_media()
                except Exception as ex:
                    self.notif(str(ex), MAROON)

        def hapus_media(nama: str):
            dipakai = self.db.pemakaian_media(nama)
            msg = f"Hapus file '{nama}'?"
            if dipakai:
                msg += f"\nFile ini sedang dipakai pada {dipakai} konten dan akan dilepas referensinya."

            def do_del(_):
                self.page.pop_dialog(dlg)
                self.db.hapus_media(nama)
                muat_media()
                self.notif(f"File '{nama}' dihapus.", MAROON)

            dlg = ft.AlertDialog(
                title=ft.Text("Hapus Media"),
                content=ft.Text(msg),
                actions=[
                    ft.TextButton(content="Batal", on_click=lambda _: self.page.pop_dialog(dlg)),
                    ft.Button(content="Hapus", bgcolor=MAROON, color=PUTIH, on_click=do_del),
                ],
            )
            self.page.show_dialog(dlg)

        def muat_media():
            list_media.controls.clear()
            files = self.db.daftar_media()
            if not files:
                list_media.controls.append(ft.Text("Folder media masih kosong.", color=REDUP))
            for nama in files:
                full_p = os.path.join(MEDIA_DIR, nama)
                ukuran = os.path.getsize(full_p) / 1024
                is_vid = nama.lower().endswith((".mp4", ".avi", ".mkv", ".mov", ".webm"))
                list_media.controls.append(
                    ft.Container(
                        bgcolor="#F7F5F0",
                        border=ft.Border.all(1, BORDER),
                        border_radius=10,
                        padding=12,
                        content=ft.Row(
                            spacing=12,
                            controls=[
                                ft.Icon(
                                    ft.Icons.VIDEO_FILE_ROUNDED if is_vid else ft.Icons.IMAGE_ROUNDED,
                                    color=ZAMRUD,
                                    size=26,
                                ),
                                ft.Text(nama, size=13, weight=ft.FontWeight.BOLD, color=TEKS, expand=True),
                                ft.Text(
                                    f"{ukuran:,.0f} KB  •  Dipakai {self.db.pemakaian_media(nama)}x",
                                    size=12,
                                    color=REDUP,
                                ),
                                ft.Button(content="Buka",
                                    bgcolor=HIJAU_OK,
                                    color=PUTIH,
                                    height=32,
                                    on_click=lambda _, p=full_p: buka_file(p),
                                ),
                                ft.Button(content="Hapus",
                                    bgcolor=MAROON,
                                    color=PUTIH,
                                    height=32,
                                    on_click=lambda _, n=nama: hapus_media(n),
                                ),
                            ],
                        ),
                    )
                )
            self.page.update()

        muat_media()
        self._set_halaman(
            "media",
            ft.Container(
                expand=True,
                bgcolor=KARTU_BG,
                border=ft.Border.all(1, BORDER),
                border_radius=14,
                padding=22,
                content=ft.Column(
                    spacing=14,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text("Kelola File Media Lokal", size=20, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                                ft.Button(
                                    content=ft.Row(
                                        tight=True,
                                        spacing=6,
                                        controls=[
                                            ft.Icon(ft.Icons.UPLOAD_FILE_ROUNDED, color=PUTIH, size=18),
                                            ft.Text("Unggah Media", color=PUTIH, weight=ft.FontWeight.BOLD),
                                        ],
                                    ),
                                    bgcolor=ZAMRUD_LT,
                                    height=40,
                                    on_click=unggah_media,
                                ),
                            ],
                        ),
                        list_media,
                    ],
                ),
            ),
        )

    # ======================================================== KELOLA ADMIN
    def tampil_kelola_admin(self):
        if not self.admin:
            return self.tampil_login()

        state = {"edit_id": None}
        u_tf = ft.TextField(label="Username", border_radius=10)
        n_tf = ft.TextField(label="Nama Lengkap", border_radius=10)
        p_tf = ft.TextField(label="Password (kosongkan jika tidak diubah)", password=True, can_reveal_password=True, border_radius=10)
        st_dd = ft.Dropdown(
            label="Status Akun",
            value="aktif",
            border_radius=10,
            options=[ft.dropdown.Option("aktif"), ft.dropdown.Option("nonaktif")],
        )
        btn_save = ft.Button(
            content=ft.Text("Tambah Admin", color=PUTIH, weight=ft.FontWeight.BOLD),
            bgcolor=ZAMRUD_LT,
            height=42,
            width=300,
            on_click=lambda _: simpan_adm(),
        )

        def reset_adm():
            state["edit_id"] = None
            u_tf.value = ""
            n_tf.value = ""
            p_tf.value = ""
            st_dd.value = "aktif"
            btn_save.content.value = "Tambah Admin"
            self.page.update()

        def simpan_adm():
            u, n, p, s = u_tf.value.strip(), n_tf.value.strip(), p_tf.value, st_dd.value
            try:
                if state["edit_id"]:
                    if state["edit_id"] == self.admin["id"] and s == "nonaktif":
                        raise ValueError("Anda tidak dapat menonaktifkan akun sendiri.")
                    self.db.ubah_admin(state["edit_id"], u, n, s, p)
                    if state["edit_id"] == self.admin["id"]:
                        self.admin.update(username=u, nama_lengkap=n)
                        self.bangun_sidebar()
                else:
                    self.db.tambah_admin(u, n, p, s)
                reset_adm()
                muat_adm()
                self.notif("Data admin berhasil disimpan.")
            except ValueError as ex:
                self.notif(str(ex), MAROON)

        def edit_adm(a):
            reset_adm()
            state["edit_id"] = a["id"]
            u_tf.value = a["username"]
            n_tf.value = a["nama_lengkap"]
            st_dd.value = a["status"]
            btn_save.content.value = "Simpan Perubahan"
            self.page.update()

        list_adm = ft.ListView(expand=True, spacing=8)

        def muat_adm():
            list_adm.controls.clear()
            for a in self.db.daftar_admin():
                aktif = a["status"] == "aktif"
                list_adm.controls.append(
                    ft.Container(
                        bgcolor="#F7F5F0",
                        border=ft.Border.all(1, BORDER),
                        border_radius=10,
                        padding=12,
                        content=ft.Row(
                            spacing=12,
                            controls=[
                                ft.CircleAvatar(
                                    bgcolor=ZAMRUD_LT,
                                    content=ft.Text(a["nama_lengkap"][:1].upper(), color=PUTIH, weight=ft.FontWeight.BOLD),
                                ),
                                ft.Column(
                                    spacing=2,
                                    expand=True,
                                    controls=[
                                        ft.Text(a["nama_lengkap"], size=14, weight=ft.FontWeight.BOLD, color=TEKS),
                                        ft.Text(f"@{a['username']}", size=12, color=REDUP),
                                    ],
                                ),
                                ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                    border_radius=20,
                                    bgcolor=HIJAU_OK if aktif else MAROON,
                                    content=ft.Text(a["status"], size=11, color=PUTIH, weight=ft.FontWeight.BOLD),
                                ),
                                ft.Button(content="Ubah", bgcolor=ORANYE, color=PUTIH, height=32, on_click=lambda _, x=a: edit_adm(x)),
                            ],
                        ),
                    )
                )
            self.page.update()

        muat_adm()
        self._set_halaman(
            "admin",
            ft.Row(
                expand=True,
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Container(
                        width=340,
                        bgcolor=KARTU_BG,
                        border=ft.Border.all(1, BORDER),
                        border_radius=14,
                        padding=20,
                        content=ft.Column(
                            spacing=12,
                            controls=[
                                ft.Text("Form Admin", size=18, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                                u_tf,
                                n_tf,
                                p_tf,
                                st_dd,
                                btn_save,
                                ft.OutlinedButton(content="Bersihkan Form", width=300, on_click=lambda _: reset_adm()),
                            ],
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        bgcolor=KARTU_BG,
                        border=ft.Border.all(1, BORDER),
                        border_radius=14,
                        padding=20,
                        content=ft.Column(
                            spacing=12,
                            controls=[
                                ft.Text("Daftar Pengurus / Admin", size=18, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                                list_adm,
                            ],
                        ),
                    ),
                ],
            ),
        )

    # ===================================================== PENGATURAN AKUN
    def tampil_pengaturan_akun(self):
        if not self.admin:
            return self.tampil_login()

        u_tf = ft.TextField(label="Username", value=self.admin["username"], border_radius=10)
        n_tf = ft.TextField(label="Nama Lengkap", value=self.admin["nama_lengkap"], border_radius=10)
        lama_tf = ft.TextField(label="Password Lama", password=True, can_reveal_password=True, border_radius=10)
        baru_tf = ft.TextField(label="Password Baru", password=True, can_reveal_password=True, border_radius=10)
        konf_tf = ft.TextField(label="Konfirmasi Password Baru", password=True, can_reveal_password=True, border_radius=10)

        def save_profil(_):
            try:
                self.db.ubah_admin(self.admin["id"], u_tf.value.strip(), n_tf.value.strip(), self.admin["status"])
                self.admin.update(username=u_tf.value.strip(), nama_lengkap=n_tf.value.strip())
                self.bangun_sidebar()
                self.notif("Profil berhasil diperbarui.")
            except ValueError as ex:
                self.notif(str(ex), MAROON)

        def save_pw(_):
            if baru_tf.value != konf_tf.value:
                self.notif("Konfirmasi password baru tidak sama!", MAROON)
                return
            try:
                self.db.ubah_password(self.admin["id"], lama_tf.value, baru_tf.value)
                lama_tf.value = baru_tf.value = konf_tf.value = ""
                self.page.update()
                self.notif("Password berhasil diubah.")
            except ValueError as ex:
                self.notif(str(ex), MAROON)

        self._set_halaman(
            "akun",
            ft.ListView(
                expand=True,
                spacing=16,
                controls=[
                    ft.Text("Pengaturan Akun", size=24, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                    ft.ResponsiveRow(
                        spacing=16,
                        run_spacing=16,
                        controls=[
                            ft.Container(
                                col={"xs": 12, "md": 6},
                                bgcolor=KARTU_BG,
                                border=ft.Border.all(1, BORDER),
                                border_radius=14,
                                padding=22,
                                content=ft.Column(
                                    spacing=14,
                                    controls=[
                                        ft.Text("Informasi Profil", size=17, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                                        u_tf,
                                        n_tf,
                                        ft.Button(content="Simpan Profil", bgcolor=ZAMRUD_LT, color=PUTIH, height=42, on_click=save_profil),
                                    ],
                                ),
                            ),
                            ft.Container(
                                col={"xs": 12, "md": 6},
                                bgcolor=KARTU_BG,
                                border=ft.Border.all(1, BORDER),
                                border_radius=14,
                                padding=22,
                                content=ft.Column(
                                    spacing=14,
                                    controls=[
                                        ft.Text("Keamanan & Password", size=17, weight=ft.FontWeight.BOLD, font_family=SERIF, color=TEKS),
                                        lama_tf,
                                        baru_tf,
                                        konf_tf,
                                        ft.Button(content="Ubah Password", bgcolor=ORANYE, color=PUTIH, height=42, on_click=save_pw),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ],
            ),
        )


def main(page: ft.Page):
    BengkalisKamiApp(page)


if __name__ == "__main__":
    ft.run(main)