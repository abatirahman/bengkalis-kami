"""services/image_service.py – Resolusi path gambar & pembuatan placeholder."""
from __future__ import annotations
import os
import base64
import io
import hashlib
from PIL import Image, ImageDraw, ImageFont
from app.config import ROOT_DIR, ASSETS_DIR, MEDIA_DIR

_PLACEHOLDER_DIR = os.path.join(ASSETS_DIR, "images", "placeholder")
os.makedirs(_PLACEHOLDER_DIR, exist_ok=True)

# ── Palet placeholder (teal + emas)
_TEAL    = (15, 61, 62)
_TEAL_DK = (10, 37, 38)
_GOLD    = (217, 163, 52)
_CREAM   = (247, 241, 227)

_KAT_LABEL = {
    "sejarah":      "SEJARAH",
    "makanan_khas": "MAKANAN KHAS",
    "pakaian_adat": "PAKAIAN ADAT",
    "kesenian":     "KESENIAN",
    "tradisi":      "TRADISI",
    "default":      "BENGKALIS KAMI",
}


def resolve_path(rel_path: str) -> str | None:
    """Kembalikan absolute path valid atau None jika file tidak ada."""
    if not rel_path:
        return None
    if os.path.isabs(rel_path) and os.path.isfile(rel_path):
        return rel_path
    candidate = os.path.join(ROOT_DIR, rel_path)
    if os.path.isfile(candidate):
        return candidate
    return None


def get_image_src(rel_path: str, kategori: str = "default") -> str:
    """
    Kembalikan src untuk ft.Image:
    - File media nyata: absolute path (Flet desktop support absolute paths)
    - Placeholder: relative path dari assets_dir  (images/placeholder/xxx.png)
    """
    p = resolve_path(rel_path)
    if p:
        return p  # absolute path, Flet desktop OK
    return _get_placeholder_rel(kategori)


def _get_placeholder_rel(kategori: str) -> str:
    """Kembalikan path RELATIF dari assets_dir ke file placeholder."""
    key   = kategori if kategori in _KAT_LABEL else "default"
    fname = f"{key}.png"
    full  = os.path.join(_PLACEHOLDER_DIR, fname)
    if not os.path.isfile(full):
        _generate_placeholder(full, key)
    # Flet serves 'images/placeholder/xxx.png' relative to assets_dir
    return f"images/placeholder/{fname}"



def _draw_tumpal_strip(draw: ImageDraw.Draw, width: int, y_base: int,
                       row_h: int = 32, cols: int = 20) -> None:
    """Gambar motif tumpal/pucuk rebung di strip bawah."""
    tw = width // cols
    for i in range(cols + 1):
        x = i * tw
        # Segitiga emas
        pts = [(x, y_base), (x + tw // 2, y_base - row_h), (x + tw, y_base)]
        draw.polygon(pts, fill=_GOLD)
        # Segitiga marun dalam
        inner = [
            (x + tw * 0.28, y_base),
            (x + tw * 0.5,  y_base - row_h * 0.5),
            (x + tw * 0.72, y_base),
        ]
        draw.polygon(inner, fill=(140, 42, 42))


def _generate_placeholder(out_path: str, kategori: str,
                           w: int = 800, h: int = 600) -> None:
    """Buat gambar placeholder bermotif tumpal menggunakan PIL."""
    img  = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)

    # Gradient teal vertikal
    for y in range(h):
        t = y / h
        r = int(_TEAL[0] + (_TEAL_DK[0] - _TEAL[0]) * t)
        g_ = int(_TEAL[1] + (_TEAL_DK[1] - _TEAL[1]) * t)
        b  = int(_TEAL[2] + (_TEAL_DK[2] - _TEAL[2]) * t)
        draw.line([(0, y), (w, y)], fill=(r, g_, b))

    # Motif tumpal di bawah
    _draw_tumpal_strip(draw, w, h, row_h=40, cols=16)

    # Garis emas tipis di atas strip
    draw.rectangle([0, h - 40, w, h - 38], fill=_GOLD)

    # Ornamen Bintang Melayu / Siku Keluang halus di bagian atas-tengah (tanpa teks agar tidak tabrakan)
    import math
    cx, cy = w // 2, int(h * 0.36)
    for radius, width_line, alpha_col in [(95, 2, (42, 95, 96)), (62, 2, (217, 163, 52))]:
        pts = []
        for i in range(16):
            ang = i * math.pi / 8
            r = radius if i % 2 == 0 else radius * 0.42
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        draw.polygon(pts, outline=alpha_col)

    img.save(out_path, "PNG", optimize=True)


def image_to_base64(path: str) -> str | None:
    """Konversi file gambar ke base64 string (prefix data URL)."""
    try:
        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        ext = os.path.splitext(path)[1].lower().lstrip(".")
        mime = "jpeg" if ext in ("jpg", "jpeg") else ext
        return f"data:image/{mime};base64,{data}"
    except Exception:
        return None


def pregenerate_placeholders() -> None:
    """Pre-generate semua placeholder saat startup."""
    from app.config import KATEGORI_LIST
    for kat in KATEGORI_LIST + ["default"]:
        _get_placeholder_rel(kat)
