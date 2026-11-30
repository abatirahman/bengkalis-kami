"""services/image_service.py – Resolusi path gambar, pipeline aset, & placeholder Tumpal."""
from __future__ import annotations
import base64
import hashlib
import io
import logging
import os
import re
import shutil
import threading
import time
from urllib.parse import unquote

import flet as ft
from PIL import Image, ImageDraw, ImageOps

from app.config import ASSETS_DIR, KATEGORI_LIST, MEDIA_DIR, ROOT_DIR

log = logging.getLogger("bengkalis.image")

_IMAGES_DIR = os.path.join(ASSETS_DIR, "images")
_PLACEHOLDER_DIR = os.path.join(_IMAGES_DIR, "placeholder")
_HERO_DIR = os.path.join(_IMAGES_DIR, "hero")

# ── Palet tunggal: Royal Melayu Riau (Teal, Gold, Maroon, Cream)
_TEAL = (15, 61, 62)       # #0F3D3E
_TEAL_DK = (10, 37, 38)    # #0A2526
_TEAL_LT = (27, 107, 102)  # #1B6B66
_GOLD = (217, 163, 52)     # #D9A334
_GOLD_LT = (232, 187, 85)  # #E8BB55
_MAROON = (140, 42, 42)    # #8C2A2A
_CREAM = (247, 241, 227)   # #F7F1E3

_KAT_LABEL = {
    "sejarah": "SEJARAH",
    "makanan_khas": "MAKANAN KHAS",
    "pakaian_adat": "PAKAIAN ADAT",
    "kesenian": "KESENIAN",
    "tradisi": "TRADISI",
    "default": "BENGKALIS KAMI",
}

_VALID_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}

_bytes_cache: dict[tuple[str, float, int], bytes] = {}
_cache_lock = threading.Lock()
_MAX_CACHE_ITEMS = 96


def ensure_image_folders() -> None:
    """Pastikan seluruh folder kategori dan hero di assets/images/ tersedia."""
    for folder in [_PLACEHOLDER_DIR, _HERO_DIR]:
        os.makedirs(folder, exist_ok=True)
    for kat in KATEGORI_LIST:
        os.makedirs(os.path.join(_IMAGES_DIR, kat), exist_ok=True)


ensure_image_folders()


def resolve_path(rel_path: str | None) -> str | None:
    """Resolusi path gambar lintas platform (assets_dir aware & mendukung spasi).

    Mengecek urutan lokasi:
    1. Path absolut langsung
    2. Relatif terhadap ROOT_DIR (mis. 'assets/images/sejarah/x.jpg' atau 'media/x.jpg')
    3. Relatif terhadap ASSETS_DIR (mis. 'images/sejarah/x.jpg')
    4. Relatif terhadap ASSETS_DIR/images (mis. 'sejarah/x.jpg')
    5. Relatif terhadap MEDIA_DIR (mis. 'x.jpg')
    """
    if not rel_path:
        return None
    cleaned = unquote(str(rel_path).strip())
    if not cleaned:
        return None

    # Normalisasi separator Windows/Unix tanpa merusak spasi atau tanda kurung
    norm = cleaned.replace("\\", "/")
    if os.path.isabs(norm) and os.path.isfile(norm):
        return os.path.abspath(norm)
    if os.path.isabs(cleaned) and os.path.isfile(cleaned):
        return os.path.abspath(cleaned)

    rel_os = norm.lstrip("/").replace("/", os.sep)
    candidates = [
        os.path.join(ROOT_DIR, rel_os),
        os.path.join(ASSETS_DIR, rel_os),
        os.path.join(_IMAGES_DIR, rel_os),
        os.path.join(MEDIA_DIR, rel_os),
        os.path.join(MEDIA_DIR, os.path.basename(rel_os)),
    ]
    for cand in candidates:
        if os.path.isfile(cand):
            return os.path.abspath(cand)
    return None


def _sanitize_slug(text: str) -> str:
    """Ubah nama file menjadi slug ASCII aman (huruf kecil, angka, underscore)."""
    s = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower()).strip("_")
    return s[:48] or "foto"


