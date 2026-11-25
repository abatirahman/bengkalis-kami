"""ui/theme/effects.py – Shadow, elevation, animasi tokens."""
import flet as ft

# ── Durasi animasi (ms)
ANIM_FAST   = 150
ANIM_BASE   = 300
ANIM_SLOW   = 600

# ── Easing
EASE_OUT    = ft.AnimationCurve.EASE_OUT
EASE_IN_OUT = ft.AnimationCurve.EASE_IN_OUT
EASE_DECEL  = ft.AnimationCurve.DECELERATE

# ── Shadow helpers
def shadow_sm() -> list[ft.BoxShadow]:
    return [ft.BoxShadow(spread_radius=0, blur_radius=8,
                         color="#14201F18", offset=ft.Offset(0, 2))]

def shadow_md() -> list[ft.BoxShadow]:
    return [ft.BoxShadow(spread_radius=0, blur_radius=20,
                         color="#14201F28", offset=ft.Offset(0, 6))]

def shadow_lg() -> list[ft.BoxShadow]:
    return [ft.BoxShadow(spread_radius=0, blur_radius=40,
                         color="#14201F40", offset=ft.Offset(0, 12))]

# ── Gradient helpers
def grad_vertical(top_color: str, bottom_color: str) -> ft.LinearGradient:
    return ft.LinearGradient(
        begin=ft.Alignment.TOP_CENTER,
        end=ft.Alignment.BOTTOM_CENTER,
        colors=[top_color, bottom_color],
    )

def grad_hero() -> ft.LinearGradient:
    """Overlay gelap di bawah foto hero (teks selalu terbaca)."""
    return ft.LinearGradient(
        begin=ft.Alignment.TOP_CENTER,
        end=ft.Alignment.BOTTOM_CENTER,
        colors=["#0A252600", "#0A2526B0", "#0A2526F2"],
        stops=[0.0, 0.55, 1.0],
    )

def grad_card() -> ft.LinearGradient:
    """Overlay kartu foto standar."""
    return ft.LinearGradient(
        begin=ft.Alignment.TOP_CENTER,
        end=ft.Alignment.BOTTOM_CENTER,
        colors=["#0A252600", "#0A2526CC"],
        stops=[0.3, 1.0],
    )

def grad_card_hover() -> ft.LinearGradient:
    """Overlay kartu foto saat hover – sedikit lebih gelap."""
    return ft.LinearGradient(
        begin=ft.Alignment.TOP_CENTER,
        end=ft.Alignment.BOTTOM_CENTER,
        colors=["#0A252618", "#0A2526E0"],
        stops=[0.1, 1.0],
    )

# ── Animation shorthand
def anim(ms: int = ANIM_BASE, curve=EASE_OUT) -> ft.Animation:
    return ft.Animation(duration=ms, curve=curve)
