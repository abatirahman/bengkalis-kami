"""ui/components/lightbox.py – Lightbox/zoom viewer untuk galeri foto (arrows + swipe)."""
from __future__ import annotations
import logging
import flet as ft
from services.image_service import build_tumpal_fallback, get_image_src
from ui.components.tumpal import CornerOrnament
from ui.theme.colors import ACCENT_GOLD, ACCENT_MAROON, PRIMARY_TEAL_DK, TEXT_ON_GOLD, WHITE, with_alpha

log = logging.getLogger("bengkalis")


class Lightbox:
    """Lightbox overlay: tampilkan foto besar dengan navigasi panah, swipe, & tombol tutup."""

    def __init__(self, page: ft.Page):
        self.page = page
        self._paths: list[str] = []
        self._idx = 0
        self._kategori = "default"
        self._overlay: ft.Control | None = None

    def open(
        self,
        paths: list[str],
        start_idx: int = 0,
        kategori: str = "default",
    ) -> None:
        if not paths:
            return
        self._paths = list(paths)
        self._idx = max(0, min(start_idx, len(paths) - 1))
        self._kategori = kategori
        self._show()

    def _step(self, delta: int) -> None:
        if not self._paths:
            return
        self._idx = (self._idx + delta) % len(self._paths)
        self._show()

    def _jump(self, i: int) -> None:
        if 0 <= i < len(self._paths):
            self._idx = i
            self._show()

    def _on_pan_end(self, e: ft.DragEndEvent) -> None:
        """Dukungan swipe horizontal (kiri/kanan) pada layar sentuh kiosk."""
        vx = getattr(e, "primary_velocity", None) or getattr(e, "velocity_x", 0) or 0
        if vx < -150:
            self._step(1)
        elif vx > 150:
            self._step(-1)

    def _show(self) -> None:
        self._remove()

        idx, n = self._idx, len(self._paths)
        pw = int(self.page.window.width or self.page.width or 1280)
        ph = int(self.page.window.height or self.page.height or 720)
        box_w = min(int(pw * 0.92), 1200)
        box_h = min(int(ph * 0.90), 780)

        main_img = ft.Image(
            src=get_image_src(self._paths[idx], self._kategori, max_side=1920),
            fit=ft.BoxFit.CONTAIN,
            error_content=build_tumpal_fallback(self._kategori),
        )

        def nav_btn(icon, delta, tooltip: str, **pos):
            return ft.IconButton(
                icon=icon,
                icon_size=36,
                icon_color=TEXT_ON_GOLD,
                width=58,
                height=58,
                tooltip=tooltip,
                on_click=lambda _: self._step(delta),
                visible=n > 1,
                style=ft.ButtonStyle(
                    bgcolor=ACCENT_GOLD,
                    shape=ft.CircleBorder(),
                    padding=0,
                ),
                **pos,
            )

        arrow_top = max(0, (box_h - 190) / 2)
        swipe_area = ft.GestureDetector(
            content=ft.Container(
                content=main_img,
                alignment=ft.Alignment.CENTER,
            ),
            on_horizontal_drag_end=self._on_pan_end,
            left=0,
            top=0,
            right=0,
            bottom=0,
        )
        stage = ft.Stack(
            [
                swipe_area,
                nav_btn(ft.Icons.CHEVRON_LEFT_ROUNDED, -1, "Foto Sebelumnya", left=16, top=arrow_top),
                nav_btn(ft.Icons.CHEVRON_RIGHT_ROUNDED, 1, "Foto Berikutnya", right=16, top=arrow_top),
            ],
            expand=True,
        )

        # Strip thumbnail di bagian bawah
        thumbs = ft.Row(
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            alignment=ft.MainAxisAlignment.CENTER,
            height=68,
        )
        for i, p in enumerate(self._paths):
            is_cur = i == idx
            thumbs.controls.append(
                ft.GestureDetector(
                    content=ft.Container(
                        content=ft.Image(
                            src=get_image_src(p, self._kategori, max_side=240),
                            fit=ft.BoxFit.COVER,
                            width=84,
                            height=60,
                            error_content=build_tumpal_fallback(self._kategori),
                        ),
                        width=84,
                        height=60,
                        border_radius=8,
                        bgcolor=PRIMARY_TEAL_DK,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        border=ft.Border.all(
                            2.5 if is_cur else 1,
                            ACCENT_GOLD if is_cur else with_alpha(WHITE, "45"),
                        ),
                    ),
                    on_tap=lambda _, ii=i: self._jump(ii),
                    mouse_cursor=ft.MouseCursor.CLICK,
                )
            )

        top_bar = ft.Row(
            [
                ft.Row(
                    [
                        CornerOrnament(size=24, corner="top_left"),
                        ft.Text(
                            "Galeri Dokumentasi Budaya",
                            font_family="PlayfairDisplay",
                            size=22,
                            color=WHITE,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ],
                    spacing=10,
                ),
                ft.Container(
                    content=ft.Text(
                        f"Foto {idx + 1} dari {n}",
                        font_family="PlusJakartaSans",
                        size=15,
                        weight=ft.FontWeight.BOLD,
                        color=TEXT_ON_GOLD,
                    ),
                    bgcolor=ACCENT_GOLD,
                    border_radius=20,
                    padding=ft.Padding(left=14, top=6, right=14, bottom=6),
                ),
                ft.FilledButton(
                    content=ft.Row(
                        [
                            ft.Icon(ft.Icons.CLOSE_ROUNDED, color=WHITE, size=22),
                            ft.Text(
                                "Tutup",
                                font_family="PlusJakartaSans",
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=WHITE,
                            ),
                        ],
                        spacing=6,
                        tight=True,
                    ),
                    bgcolor=ACCENT_MAROON,
                    height=48,
                    on_click=lambda _: self.close(),
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=10),
                        padding=ft.Padding(left=16, top=0, right=16, bottom=0),
                    ),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        panel = ft.Container(
            content=ft.Column(
                [top_bar, stage, thumbs],
                spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            bgcolor=PRIMARY_TEAL_DK,
            border=ft.Border.all(1.5, ACCENT_GOLD),
            border_radius=18,
            padding=24,
            width=box_w,
            height=box_h,
        )

        backdrop = ft.GestureDetector(
            content=ft.Container(bgcolor=with_alpha(PRIMARY_TEAL_DK, "EB")),
            on_tap=lambda _: self.close(),
            left=0,
            top=0,
            right=0,
            bottom=0,
        )
        centered = ft.Container(
            content=panel,
            alignment=ft.Alignment.CENTER,
            left=0,
            top=0,
            right=0,
            bottom=0,
        )
        self._overlay = ft.Stack([backdrop, centered], width=pw, height=ph, data="bengkalis_lightbox")
        host = getattr(self.page, "_screenshot_overlay_host", None)
        if host is not None:
            host.append(self._overlay)
        else:
            self.page.overlay.append(self._overlay)
        self.page.update()

    def _remove(self) -> None:
        if self._overlay is not None:
            host = getattr(self.page, "_screenshot_overlay_host", None)
            target_list = host if host is not None else self.page.overlay
            try:
                target_list.remove(self._overlay)
            except ValueError:
                pass
            self._overlay = None

    def close(self) -> None:
        if self._overlay is None:
            return
        self._remove()
        try:
            self.page.update()
        except Exception:
            log.exception("Gagal menutup lightbox")
