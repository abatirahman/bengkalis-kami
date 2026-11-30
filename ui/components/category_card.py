"""ui/components/category_card.py – Kartu kategori besar berfoto (palet tunggal, tanpa emoji)."""
from __future__ import annotations
import flet as ft
from services.image_service import build_tumpal_fallback, get_image_src
from ui.components.tumpal import CornerOrnament
from ui.theme.colors import ACCENT_GOLD, PRIMARY_TEAL, TEXT_ON_DARK, TEXT_ON_GOLD, WHITE, with_alpha
from ui.theme.effects import ANIM_FAST, anim, grad_card, grad_card_hover, shadow_lg, shadow_md


class CategoryCard(ft.Container):
    """Kartu kategori besar berfoto: foto latar full-bleed (fit=COVER) + fallback tumpal,
    nama kategori serif besar, deskripsi, dan jumlah konten dalam palet tunggal.
    """

    def __init__(
        self,
        kategori: str,
        label: str,
        description: str,
        count: int,
        sample_image: str = "",
        on_click=None,
        height: int = 310,
        expand: int | bool | None = None,
    ):
        img_src = get_image_src(sample_image, kategori, max_side=900)

        photo = ft.Image(
            src=img_src,
            fit=ft.BoxFit.COVER,
            error_content=build_tumpal_fallback(kategori),
            left=0,
            top=0,
            right=0,
            bottom=0,
        )
        self._overlay = ft.Container(
            left=0,
            top=0,
            right=0,
            bottom=0,
            gradient=grad_card(),
        )

        count_badge = ft.Container(
            content=ft.Text(
                f"{count} KONTEN",
                font_family="PlusJakartaSans",
                size=13,
                weight=ft.FontWeight.BOLD,
                color=TEXT_ON_GOLD,
            ),
            bgcolor=ACCENT_GOLD,
            border_radius=6,
            padding=ft.Padding(left=12, top=5, right=12, bottom=5),
        )

        text_col = ft.Column(
            [
                count_badge,
                ft.Container(width=44, height=3, bgcolor=ACCENT_GOLD, border_radius=2),
                ft.Text(
                    label,
                    font_family="PlayfairDisplay",
                    size=26,
                    weight=ft.FontWeight.BOLD,
                    color=WHITE,
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Text(
                    description,
                    font_family="PlusJakartaSans",
                    size=15,
                    color=with_alpha(TEXT_ON_DARK, "E6"),
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
            spacing=8,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        )
        text_layer = ft.Container(
            content=text_col,
            left=0,
            top=0,
            right=0,
            bottom=0,
            alignment=ft.Alignment.BOTTOM_LEFT,
            padding=22,
        )

        stack = ft.Stack(
            [
                photo,
                self._overlay,
                CornerOrnament(size=26, corner="top_right", right=12, top=12),
                text_layer,
            ]
        )

        gd = ft.GestureDetector(
            content=stack,
            on_tap=on_click,
            on_enter=self._on_enter,
            on_exit=self._on_exit,
            mouse_cursor=ft.MouseCursor.CLICK,
        )

        super().__init__(
            content=gd,
            bgcolor=PRIMARY_TEAL,
            border_radius=16,
            border=ft.Border.all(1.5, with_alpha(ACCENT_GOLD, "55")),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            shadow=shadow_md(),
            height=height,
            expand=expand,
            animate_scale=anim(ANIM_FAST),
        )

    def _set_hover(self, hovering: bool) -> None:
        self.scale = ft.Scale(1.025 if hovering else 1.0)
        self._overlay.gradient = grad_card_hover() if hovering else grad_card()
        self.shadow = shadow_lg() if hovering else shadow_md()
        try:
            self.update()
        except RuntimeError:
            pass

    def _on_enter(self, e=None) -> None:
        self._set_hover(True)

    def _on_exit(self, e=None) -> None:
        self._set_hover(False)
