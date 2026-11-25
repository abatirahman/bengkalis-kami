"""ui/components/tumpal.py – Komponen ornamen Melayu reusable."""
from __future__ import annotations
import flet as ft
from ui.theme.colors import ACCENT_GOLD, ACCENT_MAROON, PRIMARY_TEAL, TRANSPARENT


def tumpal_divider(width: int = 800, height: int = 20,
                   gold: str = ACCENT_GOLD,
                   maroon: str = ACCENT_MAROON) -> ft.Container:
    """Strip motif pucuk rebung/tumpal sebagai divider antar seksi.
    Simplified since ft.Canvas is not available in Flet 1.1."""
    # Use a styled bar with alternating gold/maroon pattern
    segments = []
    seg_w = max(width // 20, 16)
    for i in range(20):
        color = gold if i % 2 == 0 else maroon
        segments.append(ft.Container(width=seg_w, height=height, bgcolor=color))
    return ft.Container(
        content=ft.Row(segments, spacing=0, tight=True),
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        width=width,
        height=height,
    )


def tumpal_line(color: str = ACCENT_GOLD, thickness: int = 3) -> ft.Container:
    """Garis emas tipis dengan titik-titik belah ketupat."""
    return ft.Container(
        height=thickness,
        bgcolor=color,
        border_radius=thickness,
    )


class CornerOrnament(ft.Container):
    """Ornamen sudut kecil berbentuk L emas — taruh di pojok kartu/hero."""

    def __init__(self, size: int = 20, color: str = ACCENT_GOLD,
                 corner: str = "top_left"):
        border = ft.Border()
        if "top" in corner:
            border.top = ft.BorderSide(2, color)
        else:
            border.bottom = ft.BorderSide(2, color)
        if "left" in corner:
            border.left = ft.BorderSide(2, color)
        else:
            border.right = ft.BorderSide(2, color)
        super().__init__(width=size, height=size, border=border)


class PatternBackground(ft.Container):
    """Latar belakang bermotif tumpal sangat tipis (opacity rendah)."""

    def __init__(self, **kwargs):
        # Gunakan gradient teal ringan sebagai latar bermotif
        super().__init__(
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#0F3D3E08", "#D9A33408"],
            ),
            **kwargs,
        )


class TumpalBadge(ft.Container):
    """Badge kategori bergaya — teks kapital kecil di atas background emas/marun."""

    def __init__(self, label: str, variant: str = "gold"):
        bg = ACCENT_GOLD if variant == "gold" else ACCENT_MAROON
        tc = "#14201F" if variant == "gold" else "#FFFFFF"
        super().__init__(
            content=ft.Text(
                label.upper(),
                size=12,
                weight=ft.FontWeight.W_700,
                color=tc,
                font_family="PlusJakartaSans",
            ),
            bgcolor=bg,
            border_radius=4,
            padding=ft.Padding(left=10, top=5, right=10, bottom=5),
        )
