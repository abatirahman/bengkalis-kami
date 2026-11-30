"""ui/components/tumpal.py – Komponen ornamen Melayu Tumpal / Pucuk Rebung reusable.

Menggunakan flet.canvas (cv.Canvas & cv.Path) untuk menggambar motif segitiga
pucuk rebung Melayu Riau dalam palet tunggal (Emas #D9A334, Marun #8C2A2A,
Teal #0F3D3E, Krem #F7F1E3). Setiap motif dihitung dengan jumlah pucuk bulat
dan margin tepi sehingga tidak pernah terpotong (unclipped) di tepi kontainer.
"""
from __future__ import annotations
import flet as ft
import flet.canvas as cv
from ui.theme.colors import (
    ACCENT_GOLD,
    ACCENT_GOLD_LT,
    ACCENT_MAROON,
    BG_CREAM,
    PRIMARY_TEAL,
    PRIMARY_TEAL_DK,
    SURFACE_IVORY,
    with_alpha,
)


def _build_tumpal_shapes(
    width: int,
    height: int,
    gold: str = ACCENT_GOLD,
    maroon: str = ACCENT_MAROON,
    gold_lt: str = ACCENT_GOLD_LT,
    pad_x: int = 8,
    target_pitch: int = 32,
    pointing_up: bool = True,
    show_lines: bool = True,
) -> list[cv.Shape]:
    """Bangun daftar shape Canvas untuk deretan segitiga pucuk rebung yang utuh (tidak terpotong)."""
    w = max(120, int(width))
    h = max(16, int(height))
    usable_w = max(64, w - 2 * pad_x)
    cols = max(3, round(usable_w / max(16, target_pitch)))
    tw = usable_w / cols

    shapes: list[cv.Shape] = []
    line_h = 2.0
    y_top = line_h + 1.0
    y_bot = h - line_h - 1.0
    y_base = y_bot if pointing_up else y_top
    y_tip = y_top if pointing_up else y_bot
    tri_h = y_bot - y_top

    if show_lines:
        shapes.append(
            cv.Rect(
                x=pad_x,
                y=0,
                width=usable_w,
                height=line_h,
                paint=ft.Paint(color=gold, style=ft.PaintingStyle.FILL),
            )
        )
        shapes.append(
            cv.Rect(
                x=pad_x,
                y=h - line_h,
                width=usable_w,
                height=line_h,
                paint=ft.Paint(color=gold, style=ft.PaintingStyle.FILL),
            )
        )

    paint_gold = ft.Paint(color=gold, style=ft.PaintingStyle.FILL, anti_alias=True)
    paint_maroon = ft.Paint(color=maroon, style=ft.PaintingStyle.FILL, anti_alias=True)
    paint_core = ft.Paint(color=gold_lt, style=ft.PaintingStyle.FILL, anti_alias=True)

    for i in range(cols):
        x0 = pad_x + i * tw
        xm = x0 + tw * 0.5
        x1 = x0 + tw
        inset = 1.2

        # 1. Segitiga luar Emas Songket
        shapes.append(
            cv.Path(
                elements=[
                    cv.Path.MoveTo(x0 + inset, y_base),
                    cv.Path.LineTo(xm, y_tip),
                    cv.Path.LineTo(x1 - inset, y_base),
                    cv.Path.Close(),
                ],
                paint=paint_gold,
            )
        )

        # 2. Segitiga tengah Marun Tenun
        y_mid_tip = (y_base - tri_h * 0.58) if pointing_up else (y_base + tri_h * 0.58)
        shapes.append(
            cv.Path(
                elements=[
                    cv.Path.MoveTo(x0 + tw * 0.24, y_base),
                    cv.Path.LineTo(xm, y_mid_tip),
                    cv.Path.LineTo(x0 + tw * 0.76, y_base),
                    cv.Path.Close(),
                ],
                paint=paint_maroon,
            )
        )

        # 3. Pucuk inti Emas Muda
        y_core_tip = (y_base - tri_h * 0.26) if pointing_up else (y_base + tri_h * 0.26)
        shapes.append(
            cv.Path(
                elements=[
                    cv.Path.MoveTo(x0 + tw * 0.39, y_base),
                    cv.Path.LineTo(xm, y_core_tip),
                    cv.Path.LineTo(x0 + tw * 0.61, y_base),
                    cv.Path.Close(),
                ],
                paint=paint_core,
            )
        )

    return shapes


