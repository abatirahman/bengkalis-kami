"""ui/components/photo_card.py – Kartu foto full-bleed dengan hover effect."""
from __future__ import annotations
import threading
import flet as ft
from ui.theme.colors import ACCENT_GOLD, WHITE
from ui.theme.effects import shadow_md, anim, ANIM_FAST
from services.image_service import get_image_src

_GRAD_NORMAL = ft.LinearGradient(
    begin=ft.Alignment.TOP_CENTER,
    end=ft.Alignment.BOTTOM_CENTER,
    colors=["#00000000", "#0F3D3Ecc", "#0F3D3Eff"],
)
_GRAD_HOVER = ft.LinearGradient(
    begin=ft.Alignment.TOP_CENTER,
    end=ft.Alignment.BOTTOM_CENTER,
    colors=["#00000000", "#0F3D3Eee", "#000000ff"],
)


class PhotoCard(ft.Container):
    """Kartu foto full-bleed: foto + gradient overlay + judul + badge."""

    def __init__(
        self,
        title: str,
        kategori: str,
        image_path: str,
        on_click=None,
        width: int | None = None,
        height: int | None = 280,
        expand: int | bool | None = None,
        subtitle: str = "",
    ):
        self._is_hovering = False
        self._hover_timer: threading.Timer | None = None

        img_src = get_image_src(image_path, kategori)

        # ── Gambar latar
        photo = ft.Image(
            src=img_src,
            fit=ft.BoxFit.COVER,
            left=0, right=0, top=0, bottom=0,
            error_content=ft.Container(bgcolor="#0F3D3E", left=0, right=0, top=0, bottom=0),
        )

        # ── Gradient overlay
        self._overlay = ft.Container(
            left=0, right=0, top=0, bottom=0,
            gradient=_GRAD_NORMAL,
        )

        # ── Badge kategori
        badge = ft.Container(
            content=ft.Text(
                kategori.replace("_", " ").upper(),
                font_family="PlusJakartaSans",
                size=11, weight=ft.FontWeight.W_700,
                color="#14201F",
            ),
            bgcolor=ACCENT_GOLD,
            border_radius=4,
            padding=ft.Padding(left=10, top=4, right=10, bottom=4),
        )

        title_txt = ft.Text(
            title,
            font_family="PlayfairDisplay",
            size=19,
            weight=ft.FontWeight.BOLD,
            color=WHITE,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )

        sub_txt = ft.Text(
            subtitle,
            font_family="PlusJakartaSans",
            size=13, color="#F7F1E3BB",
            max_lines=1, overflow=ft.TextOverflow.ELLIPSIS,
            visible=bool(subtitle),
        )

        text_col = ft.Column([badge, title_txt, sub_txt],
                              spacing=5, tight=True)

        inner = ft.Stack([
            photo,
            self._overlay,
            ft.Container(
                content=text_col,
                left=0, right=0, top=0, bottom=0,
                alignment=ft.Alignment.BOTTOM_LEFT,
                padding=ft.Padding(left=16, top=0, right=16, bottom=16),
            ),
        ], expand=True)

        gd = ft.GestureDetector(
            content=inner,
            on_tap=on_click,
            on_hover=self._on_hover,
            mouse_cursor=ft.MouseCursor.CLICK,
        )

        super().__init__(
            content=gd,
            border_radius=10,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            shadow=shadow_md(),
            width=width,
            height=height,
            expand=expand,
            animate_scale=anim(ANIM_FAST),
        )

    def _on_hover(self, e: ft.HoverEvent) -> None:
        if self._hover_timer:
            self._hover_timer.cancel()
        if not self._is_hovering:
            self._is_hovering = True
            self.scale = ft.Scale(1.03)
            self._overlay.gradient = _GRAD_HOVER
            if self.page:
                self.page.update()
        self._hover_timer = threading.Timer(0.12, self._on_hover_exit)
        self._hover_timer.daemon = True
        self._hover_timer.start()

    def _on_hover_exit(self) -> None:
        self._is_hovering = False
        self.scale = ft.Scale(1.0)
        self._overlay.gradient = _GRAD_NORMAL
        if self.page:
            self.page.update()
