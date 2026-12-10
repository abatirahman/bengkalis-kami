"""ui/components/hero_carousel.py – Framed photo split hero carousel dengan sabuk Tumpal."""
from __future__ import annotations
import logging
import threading
import flet as ft
from app.config import CAROUSEL_FADE_MS, CAROUSEL_INTERVAL_MS, KATEGORI_LABEL
from services.image_service import (
    HeroImage,
    build_tumpal_fallback,
    compute_hero_frame_size,
    get_or_build_blurred_backdrop,
    resolve_hero_image,
)
from ui.components.tumpal import CornerOrnament, tumpal_hero_border
from ui.theme.colors import (
    ACCENT_GOLD,
    PRIMARY_TEAL_DK,
    TEXT_ON_DARK,
    TEXT_ON_GOLD,
    WHITE,
    with_alpha,
)
from ui.theme.effects import shadow_lg

log = logging.getLogger("bengkalis")

# Design tokens
_BTN = 58                            # diameter tombol panah (>= 56px touch target)
_EDGE = 20                           # jarak tombol panah dari tepi kiri/kanan
_CONTENT_PAD_X = _BTN + _EDGE * 2 + 12  # 110px -> teks & bingkai tidak menyentuh panah
_SPLIT_GAP = 32                      # jarak kolom kiri (teks) dan kanan (foto)
_BORDER_H = 26                       # tinggi sabuk tumpal di bawah hero
_STACK_BREAKPOINT = 1000             # di bawah ~1000px susun vertikal (foto atas, teks bawah)
_FRAME_RADIUS = 20                   # radius xl untuk bingkai foto
_FRAME_BORDER_W = 2.5                # tebal border emas bingkai foto


def _word_safe_subtitle(text: str, max_chars: int = 220) -> str:
    """Ambil paragraf pembuka dan potong hanya pada batas spasi antar-kata."""
    paragraphs = [p.strip() for p in (text or "").split("\n\n") if p.strip()]
    first = " ".join((paragraphs[0] if paragraphs else (text or "")).split())
    if len(first) <= max_chars:
        return first
    cut = first[:max_chars].rsplit(" ", 1)[0]
    return (cut or first[:max_chars]).rstrip(".,;:-") + "..."