class TumpalDivider(ft.Container):
    """Komponen pembatas bermotif Pucuk Rebung / Tumpal Melayu (Emas + Marun)."""

    def __init__(
        self,
        width: int = 800,
        height: int = 24,
        gold: str = ACCENT_GOLD,
        maroon: str = ACCENT_MAROON,
        bgcolor: str | None = None,
        pad_x: int = 8,
        target_pitch: int = 32,
        pointing_up: bool = True,
        border_radius: int = 0,
    ):
        w = max(120, int(width))
        h = max(18, int(height))
        canvas = cv.Canvas(
            shapes=_build_tumpal_shapes(
                width=w,
                height=h,
                gold=gold,
                maroon=maroon,
                pad_x=pad_x,
                target_pitch=target_pitch,
                pointing_up=pointing_up,
            ),
            width=w,
            height=h,
        )
        super().__init__(
            content=canvas,
            width=w,
            height=h,
            bgcolor=bgcolor,
            border_radius=border_radius,
            alignment=ft.Alignment.CENTER,
        )


def tumpal_divider(
    width: int = 800,
    height: int = 24,
    gold: str = ACCENT_GOLD,
    maroon: str = ACCENT_MAROON,
    bgcolor: str | None = None,
) -> TumpalDivider:
    """Helper fungsional pembuat TumpalDivider."""
    return TumpalDivider(
        width=width,
        height=height,
        gold=gold,
        maroon=maroon,
        bgcolor=bgcolor,
        pad_x=10,
        target_pitch=30,
    )


def tumpal_hero_border(width: int = 1280, height: int = 26) -> ft.Container:
    """Sabuk ornamen Tumpal / Pucuk Rebung jelas & tegas di bawah Hero.

    Menggunakan latar teal gelap (#0A2526) dengan deretan pucuk rebung emas (#D9A334)
    dan marun (#8C2A2A) utuh dari ujung ke ujung tanpa terpotong.
    """
    w = max(320, int(width))
    h = max(22, int(height))
    canvas = cv.Canvas(
        shapes=_build_tumpal_shapes(
            width=w,
            height=h,
            gold=ACCENT_GOLD,
            maroon=ACCENT_MAROON,
            pad_x=12,
            target_pitch=34,
            pointing_up=True,
            show_lines=True,
        ),
        width=w,
        height=h,
    )
    return ft.Container(
        content=canvas,
        height=h,
        bgcolor=PRIMARY_TEAL_DK,
        alignment=ft.Alignment.CENTER,
    )


def tumpal_line(color: str = ACCENT_GOLD, thickness: int = 3) -> ft.Container:
    """Garis emas tipis dekoratif."""
    return ft.Container(
        height=thickness,
        bgcolor=color,
        border_radius=thickness,
    )