def copy_image_to_category(src_path: str, kategori: str) -> str:
    """Salin file gambar ke assets/images/{category_slug}/ dengan nama aman & unik.

    Mengembalikan path relatif ('assets/images/{category_slug}/{filename}') untuk
    disimpan ke database. Jika src_path sudah berupa path proyek yang valid di
    dalam folder kategori tersebut, path relatifnya dipertahankan.
    """
    if not src_path:
        return ""
    kat_slug = kategori if kategori in KATEGORI_LIST else "sejarah"
    target_dir = os.path.join(_IMAGES_DIR, kat_slug)
    os.makedirs(target_dir, exist_ok=True)

    resolved = resolve_path(src_path)
    if not resolved:
        raise FileNotFoundError(f"File gambar tidak ditemukan: {src_path}")

    ext = os.path.splitext(resolved)[1].lower()
    if ext not in _VALID_IMAGE_EXTS:
        raise ValueError(
            f"Format file '{ext or 'tanpa ekstensi'}' tidak didukung. "
            "Gunakan JPG, PNG, atau WEBP."
        )

    # Jika file sudah berada di dalam assets/images/{kat_slug}/, kembalikan path relatifnya
    try:
        if os.path.commonpath([resolved, os.path.abspath(target_dir)]) == os.path.abspath(target_dir):
            rel = os.path.relpath(resolved, ROOT_DIR).replace("\\", "/")
            return rel
    except ValueError:
        pass

    # Jika file sudah merupakan path relatif lama di media/ dan tidak disalin ulang dari luar,
    # tetap salin ke assets/images/{category_slug}/ agar konsisten dengan struktur baru
    stem = _sanitize_slug(os.path.splitext(os.path.basename(resolved))[0])
    if not stem.startswith(kat_slug):
        stem = f"{kat_slug}_{stem}"

    # Cek apakah file dengan hash identik sudah ada di target_dir
    with open(resolved, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()[:8]

    candidate_name = f"{stem}_{digest}{ext}"
    dest_full = os.path.join(target_dir, candidate_name)
    if not os.path.exists(dest_full):
        counter = 1
        while os.path.exists(dest_full):
            candidate_name = f"{stem}_{digest}_{counter}{ext}"
            dest_full = os.path.join(target_dir, candidate_name)
            counter += 1
        shutil.copy2(resolved, dest_full)

    return f"assets/images/{kat_slug}/{candidate_name}"


def _load_scaled_bytes(path: str, max_side: int) -> bytes | None:
    """Baca gambar di disk, perkecil hingga sisi terpanjang <= max_side, cache bytes-nya."""
    try:
        mtime = os.path.getmtime(path)
        key = (path, mtime, max_side)
    except OSError:
        return None

    with _cache_lock:
        hit = _bytes_cache.get(key)
    if hit is not None:
        return hit

    try:
        with Image.open(path) as im:
            im.load()
            im = ImageOps.exif_transpose(im)
            has_alpha = im.mode in ("RGBA", "LA") or (
                im.mode == "P" and "transparency" in im.info
            )
            im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            if has_alpha:
                im.convert("RGBA").save(buf, "PNG", optimize=True)
            else:
                im.convert("RGB").save(buf, "JPEG", quality=88)
            data = buf.getvalue()
    except Exception:
        return None

    with _cache_lock:
        if len(_bytes_cache) >= _MAX_CACHE_ITEMS:
            _bytes_cache.pop(next(iter(_bytes_cache)))
        _bytes_cache[key] = data
    return data


def get_placeholder_rel(kategori: str = "default") -> str:
    """Kembalikan path relatif dari assets_dir ke placeholder bermotif Tumpal."""
    key = kategori if kategori in _KAT_LABEL else "default"
    fname = f"{key}.png"
    full = os.path.join(_PLACEHOLDER_DIR, fname)
    if not os.path.isfile(full):
        _generate_placeholder(full, key)
    return f"images/placeholder/{fname}"


def get_image_src(
    rel_path: str | None,
    kategori: str = "default",
    max_side: int = 1600,
) -> str | bytes:
    """Kembalikan src valid untuk ft.Image(fit=ft.BoxFit.COVER).

    - Bila file gambar di DB ditemukan dan valid: bytes gambar ter-cache.
    - Bila file kosong, hilang, atau rusak: path placeholder bermotif Tumpal.
    """
    p = resolve_path(rel_path)
    if p:
        data = _load_scaled_bytes(p, max_side)
        if data:
            return data
    return get_placeholder_rel(kategori)


def build_tumpal_fallback(kategori: str = "default") -> ft.Control:
    """Kontrol fallback untuk parameter error_content pada ft.Image."""
    return ft.Image(
        src=get_placeholder_rel(kategori),
        fit=ft.BoxFit.COVER,
        expand=True,
    )


def _draw_tumpal_frieze(
    draw: ImageDraw.Draw,
    width: int,
    y_base: int,
    row_h: int = 44,
    cols: int = 20,
    pointing_up: bool = True,
    margin_x: int = 24,
) -> None:
    """Gambar deretan motif Tumpal / Pucuk Rebung (segitiga berlapis emas & marun)
    dengan margin kiri-kanan agar tidak pernah terpotong di tepi kontainer."""
    usable_w = width - 2 * margin_x
    tw = usable_w / cols
    direction = -1 if pointing_up else 1
    y_tip = y_base + direction * row_h

    for i in range(cols):
        x0 = margin_x + i * tw
        xm = x0 + tw * 0.5
        x1 = x0 + tw

        # Segitiga luar Emas Songket (dengan sedikit inset agar tiap pucuk tegas)
        pad = 2.0
        pts_outer = [
            (x0 + pad, y_base),
            (xm, y_tip),
            (x1 - pad, y_base),
        ]
        draw.polygon(pts_outer, fill=_GOLD)

        # Segitiga tengah Marun
        pts_mid = [
            (x0 + tw * 0.24, y_base),
            (xm, y_base + direction * (row_h * 0.58)),
            (x0 + tw * 0.76, y_base),
        ]
        draw.polygon(pts_mid, fill=_MAROON)

        # Segitiga inti Emas Muda
        pts_core = [
            (x0 + tw * 0.38, y_base),
            (xm, y_base + direction * (row_h * 0.28)),
            (x0 + tw * 0.62, y_base),
        ]
        draw.polygon(pts_core, fill=_GOLD_LT)

        # Belah ketupat kecil di puncak pucuk rebung
        dy = direction * 8
        diamond = [
            (xm, y_tip + dy * 1.4),
            (xm + 5, y_tip + dy * 0.7),
            (xm, y_tip),
            (xm - 5, y_tip + dy * 0.7),
        ]
        draw.polygon(diamond, fill=_GOLD_LT)


def _draw_center_pucuk_rebung(draw: ImageDraw.Draw, cx: int, cy: int, scale: float = 1.0) -> None:
    """Gambar mahkota Pucuk Rebung Melayu (tiga pucuk segitiga bersusun + belah ketupat)
    di tengah bidang placeholder — menggantikan motif bintang 8 sudut."""
    # Pucuk pendamping kiri & kanan
    for side in (-1, 1):
        sx = cx + int(side * 125 * scale)
        sy_base = cy + int(75 * scale)
        w_half = int(58 * scale)
        h_side = int(115 * scale)

        draw.polygon(
            [(sx - w_half, sy_base), (sx, sy_base - h_side), (sx + w_half, sy_base)],
            outline=_GOLD,
            width=3,
        )
        draw.polygon(
            [
                (sx - int(w_half * 0.62), sy_base),
                (sx, sy_base - int(h_side * 0.65)),
                (sx + int(w_half * 0.62), sy_base),
            ],
            fill=_MAROON,
            outline=_GOLD,
            width=2,
        )
        draw.polygon(
            [
                (sx - int(w_half * 0.28), sy_base),
                (sx, sy_base - int(h_side * 0.32)),
                (sx + int(w_half * 0.28), sy_base),
            ],
            fill=_GOLD,
        )

    # Pucuk utama tengah (lebih tinggi & megah)
    y_base = cy + int(75 * scale)
    w_main = int(88 * scale)
    h_main = int(175 * scale)

    # Lapis 1: Bingkai segitiga emas luar
    draw.polygon(
        [(cx - w_main, y_base), (cx, y_base - h_main), (cx + w_main, y_base)],
        fill=_TEAL_DK,
        outline=_GOLD,
        width=4,
    )
    # Lapis 2: Segitiga marun tenun
    draw.polygon(
        [
            (cx - int(w_main * 0.72), y_base - 4),
            (cx, y_base - int(h_main * 0.74)),
            (cx + int(w_main * 0.72), y_base - 4),
        ],
        fill=_MAROON,
        outline=_GOLD_LT,
        width=2,
    )
    # Lapis 3: Segitiga emas dalam
    draw.polygon(
        [
            (cx - int(w_main * 0.42), y_base - 6),
            (cx, y_base - int(h_main * 0.44)),
            (cx + int(w_main * 0.42), y_base - 6),
        ],
        fill=_GOLD,
    )
    # Lapis 4: Inti teal gelap
    draw.polygon(
        [
            (cx - int(w_main * 0.18), y_base - 6),
            (cx, y_base - int(h_main * 0.20)),
            (cx + int(w_main * 0.18), y_base - 6),
        ],
        fill=_TEAL_DK,
    )

    # Mahkota belah ketupat di puncak pucuk utama
    top_y = y_base - h_main - int(18 * scale)
    r_d = int(12 * scale)
    draw.polygon(
        [(cx, top_y - r_d), (cx + r_d, top_y), (cx, top_y + r_d), (cx - r_d, top_y)],
        fill=_GOLD,
        outline=_GOLD_LT,
        width=2,
    )

    # Garis alas pucuk rebung + deretan tumpal mini di bawahnya
    line_w = int(210 * scale)
    draw.rectangle([cx - line_w, y_base + 8, cx + line_w, y_base + 12], fill=_GOLD)
    mini_cols = 10
    mini_tw = (2 * line_w) / mini_cols
    for i in range(mini_cols):
        mx0 = (cx - line_w) + i * mini_tw
        mxm = mx0 + mini_tw * 0.5
        mx1 = mx0 + mini_tw
        draw.polygon(
            [(mx0 + 2, y_base + 14), (mxm, y_base + 32), (mx1 - 2, y_base + 14)],
            fill=_GOLD if i % 2 == 0 else _MAROON,
        )


def _draw_corner_tumpal(draw: ImageDraw.Draw, w: int, h: int, pad: int = 24, size: int = 52) -> None:
    """Gambar ornamen sudut L emas + segitiga tumpal di keempat pojok (tidak terpotong)."""
    corners = [
        (pad, pad, 1, 1),
        (w - pad, pad, -1, 1),
        (pad, h - pad, 1, -1),
        (w - pad, h - pad, -1, -1),
    ]
    for x, y, dx, dy in corners:
        draw.line([(x, y), (x + dx * size, y)], fill=_GOLD, width=3)
        draw.line([(x, y), (x, y + dy * size)], fill=_GOLD, width=3)
        draw.polygon(
            [
                (x + dx * 8, y + dy * 8),
                (x + dx * 32, y + dy * 8),
                (x + dx * 8, y + dy * 32),
            ],
            fill=_MAROON,
            outline=_GOLD,
            width=1,
        )


def _generate_placeholder(
    out_path: str,
    kategori: str,
    w: int = 1600,
    h: int = 900,
) -> None:
    """Buat gambar placeholder 16:9 (1600x900) bermotif Tumpal / Pucuk Rebung Melayu.

    Seluruh ornamen ditempatkan pada zona aman tengah (safe zone) agar tidak pernah
    terpotong (unclipped) oleh BoxFit.COVER pada kartu rasio 16:9, 4:3, 1:1, maupun 1:2.
    """
    img = Image.new("RGB", (w, h), _TEAL_DK)
    draw = ImageDraw.Draw(img)

    # Gradasi vertikal teal lembut
    for y in range(h):
        t = y / h
        r = int(_TEAL[0] + (_TEAL_DK[0] - _TEAL[0]) * t)
        g_ = int(_TEAL[1] + (_TEAL_DK[1] - _TEAL[1]) * t)
        b = int(_TEAL[2] + (_TEAL_DK[2] - _TEAL[2]) * t)
        draw.line([(0, y), (w, y)], fill=(r, g_, b))

    # Mahkota Pucuk Rebung Melayu di zona aman tengah (menggantikan bintang 8 sudut,
    # tidak pernah terpotong pada rasio kartu apa pun)
    _draw_center_pucuk_rebung(draw, w // 2, int(h * 0.40), scale=1.12)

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


def pregenerate_placeholders(force: bool = True) -> None:
    """Pre-generate semua placeholder bermotif Tumpal saat startup."""
    ensure_image_folders()
    for kat in KATEGORI_LIST + ["default"]:
        full = os.path.join(_PLACEHOLDER_DIR, f"{kat}.png")
        if force or not os.path.isfile(full):
            _generate_placeholder(full, kat)


def audit_missing_images() -> int:
    """Periksa seluruh gambar konten di database saat startup.

    Mencatat warning jelas (file path + judul konten) untuk setiap gambar yang
    hilang/kosong, ditambah satu baris ringkasan jumlah total gambar yang hilang.
    """
    from services.content_service import get_all_konten

    missing_count = 0
    total_items = 0
    for kat in KATEGORI_LIST:
        try:
            items = get_all_konten(kat)
        except Exception as e:
            log.warning("Audit gambar dilewati untuk kategori '%s': %s", kat, e)
            continue
        for item in items:
            total_items += 1
            raw_path = getattr(item, "gambar", "") or ""
            resolved = resolve_path(raw_path)
            if not resolved:
                missing_count += 1
                shown_path = raw_path if raw_path else "<path kosong>"
                log.warning(
                    "Gambar konten tidak ditemukan: path='%s' | judul='%s' (kategori=%s)",
                    shown_path,
                    item.judul,
                    kat,
                )
    log.warning(
        "Ringkasan audit gambar startup: %d dari %d konten tidak memiliki file gambar utama (menggunakan fallback tumpal).",
        missing_count,
        total_items,
    )
    return missing_count
