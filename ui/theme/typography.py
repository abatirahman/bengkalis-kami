"""ui/theme/typography.py – Skala tipografi dan helper font."""
import flet as ft

SERIF = "PlayfairDisplay"
SERIF_ITALIC = "PlayfairDisplay-Italic"
SANS  = "PlusJakartaSans"

# ── Skala ukuran (px)
SIZE_DISPLAY = 64
SIZE_H1      = 44
SIZE_H2      = 32
SIZE_H3      = 24
SIZE_H4      = 20
SIZE_BODY    = 20
SIZE_BODY_SM = 18
SIZE_CAPTION = 16
SIZE_LABEL   = 14


def serif_display(color: str = "#FFFFFF", italic: bool = False) -> ft.TextStyle:
    return ft.TextStyle(
        font_family=SERIF_ITALIC if italic else SERIF,
        size=SIZE_DISPLAY, weight=ft.FontWeight.BOLD, color=color,
        height=1.15,
    )


def serif_h1(color: str = "#14201F") -> ft.TextStyle:
    return ft.TextStyle(
        font_family=SERIF, size=SIZE_H1,
        weight=ft.FontWeight.BOLD, color=color, height=1.2,
    )


def serif_h2(color: str = "#14201F") -> ft.TextStyle:
    return ft.TextStyle(
        font_family=SERIF, size=SIZE_H2,
        weight=ft.FontWeight.BOLD, color=color, height=1.25,
    )


def serif_h3(color: str = "#14201F") -> ft.TextStyle:
    return ft.TextStyle(
        font_family=SERIF, size=SIZE_H3,
        weight=ft.FontWeight.W_600, color=color, height=1.3,
    )


def sans_body(color: str = "#14201F", size: int = SIZE_BODY) -> ft.TextStyle:
    return ft.TextStyle(
        font_family=SANS, size=size,
        weight=ft.FontWeight.NORMAL, color=color, height=1.6,
    )


def sans_bold(color: str = "#14201F", size: int = SIZE_BODY) -> ft.TextStyle:
    return ft.TextStyle(
        font_family=SANS, size=size,
        weight=ft.FontWeight.BOLD, color=color,
    )


def sans_caption(color: str = "#5E6B68") -> ft.TextStyle:
    return ft.TextStyle(
        font_family=SANS, size=SIZE_CAPTION,
        weight=ft.FontWeight.NORMAL, color=color,
    )


def sans_label(color: str = "#14201F", size: int = SIZE_LABEL) -> ft.TextStyle:
    return ft.TextStyle(
        font_family=SANS, size=size,
        weight=ft.FontWeight.W_600, color=color,
    )


# ── Helper: buat ft.Text langsung
def txt(value: str, style: ft.TextStyle, **kwargs) -> ft.Text:
    return ft.Text(value, style=style, **kwargs)
