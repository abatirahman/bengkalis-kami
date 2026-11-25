"""ui/components/category_card.py – Kartu kategori besar berfoto."""
from __future__ import annotations
import threading
import flet as ft
from ui.theme.colors import WHITE, ACCENT_GOLD, PRIMARY_TEAL_DK, BG_CREAM
from ui.theme.effects import grad_card, grad_card_hover, shadow_md, shadow_lg, anim, ANIM_FAST
from services.image_service import get_image_src


class CategoryCard(ft.Container):
    """
    Kartu kategori besar: foto latar full-bleed, nama serif besar,
    jumlah konten, hover scale + darker overlay.
    """

    def __init__(
        self,
        kategori: str,
        label: str,
        description: str,
        count: int,
        sample_image: str = "",
        on_click=None,
        height: int = 300,
        expand: int | bool | None = None,
    ):
        self._is_hovering = False
        self._hover_timer: threading.Timer | None = None

        img_src = get_image_src(sample_image, kategori)

        # ── Gambar latar
        photo = ft.Image(src=img_src, fit=ft.BoxFit.COVER, expand=True,
                         error_content=ft.Container(bgcolor="#0F3D3E", expand=True))

        # ── Overlay gradient
        self._overlay = ft.Container(expand=True, gradient=grad_card(),
                                     animate=anim(ANIM_FAST))

        # ── Teks
        label_txt = ft.Text(
            label, font_family="PlayfairDisplay",
            size=28, weight=ft.FontWeight.BOLD, color=WHITE,
        )
        desc_txt = ft.Text(
            description, font_family="PlusJakartaSans",
            size=16, color="#F7F1E3BB", max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        count_txt = ft.Text(
            f"{count} konten",
            font_family="PlusJakartaSans",
            size=14, color=ACCENT_GOLD,
            weight=ft.FontWeight.W_600,
        )

        # Garis emas dekoratif
        gold_line = ft.Container(
            width=40, height=3, bgcolor=ACCENT_GOLD,
            border_radius=2, margin=ft.Margin(bottom=8),
        )

        text_col = ft.Column([gold_line, label_txt, desc_txt, count_txt],
                             spacing=4, tight=True)

        inner = ft.Stack([
            photo,
            self._overlay,
            ft.Container(
                content=text_col,
                alignment=ft.Alignment.BOTTOM_LEFT,
                padding=24,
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
            border_radius=16,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            shadow=shadow_md(),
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
            self._overlay.gradient = grad_card_hover()
            self.shadow = shadow_lg()
            if self.page:
                self.page.update()
        self._hover_timer = threading.Timer(0.12, self._on_hover_exit)
        self._hover_timer.daemon = True
        self._hover_timer.start()

    def _on_hover_exit(self) -> None:
        self._is_hovering = False
        self.scale = ft.Scale(1.0)
        self._overlay.gradient = grad_card()
        self.shadow = shadow_md()
        if self.page:
            self.page.update()
