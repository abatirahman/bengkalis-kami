"""ui/theme/spacing.py – Spacing scale & radius tokens."""
import flet as ft

# ── Spacing scale (px)
SP_4  =  4
SP_8  =  8
SP_12 = 12
SP_16 = 16
SP_24 = 24
SP_32 = 32
SP_48 = 48
SP_64 = 64

# ── Border radius
R_SM =  6
R_MD = 12
R_LG = 20
R_XL = 32

# ── Touch target minimum
TOUCH_MIN = 56

# ── Shortcuts
def p(all_: int) -> ft.Padding:
    return ft.Padding(left=all_, top=all_, right=all_, bottom=all_)

def px(h: int, v: int) -> ft.Padding:
    return ft.Padding(left=h, top=v, right=h, bottom=v)

def pt(left=0, top=0, right=0, bottom=0) -> ft.Padding:
    return ft.Padding(left=left, top=top, right=right, bottom=bottom)
