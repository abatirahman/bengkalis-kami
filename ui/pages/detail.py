"""ui/pages/detail.py – Halaman detail konten budaya lengkap.

Menampilkan:
- Hero foto besar dengan efek zoom halus, tombol Kembali, badge kategori, judul serif,
  dan sabuk ornamen Tumpal jelas di bawah hero.
- Kartu cerita (story card) dengan teks >= 20px, line-height 1.6, lebar baris maks ~70 karakter
  (mudah dibaca dari jarak 1 meter), serta menjaga jeda paragraf asli dari database.
- Galeri foto tambahan (grid interaktif -> buka Lightbox dengan panah/swipe & tombol tutup),
  serta penanganan kondisi galeri kosong yang rapi.
- Seksi Konten Terkait (kategori sama, mengecualikan item aktif) memakai PhotoCard.
"""
from __future__ import annotations
import logging
import flet as ft
from app.config import KATEGORI_LABEL
from services.content_service import (
    extract_youtube_id,
    get_all_konten,
    get_kategori_meta,
    open_external_media,
)
from services.image_service import build_tumpal_fallback, get_image_src, resolve_path
from ui.components.lightbox import Lightbox
from ui.components.photo_card import PhotoCard
from ui.components.tumpal import (
    CornerOrnament,
    PatternBackground,
    TumpalBadge,
    tumpal_divider,
    tumpal_hero_border,
)
from ui.theme.colors import (
    ACCENT_GOLD,
    ACCENT_MAROON,
    BG_CREAM,
    BORDER_SUBTLE,
    PRIMARY_TEAL,
    PRIMARY_TEAL_DK,
    SURFACE_IVORY,
    TEXT_ON_DARK,
    TEXT_ON_GOLD,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    WHITE,
    with_alpha,
)
from ui.theme.effects import ANIM_SLOW, anim, grad_hero, shadow_md, shadow_sm

log = logging.getLogger("bengkalis")
_PAD_X = 48
_STORY_MAX_W = 760  # ~68-72 karakter per baris pada ukuran huruf 21px


def _toast(page: ft.Page, msg: str) -> None:
    try:
        page.show_dialog(
            ft.SnackBar(
                content=ft.Text(msg, font_family="PlusJakartaSans", size=16, color=WHITE),
                bgcolor=ACCENT_MAROON,
                duration=4000,
            )
        )
    except Exception:
        log.exception("Gagal menampilkan snackbar: %s", msg)


def _extract_meta_pairs(item) -> list[tuple[str, str]]:
    """Ambil pasangan atribut khusus kategori (mis. Tahun Peristiwa, Bahan Utama)."""
    meta = get_kategori_meta().get(item.kategori, {})
    extra = getattr(item, "extra", {}) or {}
    pairs: list[tuple[str, str]] = []
    for col_name, col_label, col_type in meta.get("kolom", []):
        if col_type == "video":
            continue
        val = extra.get(col_name)
        if val not in (None, ""):
            pairs.append((col_label, str(val)))
    return pairs


