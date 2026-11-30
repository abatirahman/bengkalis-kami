"""ui/theme/colors.py – Design tokens warna Royal Melayu Riau.

PENTING (Flet): warna 8-digit memakai format #AARRGGBB (alpha DI DEPAN),
bukan #RRGGBBAA seperti CSS. Gunakan with_alpha() untuk menambah transparansi.
"""


def with_alpha(color: str, aa: str) -> str:
    """Tambahkan alpha (hex 2 digit, mis. "40") ke warna "#RRGGBB" -> "#AARRGGBB"."""
    return "#" + aa.upper() + color.lstrip("#")[-6:]


# ── Latar & Permukaan
BG_CREAM       = "#F7F1E3"
SURFACE_IVORY  = "#FFFBF2"
SURFACE_HOVER  = "#F0EBD8"
BORDER_SUBTLE  = "#E8DFD0"

# ── Primer Teal
PRIMARY_TEAL    = "#0F3D3E"
PRIMARY_TEAL_LT = "#1B6B66"
PRIMARY_TEAL_DK = "#0A2526"
TEAL_MID        = "#155250"

# ── Aksen
ACCENT_GOLD   = "#D9A334"
ACCENT_GOLD_LT= "#E8BB55"
ACCENT_MAROON = "#8C2A2A"
ACCENT_MAROON_LT = "#B84040"

# ── Teks
TEXT_PRIMARY   = "#14201F"
TEXT_SECONDARY = "#5E6B68"
TEXT_CAPTION   = "#8A9794"
TEXT_ON_DARK   = "#F7F1E3"
TEXT_ON_GOLD   = "#14201F"

# ── Overlay (gradient di atas foto)
OVERLAY_HEAVY  = "#900A2526"   # 56% opacity
OVERLAY_MED    = "#700A2526"   # 44% opacity
OVERLAY_LIGHT  = "#400A2526"   # 25% opacity

# ── Utility
WHITE  = "#FFFFFF"
BLACK  = "#000000"
TRANSPARENT = "transparent"

# ── Gradient stops (Flet memakai string warna biasa)
GRAD_HERO_STOPS  = ["#000A2526", "#B00A2526", "#F00A2526"]
GRAD_CARD_STOPS  = ["#000A2526", "#CC0A2526"]
GRAD_SIDE_STOPS  = ["#FF0F3D3E", "#FF0A2526"]
