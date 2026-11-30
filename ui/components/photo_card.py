"""ui/components/photo_card.py – Kartu foto full-bleed dengan fallback Tumpal & hover effect."""
from __future__ import annotations
import flet as ft
from app.config import KATEGORI_LABEL
from services.image_service import build_tumpal_fallback, get_image_src
from ui.theme.colors import ACCENT_GOLD, PRIMARY_TEAL, TEXT_ON_DARK, TEXT_ON_GOLD, WHITE, with_alpha
from ui.theme.effects import ANIM_FAST, anim, grad_card, grad_card_hover, shadow_lg, shadow_md


def clean_word_excerpt(text: str, max_chars: int = 110) -> str:
    """Rapikan teks menjadi satu baris tanpa pernah memotong di tengah kata."""
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= max_chars:
        return cleaned
    cut = cleaned[:max_chars].rsplit(" ", 1)[0]
    return (cut or cleaned[:max_chars]).rstrip(".,;:-") + "..."


class PhotoCard(ft.Container):
    """Kartu foto full-bleed: foto (fit=COVER + tumpal error_content) + gradient + teks."""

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
        featured: bool = False,
    ):
        img_src = get_image_src(image_path, kategori, max_side=1200 if featured else 900)
        kat_text = KATEGORI_LABEL.get(kategori, kategori.replace("_", " ")).upper()

        # ── Layer 1: foto dengan fallback motif Tumpal bila gagal dimuat
        photo = ft.Image(
            src=img_src,
            fit=ft.BoxFit.COVER,
            error_content=build_tumpal_fallback(kategori),
            left=0,
            top=0,
            right=0,
            bottom=0,
        )

        # ── Layer 2: gradient overlay
        self._overlay = ft.Container(
            left=0,
            top=0,
            right=0,
            bottom=0,
            gradient=grad_card(),
        )

        # ── Layer 3: blok teks
        badge = ft.Container(
            content=ft.Text(
                kat_text,
                font_family="PlusJakartaSans",
                size=13 if featured else 12,
                weight=ft.FontWeight.BOLD,
                color=TEXT_ON_GOLD,
                max_lines=1,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
            bgcolor=ACCENT_GOLD,
            border_radius=5,
            padding=ft.Padding(left=10, top=4, right=10, bottom=4),
        )
        title_txt = ft.Text(
            title,
            font_family="PlayfairDisplay",
            size=26 if featured else 20,
            weight=ft.FontWeight.BOLD,
            color=WHITE,
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        controls: list[ft.Control] = [badge, title_txt]
        if subtitle:
            excerpt = clean_word_excerpt(subtitle, 130 if featured else 85)
            controls.append(
                ft.Text(
                    excerpt,
                    font_family="PlusJakartaSans",
                    size=15 if featured else 14,
                    color=with_alpha(TEXT_ON_DARK, "E6"),
                    max_lines=2 if featured else 1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                )
            )
        text_layer = ft.Container(
            content=ft.Column(
                controls,
                spacing=6,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            ),
            left=0,
            top=0,
            right=0,
            bottom=0,
            alignment=ft.Alignment.BOTTOM_LEFT,
            padding=ft.Padding(left=20, top=16, right=20, bottom=18),
        )

        stack = ft.Stack([photo, self._overlay, text_layer])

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
            border_radius=12,
            border=ft.Border.all(1, with_alpha(ACCENT_GOLD, "45")),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            shadow=shadow_md(),
            width=width,
            height=height,
            expand=expand,
            animate_scale=anim(ANIM_FAST),
        )

    def _set_hover(self, hovering: bool) -> None:
        self.scale = ft.Scale(1.02 if hovering else 1.0)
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