def _build_youtube_card(page: ft.Page, judul: str, video_url: str) -> ft.Control:
    """Kartu pemutar video pertunjukan Kesenian berbasis link YouTube (tanpa beban storage lokal)."""
    yt_id = extract_youtube_id(video_url)
    if not yt_id:
        return ft.Container(
            margin=ft.Margin(left=0, top=10, right=0, bottom=0),
            bgcolor=with_alpha(PRIMARY_TEAL, "10"),
            border=ft.Border.all(1.5, BORDER_SUBTLE),
            border_radius=14,
            padding=ft.Padding(left=20, top=18, right=20, bottom=18),
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.ONDEMAND_VIDEO_ROUNDED, color=PRIMARY_TEAL, size=32),
                    ft.Column(
                        [
                            ft.Text(
                                "Tautan Video YouTube Belum Tersedia",
                                font_family="PlayfairDisplay",
                                size=20,
                                weight=ft.FontWeight.BOLD,
                                color=TEXT_PRIMARY,
                            ),
                            ft.Text(
                                "Tambahkan link YouTube melalui Panel Admin untuk menayangkan dokumentasi pertunjukan tanpa membebani ruang penyimpanan lokal.",
                                font_family="PlusJakartaSans",
                                size=16,
                                color=TEXT_SECONDARY,
                            ),
                        ],
                        spacing=4,
                        expand=True,
                    ),
                ],
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    watch_url = f"https://www.youtube.com/watch?v={yt_id}"
    thumb_url = f"https://i.ytimg.com/vi/{yt_id}/hqdefault.jpg"

    def launch_yt(_=None) -> None:
        try:
            open_external_media(watch_url)
        except Exception as exc:
            log.exception("Gagal membuka link YouTube")
            _toast(page, f"Tidak dapat membuka YouTube: {exc}")

    preview_stage = ft.GestureDetector(
        on_tap=launch_yt,
        mouse_cursor=ft.MouseCursor.CLICK,
        content=ft.Container(
            height=340,
            border_radius=12,
            bgcolor=PRIMARY_TEAL_DK,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            border=ft.Border.all(1.5, ACCENT_GOLD),
            content=ft.Stack(
                [
                    ft.Image(
                        src=thumb_url,
                        fit=ft.BoxFit.COVER,
                        error_content=build_tumpal_fallback("kesenian"),
                        left=0,
                        top=0,
                        right=0,
                        bottom=0,
                    ),
                    ft.Container(
                        left=0,
                        top=0,
                        right=0,
                        bottom=0,
                        gradient=ft.LinearGradient(
                            begin=ft.Alignment.TOP_CENTER,
                            end=ft.Alignment.BOTTOM_CENTER,
                            colors=[
                                with_alpha(PRIMARY_TEAL_DK, "45"),
                                with_alpha(PRIMARY_TEAL_DK, "88"),
                                with_alpha(PRIMARY_TEAL_DK, "E8"),
                            ],
                        ),
                    ),
                    ft.Container(
                        left=18,
                        top=18,
                        content=TumpalBadge("STREAMING YOUTUBE", variant="gold", size=12),
                    ),
                    CornerOrnament(size=28, corner="top_right", right=14, top=14),
                    ft.Container(
                        left=0,
                        top=0,
                        right=0,
                        bottom=0,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Container(
                            width=78,
                            height=78,
                            border_radius=39,
                            bgcolor=ACCENT_GOLD,
                            border=ft.Border.all(3, WHITE),
                            shadow=shadow_md(),
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(
                                ft.Icons.PLAY_ARROW_ROUNDED,
                                color=TEXT_ON_GOLD,
                                size=46,
                            ),
                        ),
                    ),
                    ft.Container(
                        left=20,
                        right=20,
                        bottom=18,
                        content=ft.Column(
                            [
                                ft.Text(
                                    f"Dokumentasi Pertunjukan: {judul}",
                                    font_family="PlayfairDisplay",
                                    size=22,
                                    weight=ft.FontWeight.BOLD,
                                    color=WHITE,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Text(
                                    watch_url,
                                    font_family="PlusJakartaSans",
                                    size=14,
                                    color=ACCENT_GOLD,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                            ],
                            spacing=2,
                            tight=True,
                        ),
                    ),
                ],
                height=340,
            ),
        ),
    )

    return ft.Container(
        margin=ft.Margin(left=0, top=12, right=0, bottom=0),
        bgcolor=PRIMARY_TEAL,
        border=ft.Border.all(1.5, ACCENT_GOLD),
        border_radius=16,
        padding=22,
        shadow=shadow_sm(),
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.ONDEMAND_VIDEO_ROUNDED, color=ACCENT_GOLD, size=26),
                        ft.Text(
                            "Video Pertunjukan Kesenian (YouTube)",
                            font_family="PlayfairDisplay",
                            size=24,
                            weight=ft.FontWeight.BOLD,
                            color=WHITE,
                            expand=True,
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                preview_stage,
                ft.Row(
                    [
                        ft.Text(
                            "Diputar langsung melalui YouTube agar hemat penyimpanan lokal.",
                            font_family="PlusJakartaSans",
                            size=15,
                            color=with_alpha(TEXT_ON_DARK, "DD"),
                            expand=True,
                        ),
                        ft.FilledButton(
                            content=ft.Row(
                                [
                                    ft.Icon(ft.Icons.PLAY_CIRCLE_FILL_ROUNDED, color=TEXT_ON_GOLD, size=22),
                                    ft.Text(
                                        "Tonton di YouTube",
                                        font_family="PlusJakartaSans",
                                        size=16,
                                        color=TEXT_ON_GOLD,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                ],
                                spacing=8,
                                tight=True,
                            ),
                            on_click=launch_yt,
                            bgcolor=ACCENT_GOLD,
                            height=50,
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=10),
                                padding=ft.Padding(left=20, top=0, right=20, bottom=0),
                            ),
                        ),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )


def build_detail(page: ft.Page, router, item) -> ft.Column:
    """Bangun halaman detail satu konten budaya."""
    lb = Lightbox(page)
    kat_label = KATEGORI_LABEL.get(item.kategori, item.kategori)
    win_w = int(page.window.width or page.width or 1280)
    inner_w = max(640, win_w - 2 * _PAD_X)

    # Kumpulkan daftar foto galeri yang ada
    raw_galeri: list[str] = list(
        getattr(item, "galeri", None) or ([item.gambar] if item.gambar else [])
    )
    valid_photos = [p for p in raw_galeri if resolve_path(p) is not None]
    lightbox_paths = valid_photos if valid_photos else ([item.gambar] if item.gambar else [])

    # ── 1. Hero Foto Besar (dengan efek subtle zoom saat di-hover & klik ke Lightbox)
    hero_img_ctrl = ft.Image(
        src=get_image_src(item.gambar, item.kategori, max_side=1920),
        fit=ft.BoxFit.COVER,
        width=win_w,
        height=460,
        error_content=build_tumpal_fallback(item.kategori),
    )
    hero_zoom_wrap = ft.Container(
        content=hero_img_ctrl,
        left=0,
        top=0,
        right=0,
        bottom=0,
        scale=ft.Scale(1.0),
        animate_scale=anim(ANIM_SLOW),
    )

    def on_hero_hover(e) -> None:
        hovered = getattr(e, "data", "") == "true" or e.__class__.__name__ == "HoverEvent"
        hero_zoom_wrap.scale = ft.Scale(1.035 if hovered else 1.0)
        try:
            hero_zoom_wrap.update()
        except RuntimeError:
            pass

    hero_overlay = ft.Container(
        left=0,
        top=0,
        right=0,
        bottom=0,
        gradient=grad_hero(),
    )

    back_btn = ft.FilledButton(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.ARROW_BACK_ROUNDED, color=WHITE, size=22),
                ft.Text(
                    "Kembali",
                    font_family="PlusJakartaSans",
                    size=17,
                    color=WHITE,
                    weight=ft.FontWeight.BOLD,
                ),
            ],
            spacing=8,
            tight=True,
        ),
        on_click=lambda _: router.go_back(),
        bgcolor=with_alpha(PRIMARY_TEAL, "D8"),
        height=52,
        left=_PAD_X,
        top=24,
        style=ft.ButtonStyle(
            side=ft.BorderSide(1.5, ACCENT_GOLD),
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding(left=20, top=0, right=20, bottom=0),
        ),
    )

    zoom_btn = ft.FilledButton(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.ZOOM_IN_ROUNDED, color=TEXT_ON_GOLD, size=20),
                ft.Text(
                    f"Perbesar Foto ({len(valid_photos)})",
                    font_family="PlusJakartaSans",
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT_ON_GOLD,
                ),
            ],
            spacing=6,
            tight=True,
        ),
        bgcolor=ACCENT_GOLD,
        height=46,
        right=_PAD_X,
        top=26,
        visible=bool(valid_photos),
        on_click=lambda _: lb.open(
            valid_photos,
            0,
            item.kategori,
        ),
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding(left=16, top=0, right=16, bottom=0),
        ),
    )

    hero_text = ft.Column(
        [
            TumpalBadge(kat_label, variant="gold", size=14),
            ft.Text(
                item.judul,
                font_family="PlayfairDisplay",
                size=46,
                weight=ft.FontWeight.BOLD,
                color=WHITE,
                max_lines=3,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
        ],
        spacing=10,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.START,
        left=_PAD_X,
        right=_PAD_X,
        bottom=36,
    )

    hero_stack = ft.Stack(
        [
            hero_zoom_wrap,
            hero_overlay,
            CornerOrnament(size=36, corner="bottom_right", right=20, bottom=16),
            back_btn,
            zoom_btn,
            hero_text,
        ],
        height=460,
    )

    hero = ft.Container(
        content=ft.GestureDetector(
            content=hero_stack,
            on_enter=lambda _: (
                setattr(hero_zoom_wrap, "scale", ft.Scale(1.035)),
                hero_zoom_wrap.update() if hero_zoom_wrap.page else None,
            ),
            on_exit=lambda _: (
                setattr(hero_zoom_wrap, "scale", ft.Scale(1.0)),
                hero_zoom_wrap.update() if hero_zoom_wrap.page else None,
            ),
        ),
        height=460,
        bgcolor=PRIMARY_TEAL,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
    )

    # Sabuk Tumpal jelas & tegas di bawah hero
    hero_tumpal_strip = tumpal_hero_border(width=win_w, height=26)

    # ── 2. Kartu Cerita (Story Card) + Metadata Kategori
    meta_pairs = _extract_meta_pairs(item)
    meta_widgets: list[ft.Control] = []
    for m_label, m_val in meta_pairs:
        meta_widgets.append(
            ft.Container(
                bgcolor=with_alpha(ACCENT_GOLD, "20"),
                border=ft.Border.all(1.5, with_alpha(ACCENT_GOLD, "80")),
                border_radius=10,
                padding=ft.Padding(left=18, top=14, right=18, bottom=14),
                content=ft.Column(
                    [
                        ft.Text(
                            m_label.upper(),
                            font_family="PlusJakartaSans",
                            size=13,
                            weight=ft.FontWeight.BOLD,
                            color=PRIMARY_TEAL,
                        ),
                        ft.Text(
                            m_val,
                            font_family="PlusJakartaSans",
                            size=20,
                            weight=ft.FontWeight.W_600,
                            color=TEXT_PRIMARY,
                            style=ft.TextStyle(height=1.5),
                            selectable=True,
                        ),
                    ],
                    spacing=4,
                    tight=True,
                ),
            )
        )

    # Preserves line breaks from DB text; minimum 20px (21px), line-height 1.6, max width ~70 chars
    raw_story = (item.deskripsi or "").strip() or item.tampilkan().strip()
    paragraphs = [p.strip() for p in raw_story.split("\n\n") if p.strip()]
    if not paragraphs:
        paragraphs = [raw_story]

    paragraph_controls: list[ft.Control] = [
        ft.Text(
            para,
            font_family="PlusJakartaSans",
            size=21,
            color=TEXT_PRIMARY,
            style=ft.TextStyle(height=1.6),
            selectable=True,
        )
        for para in paragraphs
    ]

    # Seksi Video Pertunjukan YouTube (khusus kategori kesenian — diputar daring tanpa file lokal)
    video_raw = (getattr(item, "extra", {}) or {}).get("path_video") or ""
    if item.kategori == "kesenian":
        paragraph_controls.append(_build_youtube_card(page, item.judul, video_raw))

    # Batasi lebar kolom bacaan sekitar 70 karakter (_STORY_MAX_W = 760px) agar nyaman dibaca dari 1 meter
    readable_story_col = ft.Container(
        width=min(_STORY_MAX_W, inner_w - 64),
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Container(width=48, height=4, bgcolor=ACCENT_GOLD, border_radius=2),
                        ft.Text(
                            "Kisah & Deskripsi Budaya",
                            font_family="PlayfairDisplay",
                            size=28,
                            weight=ft.FontWeight.BOLD,
                            color=PRIMARY_TEAL,
                        ),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                *meta_widgets,
                *paragraph_controls,
            ],
            spacing=18,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )

    story_card = PatternBackground(
        content=ft.Container(
            content=readable_story_col,
            alignment=ft.Alignment.TOP_CENTER,
        ),
        variant="cream",
        padding=ft.Padding(left=40, top=36, right=40, bottom=36),
        border_radius=16,
        show_corners=True,
        shadow=shadow_md(),
    )

    # ── 3. Seksi Galeri Foto (Grid interaktif -> Lightbox)
    galeri_section = _build_galeri_section(raw_galeri, valid_photos, item.kategori, lb, inner_w)

    # ── 4. Pembatas Tumpal
    divider = ft.Container(
        content=tumpal_divider(width=max(240, min(860, inner_w)), height=24),
        alignment=ft.Alignment.CENTER,
        margin=ft.Margin(left=0, top=28, right=0, bottom=28),
    )

    # ── 5. Seksi Konten Terkait (Kategori sama, mengecualikan item saat ini)
    terkait_section = _build_terkait_section(item, router)

    # ── 6. Tombol Kembali Bawah
    bottom_back = ft.Container(
        content=ft.FilledButton(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.ARROW_BACK_ROUNDED, color=WHITE, size=22),
                    ft.Text(
                        "Kembali ke Halaman Sebelumnya",
                        font_family="PlusJakartaSans",
                        size=18,
                        color=WHITE,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
                spacing=10,
                tight=True,
            ),
            on_click=lambda _: router.go_back(),
            bgcolor=PRIMARY_TEAL,
            height=56,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.Padding(left=24, top=0, right=24, bottom=0),
            ),
        ),
        alignment=ft.Alignment.CENTER_LEFT,
    )

    body = ft.Container(
        content=ft.Column(
            [
                ft.Container(height=32),
                story_card,
                ft.Container(height=28),
                galeri_section,
                divider,
                terkait_section,
                ft.Container(height=28),
                bottom_back,
                ft.Container(height=48),
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        padding=ft.Padding(left=_PAD_X, top=0, right=_PAD_X, bottom=0),
        bgcolor=BG_CREAM,
    )

    return ft.Column(
        [hero, hero_tumpal_strip, body],
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )


def _build_galeri_section(
    raw_paths: list[str],
    valid_paths: list[str],
    kategori: str,
    lb: Lightbox,
    inner_w: int,
) -> ft.Control:
    """Bangun seksi Galeri Foto (menangani baik galeri berisi foto maupun kondisi galeri kosong)."""
    display_paths = valid_paths
    header = ft.Row(
        [
            ft.Column(
                [
                    ft.Container(width=44, height=4, bgcolor=ACCENT_GOLD, border_radius=2),
                    ft.Text(
                        "Galeri Foto Dokumentasi",
                        font_family="PlayfairDisplay",
                        size=28,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_PRIMARY,
                    ),
                    ft.Text(
                        "Ketuk salah satu foto untuk membuka tampilan penuh (Lightbox) dengan navigasi panah atau geser.",
                        font_family="PlusJakartaSans",
                        size=17,
                        color=TEXT_SECONDARY,
                    ),
                ],
                spacing=6,
                expand=True,
            ),
            TumpalBadge(f"{len(display_paths)} FOTO", variant="gold", size=14),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    if not display_paths:
        empty_box = ft.Container(
            bgcolor=SURFACE_IVORY,
            border=ft.Border.all(1.5, BORDER_SUBTLE),
            border_radius=14,
            padding=ft.Padding(left=28, top=28, right=28, bottom=28),
            content=ft.Row(
                [
                    ft.Container(
                        width=64,
                        height=64,
                        border_radius=12,
                        bgcolor=PRIMARY_TEAL,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.PHOTO_LIBRARY_OUTLINED, color=ACCENT_GOLD, size=32),
                    ),
                    ft.Column(
                        [
                            ft.Text(
                                "Galeri Foto Tambahan Belum Tersedia",
                                font_family="PlayfairDisplay",
                                size=22,
                                weight=ft.FontWeight.BOLD,
                                color=TEXT_PRIMARY,
                            ),
                            ft.Text(
                                "Foto dokumentasi untuk konten ini dapat ditambahkan kapan saja melalui Panel Admin.",
                                font_family="PlusJakartaSans",
                                size=17,
                                color=TEXT_SECONDARY,
                            ),
                        ],
                        spacing=4,
                        expand=True,
                    ),
                ],
                spacing=18,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
        return ft.Column(
            [header, ft.Container(height=16), empty_box],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    # Susun grid foto proporsional
    cols = 4 if inner_w >= 1100 else (3 if inner_w >= 800 else 2)
    thumb_cards: list[ft.Control] = []
    for i, p in enumerate(display_paths):
        card = ft.GestureDetector(
            content=ft.Container(
                height=210,
                border_radius=12,
                bgcolor=PRIMARY_TEAL,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                border=ft.Border.all(1.5, with_alpha(ACCENT_GOLD, "70")),
                shadow=shadow_sm(),
                content=ft.Stack(
                    [
                        ft.Image(
                            src=get_image_src(p, kategori, max_side=800),
                            fit=ft.BoxFit.COVER,
                            error_content=build_tumpal_fallback(kategori),
                            left=0,
                            top=0,
                            right=0,
                            bottom=0,
                        ),
                        ft.Container(
                            right=10,
                            bottom=10,
                            bgcolor=with_alpha(PRIMARY_TEAL, "D8"),
                            border=ft.Border.all(1, ACCENT_GOLD),
                            border_radius=8,
                            padding=ft.Padding(left=10, top=5, right=10, bottom=5),
                            content=ft.Row(
                                [
                                    ft.Icon(ft.Icons.ZOOM_OUT_MAP_ROUNDED, color=ACCENT_GOLD, size=16),
                                    ft.Text(
                                        f"Foto {i + 1}",
                                        font_family="PlusJakartaSans",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color=WHITE,
                                    ),
                                ],
                                spacing=6,
                                tight=True,
                            ),
                        ),
                    ]
                ),
            ),
            on_tap=lambda _, ii=i: lb.open(display_paths, ii, kategori),
            mouse_cursor=ft.MouseCursor.CLICK,
            expand=1,
        )
        thumb_cards.append(card)

    rows: list[ft.Control] = []
    for r_start in range(0, len(thumb_cards), cols):
        chunk = list(thumb_cards[r_start : r_start + cols])
        while len(chunk) < cols:
            chunk.append(ft.Container(expand=1))
        rows.append(ft.Row(chunk, spacing=14))

    return ft.Column(
        [header, ft.Container(height=16), ft.Column(rows, spacing=14)],
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )


def _build_terkait_section(item, router) -> ft.Control:
    """Bangun seksi Konten Terkait (kategori sama, mengecualikan item aktif) memakai PhotoCard."""
    terkait = [i for i in get_all_konten(item.kategori) if i.id != item.id][:4]
    kat_label = KATEGORI_LABEL.get(item.kategori, item.kategori)

    header = ft.Column(
        [
            ft.Container(width=44, height=4, bgcolor=ACCENT_GOLD, border_radius=2),
            ft.Text(
                f"Konten Terkait dalam {kat_label}",
                font_family="PlayfairDisplay",
                size=28,
                weight=ft.FontWeight.BOLD,
                color=TEXT_PRIMARY,
            ),
            ft.Text(
                f"Jelajahi warisan budaya lainnya pada kategori {kat_label}",
                font_family="PlusJakartaSans",
                size=17,
                color=TEXT_SECONDARY,
            ),
        ],
        spacing=6,
    )

    if not terkait:
        return ft.Column(
            [
                header,
                ft.Container(height=14),
                ft.Container(
                    bgcolor=SURFACE_IVORY,
                    border=ft.Border.all(1, BORDER_SUBTLE),
                    border_radius=12,
                    padding=24,
                    content=ft.Text(
                        f"Belum ada konten lain pada kategori {kat_label}.",
                        font_family="PlusJakartaSans",
                        size=17,
                        color=TEXT_SECONDARY,
                    ),
                ),
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    cards = [
        PhotoCard(
            title=t.judul,
            kategori=t.kategori,
            image_path=t.gambar,
            on_click=lambda _, ti=t: router.go_detail(ti),
            height=250,
            expand=1,
            subtitle=(t.deskripsi or ""),
        )
        for t in terkait
    ]

    return ft.Column(
        [
            header,
            ft.Container(height=16),
            ft.Row(cards, spacing=14),
        ],
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
