"""ui/components/lightbox.py – Lightbox/zoom viewer untuk galeri foto."""
from __future__ import annotations
import flet as ft
from ui.theme.colors import PRIMARY_TEAL_DK, ACCENT_GOLD, WHITE
from services.image_service import get_image_src


class Lightbox:
    """
    Lightbox overlay: tampilkan foto fullscreen dengan navigasi prev/next.
    Tutup dengan klik di luar / tombol X / Escape.
    """

    def __init__(self, page: ft.Page):
        self.page   = page
        self._paths: list[str] = []
        self._idx   = 0
        self._overlay: ft.Container | None = None

    def open(self, paths: list[str], start_idx: int = 0,
             kategori: str = "default") -> None:
        self._paths    = paths
        self._idx      = start_idx
        self._kategori = kategori
        self._show()

    def _show(self) -> None:
        # Tutup yang lama dulu
        self.close()

        idx = self._idx
        n   = len(self._paths)
        src = get_image_src(self._paths[idx], self._kategori)

        # ── Gambar utama
        self._img = ft.Image(
            src=src,
            fit=ft.BoxFit.CONTAIN,
            expand=True,
            border_radius=4,
        )

        # ── Counter
        counter = ft.Text(
            f"{idx + 1} / {n}",
            font_family="PlusJakartaSans",
            size=16, color=WHITE,
        )

        # ── Tombol navigasi
        def go_prev(_):
            self._idx = (self._idx - 1) % n
            self._show()

        def go_next(_):
            self._idx = (self._idx + 1) % n
            self._show()

        btn_style = ft.ButtonStyle(
            bgcolor="#FFFFFF20",
            shape=ft.CircleBorder(),
            overlay_color="#FFFFFF18",
        )
        prev_btn = ft.IconButton(
            ft.Icons.CHEVRON_LEFT_ROUNDED,
            icon_size=36, icon_color=WHITE,
            on_click=go_prev, style=btn_style,
            width=60, height=60,
            visible=n > 1,
        )
        next_btn = ft.IconButton(
            ft.Icons.CHEVRON_RIGHT_ROUNDED,
            icon_size=36, icon_color=WHITE,
            on_click=go_next, style=btn_style,
            width=60, height=60,
            visible=n > 1,
        )
        close_btn = ft.IconButton(
            ft.Icons.CLOSE_ROUNDED,
            icon_size=28, icon_color=WHITE,
            on_click=lambda _: self.close(),
            style=ft.ButtonStyle(
                bgcolor="#FFFFFF20",
                shape=ft.CircleBorder(),
            ),
            width=48, height=48,
        )

        # ── Thumbnail strip (bila > 1 foto)
        thumb_strip = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO,
                              visible=n > 1)
        for i, p in enumerate(self._paths):
            ts = get_image_src(p, self._kategori)
            is_active = (i == idx)
            thumb = ft.GestureDetector(
                content=ft.Container(
                    content=ft.Image(src=ts, fit=ft.BoxFit.COVER, expand=True),
                    width=72, height=52,
                    border_radius=6,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    border=ft.Border.all(2, ACCENT_GOLD if is_active else "#FFFFFF30"),
                ),
                on_tap=lambda _, ii=i: (setattr(self, "_idx", ii), self._show()),
                mouse_cursor=ft.MouseCursor.CLICK,
            )
            thumb_strip.controls.append(thumb)

        # ── Layout lightbox
        inner = ft.Container(
            content=ft.Column([
                # Top bar
                ft.Row([
                    ft.Text("Galeri Foto",
                        font_family="PlayfairDisplay",
                        size=18, color=WHITE,
                        weight=ft.FontWeight.BOLD),
                    counter,
                    close_btn,
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
                # Gambar + navigasi
                ft.Stack([
                    ft.Container(content=self._img, expand=True),
                    ft.Container(
                        content=prev_btn,
                        alignment=ft.Alignment.CENTER_LEFT,
                        padding=ft.Padding(left=8),
                    ),
                    ft.Container(
                        content=next_btn,
                        alignment=ft.Alignment.CENTER_RIGHT,
                        padding=ft.Padding(right=8),
                    ),
                ], expand=True),
                # Thumbnails
                thumb_strip,
            ], spacing=12, expand=True),
            bgcolor=PRIMARY_TEAL_DK,
            border_radius=16,
            padding=20,
            width=min(self.page.width * 0.9, 1100),
            height=min(self.page.height * 0.88, 720),
        )

        # ── Background gelap (klik untuk tutup)
        self._overlay = ft.Container(
            content=ft.Stack([
                ft.GestureDetector(
                    content=ft.Container(
                        bgcolor="#0A2526E8",
                        expand=True,
                    ),
                    on_tap=lambda _: self.close(),
                    expand=True,
                ),
                ft.Container(
                    content=inner,
                    alignment=ft.Alignment.CENTER,
                    expand=True,
                ),
            ]),
            expand=True,
        )
        self.page.overlay.append(self._overlay)
        self.page.update()

    def close(self) -> None:
        if self._overlay:
            try:
                self.page.overlay.remove(self._overlay)
                self.page.update()
            except Exception:
                pass
            self._overlay = None