class HeroCarousel(ft.Column):
    """Framed photo split hero carousel dengan backdrop blur dan bingkai CONTAIN rasio asli."""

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
        self._win_width = max(640, int(win_width))
        self._stacked = self._win_width < _STACK_BREAKPOINT
        self._stage_h = max(400, int(height) - _BORDER_H)
        self._timer: threading.Timer | None = None
        self._alive = False
        self._hovered = False

        # ── Layer 1: backdrop foto blur + gelap (COVER)
        self._bg_switcher = ft.AnimatedSwitcher(
            content=self._make_backdrop(0),
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=CAROUSEL_FADE_MS,
            reverse_duration=CAROUSEL_FADE_MS,
            switch_in_curve=ft.AnimationCurve.EASE_OUT,
            switch_out_curve=ft.AnimationCurve.EASE_IN,
            left=0,
            top=0,
            right=0,
            bottom=0,
        )

        # ── Layer 2: gradient overlay teal agar teks kiri selalu terbaca
        if self._stacked:
            grad = ft.LinearGradient(
                begin=ft.Alignment.TOP_CENTER,
                end=ft.Alignment.BOTTOM_CENTER,
                colors=[
                    with_alpha(PRIMARY_TEAL_DK, "55"),
                    with_alpha(PRIMARY_TEAL_DK, "CC"),
                    with_alpha(PRIMARY_TEAL_DK, "EE"),
                ],
                stops=[0.0, 0.5, 1.0],
            )
        else:
            grad = ft.LinearGradient(
                begin=ft.Alignment.CENTER_LEFT,
                end=ft.Alignment.CENTER_RIGHT,
                colors=[
                    with_alpha(PRIMARY_TEAL_DK, "D8"),
                    with_alpha(PRIMARY_TEAL_DK, "99"),
                    with_alpha(PRIMARY_TEAL_DK, "4D"),
                ],
                stops=[0.0, 0.48, 1.0],
            )

        overlay = ft.Container(
            left=0,
            top=0,
            right=0,
            bottom=0,
            gradient=grad,
        )

        # ── Layer 3: konten split (teks kiri, bingkai foto kanan) atau vertikal (<1000px)
        title_size = 50 if self._win_width >= 2400 else (42 if self._win_width >= 1600 else 34)
        sub_size = 22 if self._win_width >= 1600 else 20

        self._badge_txt = ft.Text(
            "",
            font_family="PlusJakartaSans",
            size=14,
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
            size=title_size,
            weight=ft.FontWeight.BOLD,
            color=WHITE,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self._subtitle = ft.Text(
            "",
            font_family="PlusJakartaSans",
            size=sub_size,
            color=with_alpha(TEXT_ON_DARK, "F2"),
            style=ft.TextStyle(height=1.4),
            max_lines=3,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self._jelajahi = ft.FilledButton(
            content=ft.Row(
                [
                    ft.Text(
                        "Jelajahi Warisan",
                        font_family="PlusJakartaSans",
                        size=17,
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
            height=54,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=ft.Padding(left=24, top=0, right=24, bottom=0),
            ),
        )
        self._dots_row = ft.Row(spacing=8, tight=True)

        text_col = ft.Column(
            [
                self._badge,
                self._title,
                self._subtitle,
                ft.Container(height=4),
                ft.Row(
                    [
                        self._jelajahi,
                        ft.Container(width=14),
                        self._dots_row,
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    wrap=True,
                    spacing=8,
                    run_spacing=8,
                ),
            ],
            spacing=10,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.START,
            alignment=ft.MainAxisAlignment.CENTER,
        )

        self._frame_switcher = ft.AnimatedSwitcher(
            content=self._make_frame(0),
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=CAROUSEL_FADE_MS,
            reverse_duration=CAROUSEL_FADE_MS,
            switch_in_curve=ft.AnimationCurve.EASE_OUT,
            switch_out_curve=ft.AnimationCurve.EASE_IN,
        )

        frame_holder = ft.Container(
            content=self._frame_switcher,
            alignment=ft.Alignment.CENTER,
        )

        if self._stacked:
            split_body: ft.Control = ft.Column(
                [
                    ft.Container(content=frame_holder, alignment=ft.Alignment.CENTER),
                    text_col,
                ],
                spacing=18,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        else:
            split_body = ft.Row(
                [
                    ft.Container(
                        content=text_col,
                        expand=45,
                        alignment=ft.Alignment.CENTER_LEFT,
                    ),
                    ft.Container(
                        content=frame_holder,
                        expand=55,
                        alignment=ft.Alignment.CENTER,
                    ),
                ],
                spacing=_SPLIT_GAP,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )

        content_layer = ft.Container(
            content=split_body,
            left=0,
            top=0,
            right=0,
            bottom=0,
            padding=ft.Padding(
                left=_CONTENT_PAD_X,
                top=22,
                right=_CONTENT_PAD_X,
                bottom=22,
            ),
            alignment=ft.Alignment.CENTER,
        )

        # ── Layer 4: tombol panah kiri/kanan (vertically centered, >=56px touch target)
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
                self._bg_switcher,
                overlay,
                content_layer,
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
            bgcolor=PRIMARY_TEAL_DK,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            on_hover=self._on_hover_pause,
        )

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
            icon_size=34,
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

    def _get_hero(self, idx: int) -> tuple[object | None, str, HeroImage]:
        item = self._items[idx] if idx < len(self._items) else None
        kat = getattr(item, "kategori", "default") if item else "default"
        hero = (
            self._hero_images[idx]
            if idx < len(self._hero_images) and self._hero_images[idx] is not None
            else resolve_hero_image(item, allow_main_fallback=True)
        )
        return item, kat, hero

    def _make_backdrop(self, idx: int) -> ft.Control:
        item, kat, hero = self._get_hero(idx)
        src = hero.src
        backdrop_src = hero.backdrop_src
        if not backdrop_src and hero.mode != "placeholder":
            backdrop_src = get_or_build_blurred_backdrop(
                hero.path, content_id=getattr(item, "id", None) if item else None
            )

        if backdrop_src:
            bg: ft.Control = ft.Image(
                src=backdrop_src,
                fit=ft.BoxFit.COVER,
                width=float("inf"),
                height=self._stage_h,
                error_content=build_tumpal_fallback(kat),
                gapless_playback=True,
            )
        else:
            bg = ft.Stack(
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
                        bgcolor=with_alpha(PRIMARY_TEAL_DK, "8C"),
                        left=0,
                        top=0,
                        right=0,
                        bottom=0,
                    ),
                ],
                width=float("inf"),
                height=self._stage_h,
            )

        return ft.Container(
            key=f"hero-bg-{idx}-{getattr(item, 'id', id(item))}-{hero.mtime}",
            width=float("inf"),
            height=self._stage_h,
            bgcolor=PRIMARY_TEAL_DK,
            content=bg,
        )

    def _frame_bounds(self) -> tuple[float, float]:
        inner_w = max(240, self._win_width - 2 * _CONTENT_PAD_X)
        if self._stacked:
            return inner_w, max(180, self._stage_h * 0.44)
        right_w = max(240, (inner_w - _SPLIT_GAP) * 0.55)
        max_h = max(200, self._stage_h * 0.75)
        return right_w, max_h

    def _make_frame(self, idx: int) -> ft.Control:
        item, kat, hero = self._get_hero(idx)
        avail_w, avail_h = self._frame_bounds()
        fw, fh = compute_hero_frame_size(
            hero.width,
            hero.height,
            avail_w=avail_w,
            avail_h=avail_h,
            max_upscale=1.5,
        )

        photo = ft.Image(
            src=hero.src,
            fit=ft.BoxFit.CONTAIN,
            width=fw,
            height=fh,
            error_content=build_tumpal_fallback(kat),
            gapless_playback=True,
        )

        orn_size = 20 if min(fw, fh) < 280 else 26
        framed_stack = ft.Stack(
            [
                photo,
                CornerOrnament(size=orn_size, corner="top_left", left=6, top=6, opacity=0.85),
                CornerOrnament(size=orn_size, corner="bottom_right", right=6, bottom=6, opacity=0.85),
            ],
            width=fw,
            height=fh,
        )

        return ft.Container(
            key=f"hero-fg-{idx}-{getattr(item, 'id', id(item))}-{hero.mtime}",
            content=framed_stack,
            width=fw,
            height=fh,
            border_radius=_FRAME_RADIUS,
            border=ft.Border.all(_FRAME_BORDER_W, ACCENT_GOLD),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            shadow=shadow_lg(),
            bgcolor=PRIMARY_TEAL_DK,
        )

    def _apply_texts(self) -> None:
        if not self._items or self._items[self._idx] is None:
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
        self._subtitle.value = _word_safe_subtitle(item.deskripsi or "", max_chars=220)
        self._jelajahi.visible = True
        self._dots_row.controls = [
            ft.Container(
                width=28 if i == self._idx else 10,
                height=10,
                border_radius=5,
                bgcolor=ACCENT_GOLD if i == self._idx else with_alpha(WHITE, "70"),
                animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
                on_click=lambda _, target=i: self._go(target),
            )
            for i in range(len(self._items))
        ]

    # ── Lifecycle
    def did_mount(self):
        self._alive = True
        if len(self._items) > 1 and self._timer is None and not self._hovered:
            self._schedule()

    def will_unmount(self):
        self._alive = False
        self._cancel()

    # ── Navigasi & Pause
    def _on_hover_pause(self, e):
        is_hover = str(getattr(e, "data", "")).lower() == "true"
        self._hovered = is_hover
        if is_hover:
            self._cancel()
        elif self._alive and len(self._items) > 1:
            self._schedule()

    def _on_touch_pause(self, _=None):
        """Reset timer auto-advance saat pengguna menyentuh area carousel."""
        if self._alive and len(self._items) > 1 and not self._hovered:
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
        self._bg_switcher.content = self._make_backdrop(idx)
        self._frame_switcher.content = self._make_frame(idx)
        self._apply_texts()
        try:
            self.update()
        except RuntimeError:
            return
        if self._alive and len(self._items) > 1 and not self._hovered:
            self._schedule()

    def _on_tap(self, _=None):
        self._open_current()

    def _on_btn(self, _=None):
        self._open_current()

    def _open_current(self):
        if self._on_click and self._items and self._items[self._idx] is not None:
            self._on_click(self._items[self._idx])

    # ── Auto-slide
    def _schedule(self):
        self._cancel()
        t = threading.Timer(CAROUSEL_INTERVAL_MS / 1000, self._auto_next)
        t.daemon = True
        t.start()
        self._timer = t

    def _auto_next(self):
        if not self._alive or not self._items or self._hovered:
            return
        try:
            self._go((self._idx + 1) % len(self._items))
        except Exception:
            log.exception("Auto-slide hero gagal")

    def _cancel(self):
        if self._timer:
            self._timer.cancel()
        self._timer = None
