"""ui/components/hero_carousel.py – Hero carousel full-width dengan sabuk Tumpal.

Perbaikan TASK 2, 3, & 5:
- Gambar mengisi penuh seluruh bidang hero (100% lebar & tinggi) termasuk saat memakai
  placeholder Tumpal sehingga sisi kanan tidak pernah kosong.
- Subtitle membungkus pada batas kata (max_lines=3, ellipsis, tidak pernah memotong tengah kata)
  dengan ukuran >= 20px (21px) dan badge >= 14px bold (15px bold).
- Padding kiri teks (_TEXT_LEFT = 112px) menjaga jarak aman dari tombol panah kiri
  (_BTN = 58px >= 56px touch target, _EDGE = 24px).
- Sabuk ornamen Tumpal / Pucuk Rebung tegas dan utuh di bagian bawah hero.
"""
from __future__ import annotations
import threading
import flet as ft
from app.config import CAROUSEL_FADE_MS, CAROUSEL_INTERVAL_MS, KATEGORI_LABEL
from services.image_service import (
    HeroImage,
    build_tumpal_fallback,
    get_or_build_blurred_backdrop,
    resolve_hero_image,
)
from ui.components.tumpal import CornerOrnament, tumpal_hero_border
from ui.theme.colors import (
    ACCENT_GOLD,
    PRIMARY_TEAL,
    PRIMARY_TEAL_DK,
    TEXT_ON_DARK,
    TEXT_ON_GOLD,
    WHITE,
    with_alpha,
)

_BTN = 58                           # diameter tombol panah (>= 56px touch target)
_EDGE = 24                          # jarak tombol panah dari tepi kiri/kanan
_TEXT_LEFT = _BTN + _EDGE * 2 + 12  # 118px -> teks tidak pernah menyentuh panah kiri
_TEXT_RIGHT = _BTN + _EDGE * 2 + 36 # ruang aman di sisi kanan
_TEXT_BOTTOM = 36
_BORDER_H = 26                      # tinggi sabuk tumpal di bawah hero


def _word_safe_subtitle(text: str, max_chars: int = 240) -> str:
    """Ambil paragraf pembuka dan potong hanya pada batas spasi antar-kata."""
    paragraphs = [p.strip() for p in (text or "").split("\n\n") if p.strip()]
    first = " ".join((paragraphs[0] if paragraphs else (text or "")).split())
    if len(first) <= max_chars:
        return first
    cut = first[:max_chars].rsplit(" ", 1)[0]
    return (cut or first[:max_chars]).rstrip(".,;:-") + "..."