class CornerOrnament(ft.Container):
    """Ornamen sudut Melayu berbentuk siku emas + pucuk tumpal marun (tidak terpotong)."""

    def __init__(
        self,
        size: int = 32,
        color: str = ACCENT_GOLD,
        accent: str = ACCENT_MAROON,
        corner: str = "top_left",
        **kwargs,
    ):
        s = max(20, int(size))
        pad = 3.0
        arm = s - pad * 2

        is_top = "top" in corner
        is_left = "left" in corner
        ox = pad if is_left else (s - pad)
        oy = pad if is_top else (s - pad)
        dx = 1.0 if is_left else -1.0
        dy = 1.0 if is_top else -1.0

        paint_line = ft.Paint(
            color=color,
            style=ft.PaintingStyle.STROKE,
            stroke_width=2.5,
            stroke_cap=ft.StrokeCap.SQUARE,
            anti_alias=True,
        )
        paint_tri = ft.Paint(color=accent, style=ft.PaintingStyle.FILL, anti_alias=True)
        paint_dot = ft.Paint(color=color, style=ft.PaintingStyle.FILL, anti_alias=True)

        shapes: list[cv.Shape] = [
            # Siku luar emas
            cv.Path(
                elements=[
                    cv.Path.MoveTo(ox, oy + dy * arm),
                    cv.Path.LineTo(ox, oy),
                    cv.Path.LineTo(ox + dx * arm, oy),
                ],
                paint=paint_line,
            ),
            # Segitiga tumpal sudut marun
            cv.Path(
                elements=[
                    cv.Path.MoveTo(ox + dx * 5, oy + dy * 5),
                    cv.Path.LineTo(ox + dx * (arm * 0.62), oy + dy * 5),
                    cv.Path.LineTo(ox + dx * 5, oy + dy * (arm * 0.62)),
                    cv.Path.Close(),
                ],
                paint=paint_tri,
            ),
            # Inti pucuk emas di sudut
            cv.Path(
                elements=[
                    cv.Path.MoveTo(ox + dx * 6, oy + dy * 6),
                    cv.Path.LineTo(ox + dx * (arm * 0.34), oy + dy * 6),
                    cv.Path.LineTo(ox + dx * 6, oy + dy * (arm * 0.34)),
                    cv.Path.Close(),
                ],
                paint=paint_dot,
            ),
        ]

        super().__init__(
            content=cv.Canvas(shapes=shapes, width=s, height=s),
            width=s,
            height=s,
            **kwargs,
        )


class PatternBackground(ft.Container):
    """Latar belakang kartu/seksi dengan aksen sudut Tumpal Melayu pada krem atau teal."""

    def __init__(
        self,
        content: ft.Control | None = None,
        variant: str = "cream",
        padding: ft.Padding | int = 24,
        border_radius: int = 14,
        show_corners: bool = True,
        **kwargs,
    ):
        is_dark = variant == "teal"
        bg = PRIMARY_TEAL if is_dark else SURFACE_IVORY
        border_col = with_alpha(ACCENT_GOLD, "55" if is_dark else "45")

        if show_corners and content is not None:
            inner = ft.Stack(
                [
                    ft.Container(content=content, padding=padding),
                    CornerOrnament(size=28, corner="top_left", left=8, top=8),
                    CornerOrnament(size=28, corner="top_right", right=8, top=8),
                    CornerOrnament(size=28, corner="bottom_left", left=8, bottom=8),
                    CornerOrnament(size=28, corner="bottom_right", right=8, bottom=8),
                ]
            )
            body_ctrl: ft.Control = inner
            outer_pad = 0
        else:
            body_ctrl = content
            outer_pad = padding

        super().__init__(
            content=body_ctrl,
            bgcolor=bg,
            border_radius=border_radius,
            border=ft.Border.all(1.5, border_col),
            padding=outer_pad,
            **kwargs,
        )


class TumpalBadge(ft.Container):
    """Badge kategori dengan teks tebal >= 14px di atas latar Emas atau Marun."""

    def __init__(self, label: str, variant: str = "gold", size: int = 14):
        bg = ACCENT_GOLD if variant == "gold" else ACCENT_MAROON
        tc = "#14201F" if variant == "gold" else "#FFFFFF"
        super().__init__(
            content=ft.Text(
                label.upper(),
                size=max(14, size),
                weight=ft.FontWeight.BOLD,
                color=tc,
                font_family="PlusJakartaSans",
            ),
            bgcolor=bg,
            border_radius=6,
            padding=ft.Padding(left=14, top=6, right=14, bottom=6),
        )
