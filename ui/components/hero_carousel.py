"""ui/components/hero_carousel.py – Hero carousel full-width."""
from __future__ import annotations
import threading
import flet as ft
from app.config import CAROUSEL_INTERVAL_MS, CAROUSEL_FADE_MS
from ui.theme.colors import WHITE, ACCENT_GOLD, PRIMARY_TEAL
from ui.theme.effects import grad_hero, anim, ANIM_SLOW
from ui.components.tumpal import TumpalBadge, CornerOrnament
from services.image_service import get_image_src


class HeroCarousel(ft.Container):
    """
    Hero carousel full-width dengan foto latar, gradient overlay, fade otomatis.
    Tinggi ditetapkan via parameter height; lebar mengikuti parent (STRETCH).
    """

    def __init__(self, items: list, on_item_click=None, height: int = 520):
        self._items        = items
        self._on_click     = on_item_click
        self._idx          = 0
        self._paused       = False
        self._timer: threading.Timer | None = None
        self._height       = height

        # ── Layer gambar (ganti src untuk fade)
        self._img = ft.Image(
            src="",
            fit=ft.BoxFit.COVER,
            left=0, right=0, top=0, bottom=0,
            error_content=ft.Container(
                bgcolor=PRIMARY_TEAL,
                left=0, right=0, top=0, bottom=0,
            ),
        )

        # ── Overlay gradient gelap
        overlay = ft.Container(
            left=0, right=0, top=0, bottom=0,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_CENTER,
                end=ft.Alignment.BOTTOM_CENTER,
                colors=["#0F3D3E00", "#0F3D3Edd", "#0F3D3Eff"],
            ),
        )

        # ── Badge & teks
        self._badge_txt = ft.Text(
            "", font_family="PlusJakartaSans",
            size=13, weight=ft.FontWeight.W_700,
            color="#14201F",
        )
        self._badge = ft.Container(
            content=self._badge_txt,
            bgcolor=ACCENT_GOLD,
            border_radius=4,
            padding=ft.Padding(left=12, top=6, right=12, bottom=6),
        )

        self._title = ft.Text(
            "", font_family="PlayfairDisplay",
            size=46, weight=ft.FontWeight.BOLD,
            color=WHITE, max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self._subtitle = ft.Text(
            "", font_family="PlusJakartaSans",
            size=18, color="#F7F1E3CC",
            max_lines=2, overflow=ft.TextOverflow.ELLIPSIS,
        )

        self._jelajahi = ft.FilledButton(
            "Jelajahi",
            on_click=self._on_btn,
            bgcolor=ACCENT_GOLD,
            color="#14201F",
            height=52,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=10),
            ),
        )

        # ── Dots
        self._dots_row = ft.Row(spacing=8)

        # ── Area teks kiri bawah
        text_area = ft.Container(
            content=ft.Column([
                self._badge,
                ft.Container(height=10),
                self._title,
                ft.Container(height=6),
                self._subtitle,
                ft.Container(height=20),
                self._jelajahi,
                ft.Container(height=14),
                self._dots_row,
            ], spacing=0, tight=True),
            padding=ft.Padding(left=56, top=0, right=200, bottom=48),
            alignment=ft.Alignment.BOTTOM_LEFT,
            expand=True,
        )

        # ── Tombol prev/next (kiri/kanan tengah vertikal)
        btn_style = ft.ButtonStyle(
            bgcolor="#00000040",
            overlay_color="#FFFFFF18",
        )
        prev_btn = ft.IconButton(
            icon=ft.Icons.CHEVRON_LEFT_ROUNDED,
            icon_size=36, icon_color=WHITE,
            bgcolor="#00000040",
            on_click=self._prev,
            width=52, height=52,
        )
        next_btn = ft.IconButton(
            icon=ft.Icons.CHEVRON_RIGHT_ROUNDED,
            icon_size=36, icon_color=WHITE,
            bgcolor="#00000040",
            on_click=self._next,
            width=52, height=52,
        )

        nav_left = ft.Container(
            content=prev_btn,
            alignment=ft.Alignment.CENTER_LEFT,
            padding=ft.Padding(left=12, top=0, right=0, bottom=0),
            expand=True,
        )
        nav_right = ft.Container(
            content=next_btn,
            alignment=ft.Alignment.CENTER_RIGHT,
            padding=ft.Padding(left=0, top=0, right=12, bottom=0),
            expand=True,
        )

        text_area.left = 0
        text_area.right = 0
        text_area.top = 0
        text_area.bottom = 0
        nav_left.left = 0
        nav_left.top = 0
        nav_left.bottom = 0
        nav_right.right = 0
        nav_right.top = 0
        nav_right.bottom = 0

        # ── Stack semua layer (Z order: foto → overlay → teks → nav)
        stack = ft.Stack([
            # Layer 1: foto full-bleed
            self._img,
            # Layer 2: gradient overlay
            overlay,
            # Layer 3: teks kiri bawah
            text_area,
            # Layer 4: tombol nav kiri & kanan
            nav_left,
            nav_right,
        ], expand=True)

        gd = ft.GestureDetector(
            content=stack,
            on_tap=self._on_tap,
            expand=True,
        )

        super().__init__(
            content=gd,
            height=height,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )

    def did_mount(self):
        if self._items:
            self._show(0)
            self._schedule()

    def will_unmount(self):
        self._cancel()

    # ── Navigation
    def _prev(self, _=None):
        self._paused = True
        n = len(self._items)
        if n:
            self._navigate((self._idx - 1) % n)

    def _next(self, _=None):
        self._paused = True
        n = len(self._items)
        if n:
            self._navigate((self._idx + 1) % n)

    def _navigate(self, idx: int):
        self._cancel()
        self._show(idx)
        self._schedule()

    def _on_tap(self, _=None):
        self._paused = True
        if self._on_click and self._items:
            self._on_click(self._items[self._idx])

    def _on_btn(self, _=None):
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
        if not self._paused:
            n = len(self._items)
            if n:
                self._navigate((self._idx + 1) % n)
        self._paused = False

    def _cancel(self):
        if self._timer:
            self._timer.cancel()
        self._timer = None

    # ── Render
    def _show(self, idx: int):
        if not self._items:
            return
        self._idx = idx
        item = self._items[idx]

        # Gambar
        src = get_image_src(getattr(item, "gambar", ""), item.kategori)
        self._img.src = src

        # Teks
        kat = item.kategori.replace("_", " ").upper()
        self._badge_txt.value = kat
        self._title.value = item.judul
        self._subtitle.value = (item.deskripsi or "")[:100]

        # Dots
        n = len(self._items)
        self._dots_row.controls.clear()
        for i in range(n):
            dot = ft.Container(
                width=24 if i == idx else 8,
                height=8,
                bgcolor=ACCENT_GOLD if i == idx else "#FFFFFF60",
                border_radius=4,
                animate=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
            )
            self._dots_row.controls.append(dot)

        if self.page:
            self.page.update()