class HeroCarousel(ft.Column):
    """Hero carousel full-width dengan fade otomatis dan sabuk Tumpal jelas di bawahnya."""

    def __init__(
        self,
        items: list,
        on_item_click=None,
        height: int = 520,
        win_width: int = 1280,
        hero_images: list[HeroImage] | None = None,
    ):
        self._items = list(items or [])
        self._hero_images = (
            list(hero_images)
            if hero_images is not None
            else [resolve_hero_image(it, allow_main_fallback=True) for it in self._items]
        )
        self._on_click = on_item_click
        self._idx = 0
        self._win_width = max(960, int(win_width))
        self._stage_h = max(400, int(height) - _BORDER_H)
        self._timer: threading.Timer | None = None
        self._alive = False

        # ── Layer 1: foto full-width (di dalam Container berukuran penuh agar placeholder
        # selalu mengisi seluruh bidang kiri hingga kanan)
        self._switcher = ft.AnimatedSwitcher(
            content=self._make_image(0),
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=CAROUSEL_FADE_MS,
            reverse_duration=CAROUSEL_FADE_MS,
            left=0,
            top=0,
            right=0,
            bottom=0,
        )

        # ── Layer 2: gradient overlay gelap berimbang
        overlay = ft.Container(
            left=0,
            top=0,
            right=0,
            bottom=0,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_CENTER,
                end=ft.Alignment.BOTTOM_CENTER,
                colors=[
                    with_alpha(PRIMARY_TEAL_DK, "30"),
                    with_alpha(PRIMARY_TEAL_DK, "80"),
                    with_alpha(PRIMARY_TEAL_DK, "F2"),
                ],
                stops=[0.0, 0.48, 1.0],
            ),
        )

        # ── Layer 3: ornamen sudut & lencana identitas daerah di kanan atas (menyeimbangkan komposisi)
        region_crest = ft.Container(
            right=_TEXT_LEFT,
            top=28,
            bgcolor=with_alpha(PRIMARY_TEAL_DK, "BF"),
            border=ft.Border.all(1.5, with_alpha(ACCENT_GOLD, "AA")),
            border_radius=10,
            padding=ft.Padding(left=16, top=10, right=16, bottom=10),
            content=ft.Row(
                [
                    ft.Container(width=8, height=8, bgcolor=ACCENT_GOLD, border_radius=4),
                    ft.Text(
                        "GALERI BUDAYA DIGITAL  •  KABUPATEN BENGKALIS",
                        font_family="PlusJakartaSans",
                        size=13,
                        weight=ft.FontWeight.BOLD,
                        color=ACCENT_GOLD,
                    ),
                ],
                spacing=10,
                tight=True,
            ),
        )

        # ── Layer 4: blok teks utama (kiri-bawah, dengan _TEXT_LEFT >= 118px)
        self._badge_txt = ft.Text(
            "",
            font_family="PlusJakartaSans",
            size=15,
            weight=ft.FontWeight.BOLD,
            color=TEXT_ON_GOLD,
        )
        self._badge = ft.Container(
            content=self._badge_txt,
            bgcolor=ACCENT_GOLD,
            border_radius=6,
            padding=ft.Padding(left=14, top=6, right=14, bottom=6),
        )
        self._title = ft.Text(
            "",
            font_family="PlayfairDisplay",
            size=44,
            weight=ft.FontWeight.BOLD,
            color=WHITE,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self._subtitle = ft.Text(
            "",
            font_family="PlusJakartaSans",
            size=21,
            color=with_alpha(TEXT_ON_DARK, "F0"),
            style=ft.TextStyle(height=1.45),
            max_lines=3,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self._jelajahi = ft.FilledButton(
            content=ft.Row(
                [
                    ft.Text(
                        "Jelajahi Warisan",
                        font_family="PlusJakartaSans",
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_ON_GOLD,
                    ),
                    ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, color=TEXT_ON_GOLD, size=20),
                ],
                spacing=8,
                tight=True,
            ),
            on_click=self._on_btn,
            bgcolor=ACCENT_GOLD,
            height=56,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=ft.Padding(left=26, top=0, right=26, bottom=0),
            ),
        )
        self._dots_row = ft.Row(spacing=8, tight=True)

        text_block = ft.Column(
            [
                self._badge,
                self._title,
                self._subtitle,
                ft.Container(height=6),
                ft.Row(
                    [
                        self._jelajahi,
                        ft.Container(width=16),
                        self._dots_row,
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    tight=True,
                ),
            ],
            spacing=10,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.START,
            left=_TEXT_LEFT,
            right=_TEXT_RIGHT,
            bottom=_TEXT_BOTTOM,
        )

        # ── Layer 5: tombol panah kiri/kanan (vertically centered, touch target 58x58 >= 56px)
        arrow_top = max(0, (self._stage_h - _BTN) / 2)
        prev_btn = self._arrow_button(
            ft.Icons.CHEVRON_LEFT_ROUNDED,
            "Slide Sebelumnya",
            self._prev,
            left=_EDGE,
            top=arrow_top,
        )
        next_btn = self._arrow_button(
            ft.Icons.CHEVRON_RIGHT_ROUNDED,
            "Slide Berikutnya",
            self._next,
            right=_EDGE,
            top=arrow_top,
        )
        multi = len(self._items) > 1
        prev_btn.visible = multi
        next_btn.visible = multi

        stack = ft.Stack(
            [
                self._switcher,
                overlay,
                CornerOrnament(size=34, corner="top_left", left=20, top=18),
                CornerOrnament(size=34, corner="top_right", right=20, top=18),
                region_crest,
                text_block,
                prev_btn,
                next_btn,
            ],
            height=self._stage_h,
        )

        stage_container = ft.Container(
            content=ft.GestureDetector(
                content=stack,
                on_tap=self._on_tap,
                on_tap_down=self._on_touch_pause,
            ),
            height=self._stage_h,
            bgcolor=PRIMARY_TEAL,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )

        # Sabuk Tumpal / Pucuk Rebung yang jelas dan tidak terpotong di bawah hero
        tumpal_strip = tumpal_hero_border(width=self._win_width, height=_BORDER_H)

        super().__init__(
            controls=[stage_container, tumpal_strip],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self._apply_texts()

    @staticmethod
    def _arrow_button(icon, tooltip: str, handler, **pos) -> ft.IconButton:
        return ft.IconButton(
            icon=icon,
            icon_size=36,
            icon_color=ACCENT_GOLD,
            width=_BTN,
            height=_BTN,
            tooltip=tooltip,
            on_click=handler,
            style=ft.ButtonStyle(
                bgcolor=with_alpha(PRIMARY_TEAL_DK, "CC"),
                side=ft.BorderSide(1.5, ACCENT_GOLD),
                shape=ft.CircleBorder(),
                padding=0,
                overlay_color=with_alpha(ACCENT_GOLD, "30"),
            ),
            **pos,
        )

    def _make_image(self, idx: int) -> ft.Control:
        item = self._items[idx] if self._items else None
        kat = getattr(item, "kategori", "default")
        hero = (
            self._hero_images[idx]
            if idx < len(self._hero_images) and self._hero_images[idx] is not None
            else resolve_hero_image(item, allow_main_fallback=True)
        )
        src = hero.src

        if hero.mode == "blurred-backdrop":
            backdrop_src = hero.backdrop_src or get_or_build_blurred_backdrop(
                hero.path, content_id=getattr(item, "id", None)
            )
            if backdrop_src:
                bg_layer: ft.Control = ft.Image(
                    src=backdrop_src,
                    fit=ft.BoxFit.COVER,
                    left=0,
                    top=0,
                    right=0,
                    bottom=0,
                    error_content=build_tumpal_fallback(kat),
                    gapless_playback=True,
                )
            else:
                bg_layer = ft.Stack(
                    [
                        ft.Container(
                            content=ft.Image(
                                src=src,
                                fit=ft.BoxFit.COVER,
                                expand=True,
                                error_content=build_tumpal_fallback(kat),
                                gapless_playback=True,
                            ),
                            left=0,
                            top=0,
                            right=0,
                            bottom=0,
                            blur=ft.Blur(30, 30),
                        ),
                        ft.Container(
                            bgcolor=with_alpha("#000000", "66"),
                            left=0,
                            top=0,
                            right=0,
                            bottom=0,
                        ),
                    ],
                    left=0,
                    top=0,
                    right=0,
                    bottom=0,
                )

            # Hitung ukuran foreground CONTAIN tanpa upscale > 1.5x
            max_fg_w = min(self._win_width * 0.86, max(1, hero.width) * 1.5)
            max_fg_h = min(self._stage_h * 0.84, max(1, hero.height) * 1.5)
            scale = min(
                max_fg_w / max(1, hero.width),
                max_fg_h / max(1, hero.height),
            )
            fg_w = max(1, int(round(hero.width * scale)))
            fg_h = max(1, int(round(hero.height * scale)))

            fg_card = ft.Container(
                content=ft.Image(
                    src=src,
                    fit=ft.BoxFit.CONTAIN,
                    width=fg_w,
                    height=fg_h,
                    error_content=build_tumpal_fallback(kat),
                    gapless_playback=True,
                ),
                width=fg_w,
                height=fg_h,
                border_radius=16,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                shadow=ft.BoxShadow(
                    spread_radius=2,
                    blur_radius=24,
                    color=with_alpha("#000000", "88"),
                    offset=ft.Offset(0, 8),
                ),
            )
            fg_layer = ft.Container(
                content=fg_card,
                alignment=ft.Alignment.CENTER,
                left=0,
                top=0,
                right=0,
                bottom=0,
            )
            inner: ft.Control = ft.Stack(
                [bg_layer, fg_layer],
                width=float("inf"),
                height=self._stage_h,
            )
        elif hero.mode == "cover":
            inner = ft.Image(
                src=src,
                fit=ft.BoxFit.COVER,
                align=ft.Alignment(0.0, -0.4),
                width=float("inf"),
                height=self._stage_h,
                error_content=build_tumpal_fallback(kat),
                gapless_playback=True,
            )
        else:
            inner = ft.Image(
                src=src,
                fit=ft.BoxFit.COVER,
                width=float("inf"),
                height=self._stage_h,
                error_content=build_tumpal_fallback(kat),
                gapless_playback=True,
            )

        return ft.Container(
            key=f"hero-{idx}-{getattr(item, 'id', id(item))}-{hero.mtime}",
            width=float("inf"),
            height=self._stage_h,
            bgcolor=PRIMARY_TEAL,
            content=inner,
        )

    def _apply_texts(self) -> None:
        if not self._items:
            self._badge.visible = True
            self._badge_txt.value = "NEGERI JUNJUNGAN"
            self._title.value = "Bengkalis Kami"
            self._subtitle.value = (
                "Jelajahi kekayaan sejarah, kuliner, busana adat, kesenian, "
                "dan tradisi Melayu Kabupaten Bengkalis."
            )
            self._jelajahi.visible = False
            self._dots_row.controls = []
            return
        item = self._items[self._idx]
        self._badge.visible = True
        kat_lbl = KATEGORI_LABEL.get(item.kategori, item.kategori.replace("_", " "))
        self._badge_txt.value = kat_lbl.upper()
        self._title.value = item.judul
        self._subtitle.value = _word_safe_subtitle(item.deskripsi or "", max_chars=240)
        self._jelajahi.visible = True
        self._dots_row.controls = [
            ft.Container(
                width=30 if i == self._idx else 10,
                height=10,
                border_radius=5,
                bgcolor=ACCENT_GOLD if i == self._idx else with_alpha(WHITE, "70"),
                animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
            )
            for i in range(len(self._items))
        ]

    # ── Lifecycle
    def did_mount(self):
        self._alive = True
        if len(self._items) > 1 and self._timer is None:
            self._schedule()

    def will_unmount(self):
        self._alive = False
        self._cancel()

    # ── Navigasi
    def _on_touch_pause(self, _=None):
        """Reset timer auto-advance saat pengguna menyentuh area carousel."""
        if self._alive and len(self._items) > 1:
            self._schedule()
    def _prev(self, _=None):
        if self._items:
            self._go((self._idx - 1) % len(self._items))

    def _next(self, _=None):
        if self._items:
            self._go((self._idx + 1) % len(self._items))

    def _go(self, idx: int):
        self._cancel()
        self._idx = idx
        self._switcher.content = self._make_image(idx)
        self._apply_texts()
        try:
            self.update()
        except RuntimeError:
            return
        if self._alive:
            self._schedule()

    def _on_tap(self, _=None):
        self._open_current()

    def _on_btn(self, _=None):
        self._open_current()

    def _open_current(self):
        if self._on_click and self._items:
            self._on_click(self._items[self._idx])

    # ── Auto-slide
    def _schedule(self):
        self._cancel()
        t = threading.Timer(CAROUSEL_INTERVAL_MS / 1000, self._auto_next)
        t.daemon = True
        t.start()
        self._timer = t

    def _auto_next(self):
        if not self._alive or not self._items:
            return
        try:
            self._go((self._idx + 1) % len(self._items))
        except Exception:
            import logging

            logging.getLogger("bengkalis").exception("Auto-slide hero gagal")

    def _cancel(self):
        if self._timer:
            self._timer.cancel()
        self._timer = None
