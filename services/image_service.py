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
from dataclasses import dataclass
from urllib.parse import unquote

import flet as ft
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from app.config import (
    ASSETS_DIR,
    HERO_CACHE_DIR,
    HERO_DIR,
    HERO_MIN_SHARP_EDGE,
    KATEGORI_LIST,
    ROOT_DIR,
)

log = logging.getLogger("bengkalis.image")

_IMAGES_DIR = os.path.join(ASSETS_DIR, "images")
_PLACEHOLDER_DIR = os.path.join(_IMAGES_DIR, "placeholder")
_HERO_DIR = HERO_DIR
_HERO_CACHE_DIR = HERO_CACHE_DIR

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

    if os.path.isabs(cleaned) and os.path.isfile(cleaned):
        return os.path.abspath(cleaned)

    rel_os = cleaned.lstrip("/").replace("/", os.sep)
    bname = os.path.basename(rel_os)
    candidates = [
        os.path.join(ROOT_DIR, rel_os),
        os.path.join(ASSETS_DIR, rel_os),
        os.path.join(_IMAGES_DIR, rel_os),
        os.path.join(_IMAGES_DIR, "uploads", bname),
        *[os.path.join(_IMAGES_DIR, kat, bname) for kat in KATEGORI_LIST],
        os.path.join(_HERO_DIR, bname),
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


_ASSET_CACHE_DIR = os.path.join(_PLACEHOLDER_DIR, "_cache")
_path_src_cache: dict[tuple[str, float, int], str] = {}
_dims_cache: dict[tuple[str, float], tuple[int, int]] = {}
_warned_missing_paths: set[str] = set()


def _warn_once(key: str, message: str, *args) -> None:
    """Catat log WARNING tepat satu kali untuk key yang sama."""
    with _cache_lock:
        if key in _warned_missing_paths:
            return
        _warned_missing_paths.add(key)
    log.warning(message, *args)


def get_image_dimensions(rel_path: str | None) -> tuple[int, int] | None:
    """Kembalikan (width, height) setelah memperhitungkan orientasi EXIF (ter-cache per mtime)."""
    p = resolve_path(rel_path)
    if not p:
        return None
    try:
        mtime = os.path.getmtime(p)
    except OSError:
        return None
    key = (p, mtime)
    with _cache_lock:
        cached = _dims_cache.get(key)
    if cached is not None:
        return cached
    try:
        with Image.open(p) as im:
            w, h = im.size
            exif = im.getexif()
            orientation = exif.get(274, 1) if exif else 1
            dims = (h, w) if orientation in (5, 6, 7, 8) else (w, h)
        with _cache_lock:
            if len(_dims_cache) >= _MAX_CACHE_ITEMS * 4:
                _dims_cache.pop(next(iter(_dims_cache)))
            _dims_cache[key] = dims
        return dims
    except Exception:
        return None


def is_ratio_far_from_16_9(w: int, h: int) -> bool:
    """True bila rasio gambar jauh dari 16:9 (mis. portrait atau persegi/square)."""
    if w <= 0 or h <= 0:
        return False
    ratio = w / h
    return ratio < 1.32 or ratio > 2.45


def compose_hero_image(
    im: Image.Image,
    sharp_threshold: int = HERO_MIN_SHARP_EDGE,
) -> tuple[Image.Image, str]:
    """Komposisi slide hero 1920x1080 dari objek PIL Image.

    - Menerapkan EXIF-transpose dan konversi ke RGB terlebih dahulu.
    - Jika sisi terpanjang >= sharp_threshold (1200px): ImageOps.fit ke 1920x1080
      dengan centering=(0.5, 0.3) -> mode 'sharp'.
    - Jika sisi terpanjang < sharp_threshold: latar belakang gambar sama di-scale COVER
      ke 1920x1080 + GaussianBlur(radius=30) + digelapkan 40%, lalu gambar asli di tengah
      dengan CONTAIN (maks upscale 1.5x), sudut membulat & bayangan halus -> mode 'blurred-backdrop'.
    """
    transposed = ImageOps.exif_transpose(im)
    if transposed.mode in ("RGBA", "LA") or (
        transposed.mode == "P" and "transparency" in transposed.info
    ):
        base = Image.new("RGB", transposed.size, _TEAL_DK)
        rgba = transposed.convert("RGBA")
        base.paste(rgba, mask=rgba.split()[3])
        im_rgb = base
    else:
        im_rgb = transposed.convert("RGB")

    w, h = im_rgb.size
    long_edge = max(w, h)
    target_w, target_h = 1920, 1080

    if long_edge >= sharp_threshold:
        fitted = ImageOps.fit(
            im_rgb,
            (target_w, target_h),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.3),
        )
        return fitted, "sharp"

    # Blurred-backdrop untuk gambar resolusi rendah (<1200px)
    bg = ImageOps.fit(
        im_rgb,
        (target_w, target_h),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.5),
    )
    bg = bg.filter(ImageFilter.GaussianBlur(radius=30))
    black = Image.new("RGB", (target_w, target_h), (0, 0, 0))
    bg = Image.blend(bg, black, 0.40)

    # Foreground CONTAIN tanpa upscaling melebihi 1.5x
    max_fg_w = int(target_w * 0.86)
    max_fg_h = int(target_h * 0.84)
    scale = min(max_fg_w / max(1, w), max_fg_h / max(1, h), 1.5)
    fg_w = max(1, int(round(w * scale)))
    fg_h = max(1, int(round(h * scale)))
    fg = im_rgb.resize((fg_w, fg_h), Image.Resampling.LANCZOS)

    # Mask sudut membulat pada foreground
    radius = min(24, max(8, min(fg_w, fg_h) // 16))
    mask = Image.new("L", (fg_w, fg_h), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle([(0, 0), (fg_w - 1, fg_h - 1)], radius=radius, fill=255)

    # Bayangan halus di belakang foreground
    canvas_rgba = bg.convert("RGBA")
    pad_s = 36
    shadow_box = Image.new("RGBA", (fg_w + pad_s * 2, fg_h + pad_s * 2), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(shadow_box)
    sh_draw.rounded_rectangle(
        [(pad_s, pad_s + 8), (pad_s + fg_w - 1, pad_s + fg_h + 7)],
        radius=radius,
        fill=(0, 0, 0, 145),
    )
    shadow_box = shadow_box.filter(ImageFilter.GaussianBlur(radius=18))

    fg_x = (target_w - fg_w) // 2
    fg_y = (target_h - fg_h) // 2
    canvas_rgba.alpha_composite(shadow_box, dest=(fg_x - pad_s, fg_y - pad_s))

    fg_rgba = fg.convert("RGBA")
    fg_rgba.putalpha(mask)
    canvas_rgba.alpha_composite(fg_rgba, dest=(fg_x, fg_y))

    return canvas_rgba.convert("RGB"), "blurred-backdrop"


def make_hero(
    src_path: str | None,
    content_id: int,
    sharp_threshold: int = HERO_MIN_SHARP_EDGE,
) -> str | None:
    """Buat gambar hero 1920x1080 dan simpan ke assets/images/hero/{content_id}.jpg."""
    if not src_path or not content_id:
        return None
    p = resolve_path(src_path)
    if not p:
        return None
    os.makedirs(_HERO_DIR, exist_ok=True)
    out_full = os.path.join(_HERO_DIR, f"{content_id}.jpg")
    try:
        with Image.open(p) as im:
            im.load()
            composed, _mode = compose_hero_image(im, sharp_threshold=sharp_threshold)
            composed.save(out_full, "JPEG", quality=88, optimize=True)
        return f"assets/images/hero/{content_id}.jpg"
    except Exception as exc:
        log.debug("Gagal membuat gambar hero untuk konten id=%s (%s): %s", content_id, p, exc)
        return None


_hero_slide_cache: dict[tuple[str, float, int], tuple[str, str]] = {}


def get_or_build_hero_slide(
    src_path: str | None,
    content_id: int | None,
    sharp_threshold: int = HERO_MIN_SHARP_EDGE,
) -> tuple[str | None, str]:
    """Kembalikan (asset_rel_path, mode) untuk slide hero dari cache atau render sekali."""
    p = resolve_path(src_path)
    if not p:
        return None, "missing"
    try:
        mtime = os.path.getmtime(p)
    except OSError:
        return None, "missing"

    cache_key = (p, mtime, sharp_threshold)
    with _cache_lock:
        hit = _hero_slide_cache.get(cache_key)
    if hit is not None:
        cached_disk = os.path.join(ASSETS_DIR, hit[0].replace("/", os.sep))
        if os.path.isfile(cached_disk):
            return hit

    try:
        with Image.open(p) as im:
            im.load()
            w, h = ImageOps.exif_transpose(im).size
            mode = "sharp" if max(w, h) >= sharp_threshold else "blurred-backdrop"
            sig = hashlib.sha1(f"{p}:{mtime}:{sharp_threshold}".encode()).hexdigest()[:12]
            cid_part = f"{content_id}_" if content_id else ""
            fname = f"{cid_part}{sig}.jpg"
            os.makedirs(_HERO_CACHE_DIR, exist_ok=True)
            out_full = os.path.join(_HERO_CACHE_DIR, fname)
            if not os.path.isfile(out_full):
                composed, mode = compose_hero_image(im, sharp_threshold=sharp_threshold)
                composed.save(out_full, "JPEG", quality=88, optimize=True)
            rel_asset = f"images/hero/_cache/{fname}"
    except Exception as exc:
        log.debug("Gagal merender slide hero '%s': %s", p, exc)
        return None, "corrupt"

    with _cache_lock:
        if len(_hero_slide_cache) >= _MAX_CACHE_ITEMS:
            _hero_slide_cache.pop(next(iter(_hero_slide_cache)))
        _hero_slide_cache[cache_key] = (rel_asset, mode)
    return rel_asset, mode


def copy_hero_image_to_assets(src_path: str) -> str:
    """Salin gambar hero kustom pilihan admin ke assets/images/hero/ dengan nama unik & aman."""
    if not src_path:
        return ""
    resolved = resolve_path(src_path)
    if not resolved:
        raise FileNotFoundError(f"File gambar hero tidak ditemukan: {src_path}")
    ext = os.path.splitext(resolved)[1].lower()
    if ext not in _VALID_IMAGE_EXTS:
        raise ValueError(
            f"Format file '{ext or 'tanpa ekstensi'}' tidak didukung. Gunakan JPG, PNG, atau WEBP."
        )
    os.makedirs(_HERO_DIR, exist_ok=True)
    try:
        if os.path.commonpath([resolved, os.path.abspath(_HERO_DIR)]) == os.path.abspath(_HERO_DIR):
            return os.path.relpath(resolved, ROOT_DIR).replace("\\", "/")
    except ValueError:
        pass
    stem = _sanitize_slug(os.path.splitext(os.path.basename(resolved))[0])
    with open(resolved, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()[:8]
    candidate_name = f"hero_{stem}_{digest}{ext}"
    dest_full = os.path.join(_HERO_DIR, candidate_name)
    if not os.path.exists(dest_full):
        shutil.copy2(resolved, dest_full)
    return f"assets/images/hero/{candidate_name}"


_HERO_EXT_ORDER = (".jpg", ".jpeg", ".png", ".webp")
_blurred_backdrop_cache: dict[tuple[str, float], str] = {}


@dataclass(frozen=True)
class HeroImage:
    """Hasil resolusi gambar Hero Carousel beserta dimensi dan mode render."""

    path: str
    src: str
    width: int
    height: int
    mode: str            # "cover" | "blurred-backdrop" | "placeholder"
    source_kind: str     # "hero_image" | "hero_folder" | "main_fallback" | "placeholder"
    mtime: float
    backdrop_src: str | None = None


def find_hero_folder_file(content_id: int | None) -> str | None:
    """Cari assets/images/hero/{content_id}.{jpg,jpeg,png,webp} (case-insensitive ext)."""
    if not content_id or not os.path.isdir(_HERO_DIR):
        return None
    target_stem = str(content_id)
    matches: dict[str, str] = {}
    try:
        for entry in os.scandir(_HERO_DIR):
            if not entry.is_file():
                continue
            stem, ext = os.path.splitext(entry.name)
            ext_low = ext.lower()
            if stem == target_stem and ext_low in _HERO_EXT_ORDER:
                matches.setdefault(ext_low, os.path.abspath(entry.path))
    except OSError:
        return None
    for ext in _HERO_EXT_ORDER:
        if ext in matches:
            return matches[ext]
    return None


def _to_hero_asset_src(abs_path: str, mtime: float, prefix: str = "src") -> str:
    """Kembalikan src relatif ASSETS_DIR dengan suffix versi mtime pada nama file di cache/hero/.

    Di Flet desktop, FileImage membaca path file literal di disk sehingga query string '?v='
    tidak ditemukan. Menggunakan hardlink/salinan berversi mtime di assets/cache/hero/
    memastikan cache-busting bekerja 100% tanpa duplikasi blok data.
    """
    mtime_ms = int(mtime * 1000)
    bname = os.path.basename(abs_path)
    stem, ext = os.path.splitext(bname)
    safe_stem = _sanitize_slug(stem)
    sig = hashlib.sha1(abs_path.encode()).hexdigest()[:8]
    ver_name = f"{prefix}_{safe_stem}_{sig}_{mtime_ms}{ext.lower()}"
    os.makedirs(_HERO_CACHE_DIR, exist_ok=True)
    ver_full = os.path.join(_HERO_CACHE_DIR, ver_name)
    if not os.path.isfile(ver_full):
        # Bersihkan versi lama untuk file sumber yang sama
        old_prefix = f"{prefix}_{safe_stem}_{sig}_"
        try:
            for entry in os.scandir(_HERO_CACHE_DIR):
                if entry.name.startswith(old_prefix) and entry.name != ver_name:
                    os.remove(entry.path)
        except OSError:
            pass
        try:
            os.link(abs_path, ver_full)
        except OSError:
            shutil.copy2(abs_path, ver_full)
    abs_assets = os.path.abspath(ASSETS_DIR)
    try:
        if os.path.commonpath([ver_full, abs_assets]) == abs_assets:
            return os.path.relpath(ver_full, abs_assets).replace("\\", "/")
    except ValueError:
        pass
    return ver_full


def get_or_build_blurred_backdrop(
    src_path: str,
    content_id: int | None = None,
) -> str | None:
    """Pre-generate backdrop blur (GaussianBlur=30 + darken 40%) ke assets/cache/hero/."""
    p = resolve_path(src_path)
    if not p:
        return None
    try:
        mtime = os.path.getmtime(p)
    except OSError:
        return None

    key = (p, mtime)
    with _cache_lock:
        hit = _blurred_backdrop_cache.get(key)
    if hit is not None:
        disk = os.path.join(ASSETS_DIR, hit.split("?", 1)[0].replace("/", os.sep))
        if os.path.isfile(disk):
            return hit

    try:
        sig = hashlib.sha1(f"{p}:{mtime}:blur30".encode()).hexdigest()[:12]
        cid_part = f"{content_id}_" if content_id else ""
        fname = f"bg_{cid_part}{sig}.jpg"
        os.makedirs(_HERO_CACHE_DIR, exist_ok=True)
        out_full = os.path.join(_HERO_CACHE_DIR, fname)
        if not os.path.isfile(out_full):
            with Image.open(p) as im:
                im.load()
                transposed = ImageOps.exif_transpose(im)
                if transposed.mode in ("RGBA", "LA") or (
                    transposed.mode == "P" and "transparency" in transposed.info
                ):
                    base = Image.new("RGB", transposed.size, _TEAL_DK)
                    rgba = transposed.convert("RGBA")
                    base.paste(rgba, mask=rgba.split()[3])
                    im_rgb = base
                else:
                    im_rgb = transposed.convert("RGB")
                bg = ImageOps.fit(
                    im_rgb,
                    (1920, 1080),
                    method=Image.Resampling.LANCZOS,
                    centering=(0.5, 0.5),
                )
                bg = bg.filter(ImageFilter.GaussianBlur(radius=30))
                black = Image.new("RGB", (1920, 1080), (0, 0, 0))
                bg = Image.blend(bg, black, 0.40)
                bg.save(out_full, "JPEG", quality=85, optimize=True)
        abs_assets = os.path.abspath(ASSETS_DIR)
        try:
            rel_src = (
                os.path.relpath(out_full, abs_assets).replace("\\", "/")
                if os.path.commonpath([out_full, abs_assets]) == abs_assets
                else out_full
            )
        except ValueError:
            rel_src = out_full
    except Exception as exc:
        log.debug("Gagal membuat blurred backdrop '%s': %s", p, exc)
        return None

    with _cache_lock:
        if len(_blurred_backdrop_cache) >= _MAX_CACHE_ITEMS:
            _blurred_backdrop_cache.pop(next(iter(_blurred_backdrop_cache)))
        _blurred_backdrop_cache[key] = rel_src
    return rel_src


def _build_hero_image(
    abs_path: str,
    source_kind: str,
    content_id: int | None,
    sharp_threshold: int = HERO_MIN_SHARP_EDGE,
    prebuild_backdrop: bool = False,
) -> HeroImage | None:
    dims = get_image_dimensions(abs_path)
    if not dims:
        _warn_once(
            f"corrupt:{abs_path}",
            "File gambar hero tidak dapat dibaca/rusak: %s",
            abs_path,
        )
        return None
    try:
        mtime = os.path.getmtime(abs_path)
    except OSError:
        return None
    w, h = dims
    mode = "cover" if max(w, h) >= sharp_threshold else "blurred-backdrop"
    src = _to_hero_asset_src(abs_path, mtime)
    backdrop_src = None
    if mode == "blurred-backdrop" and prebuild_backdrop:
        backdrop_src = get_or_build_blurred_backdrop(abs_path, content_id=content_id)
    return HeroImage(
        path=abs_path,
        src=src,
        width=w,
        height=h,
        mode=mode,
        source_kind=source_kind,
        mtime=mtime,
        backdrop_src=backdrop_src,
    )


def resolve_hero_image(
    content,
    allow_main_fallback: bool = True,
    sharp_threshold: int = HERO_MIN_SHARP_EDGE,
    prebuild_backdrop: bool = False,
) -> HeroImage | None:
    """Resolver tunggal gambar Hero Carousel:
    1. DB field hero_image jika ada dan file eksis
    2. assets/images/hero/{content_id}.{jpg,jpeg,png,webp} (case-insensitive ext)
    3. Fallback terakhir ke gambar utama konten jika allow_main_fallback=True
    4. Placeholder Tumpal jika allow_main_fallback=True dan tidak ada gambar valid
    """
    if content is None:
        if not allow_main_fallback:
            return None
        ph_rel = get_placeholder_rel("default")
        ph_abs = os.path.join(ASSETS_DIR, ph_rel.replace("/", os.sep))
        mtime = os.path.getmtime(ph_abs) if os.path.isfile(ph_abs) else 0.0
        return HeroImage(
            path=ph_abs,
            src=_to_hero_asset_src(ph_abs, mtime) if os.path.isfile(ph_abs) else ph_rel,
            width=1600,
            height=900,
            mode="placeholder",
            source_kind="placeholder",
            mtime=mtime,
        )

    cid = getattr(content, "id", None)
    kat = getattr(content, "kategori", "default") or "default"

    # 1. DB field hero_image
    hero_img = (getattr(content, "hero_image", "") or "").strip()
    if hero_img:
        resolved = resolve_path(hero_img)
        if resolved:
            built = _build_hero_image(
                resolved,
                "hero_image",
                cid,
                sharp_threshold=sharp_threshold,
                prebuild_backdrop=prebuild_backdrop,
            )
            if built:
                return built
        else:
            tried = hero_img if os.path.isabs(hero_img) else os.path.abspath(os.path.join(ROOT_DIR, hero_img))
            _warn_once(
                f"missing_hero_db:{cid}:{tried}",
                "File hero_image DB untuk id=%s tidak ditemukan: %s",
                cid,
                tried,
            )

    # 2. assets/images/hero/{content_id}.{jpg,jpeg,png,webp}
    folder_file = find_hero_folder_file(cid)
    if folder_file:
        built = _build_hero_image(
            folder_file,
            "hero_folder",
            cid,
            sharp_threshold=sharp_threshold,
            prebuild_backdrop=prebuild_backdrop,
        )
        if built:
            return built

    if not allow_main_fallback:
        return None

    # 3. Fallback terakhir: gambar utama konten
    expected_hero = os.path.abspath(os.path.join(_HERO_DIR, f"{cid}.jpg")) if cid else "<tanpa-id>"
    main_img = (getattr(content, "gambar", "") or "").strip()
    if main_img:
        resolved_main = resolve_path(main_img)
        if resolved_main:
            built = _build_hero_image(
                resolved_main,
                "main_fallback",
                cid,
                sharp_threshold=sharp_threshold,
                prebuild_backdrop=prebuild_backdrop,
            )
            if built:
                _warn_once(
                    f"fallback_main:{cid}",
                    "File hero tidak ditemukan (%s) untuk id=%s; fallback ke gambar utama %s",
                    expected_hero,
                    cid,
                    resolved_main,
                )
                return built
        else:
            tried_main = main_img if os.path.isabs(main_img) else os.path.abspath(os.path.join(ROOT_DIR, main_img))
            _warn_once(
                f"missing_main:{cid}:{tried_main}",
                "File hero (%s) & gambar utama (%s) untuk id=%s tidak ditemukan",
                expected_hero,
                tried_main,
                cid,
            )
    else:
        _warn_once(
            f"missing_hero_only:{cid}",
            "File hero tidak ditemukan (%s) untuk id=%s dan gambar utama kosong",
            expected_hero,
            cid,
        )

    # 4. Placeholder Tumpal
    ph_rel = get_placeholder_rel(kat)
    ph_abs = os.path.join(ASSETS_DIR, ph_rel.replace("/", os.sep))
    mtime = os.path.getmtime(ph_abs) if os.path.isfile(ph_abs) else 0.0
    return HeroImage(
        path=ph_abs,
        src=_to_hero_asset_src(ph_abs, mtime) if os.path.isfile(ph_abs) else ph_rel,
        width=1600,
        height=900,
        mode="placeholder",
        source_kind="placeholder",
        mtime=mtime,
    )


def resolve_hero_source(item) -> str:
    """Wrapper kompatibilitas: kembalikan path file sumber hero (tanpa placeholder)."""
    if item is None:
        return ""
    hero = resolve_hero_image(item, allow_main_fallback=True)
    if hero and hero.source_kind != "placeholder":
        return hero.path
    return ""


def get_hero_display_info(item) -> tuple[str, bool]:
    """Kembalikan (src_aset_relatif, use_blur_contain) untuk HeroCarousel."""
    hero = resolve_hero_image(item, allow_main_fallback=True, prebuild_backdrop=True)
    if hero is None:
        return get_placeholder_rel("default"), False
    return hero.src, (hero.mode == "blurred-backdrop")


def ensure_missing_heroes(items: list | None = None) -> int:
    """Pre-generate blurred backdrop ke assets/cache/hero/ di background tanpa memblokir UI."""
    if items is None:
        from services.content_service import get_all_konten

        items = []
        for kat in KATEGORI_LIST:
            try:
                items.extend(get_all_konten(kat))
            except Exception as exc:
                log.debug("Lewati pre-render hero kategori '%s': %s", kat, exc)

    generated = 0
    for item in items:
        hero = resolve_hero_image(item, allow_main_fallback=False, prebuild_backdrop=False)
        if hero and hero.mode == "blurred-backdrop":
            if get_or_build_blurred_backdrop(hero.path, content_id=getattr(item, "id", None)):
                generated += 1
    return generated


def _resolve_asset_src(path: str, max_side: int) -> str | None:
    """Kembalikan path string relatif terhadap ASSETS_DIR untuk ft.Image.

    - Jika file sudah berada di dalam ASSETS_DIR, berukuran <= max_side, dan tidak
      membutuhkan rotasi EXIF, kembalikan langsung path relatifnya (nol duplikasi).
    - Jika file berada di luar ASSETS_DIR (mis. media/) atau berukuran sangat besar,
      simpan salinan terkompresi di assets/images/placeholder/_cache/ agar dimuat
      secara native dari disk oleh engine Flutter (tanpa overhead bytes WebSocket).
    """
    try:
        mtime = os.path.getmtime(path)
        key = (path, mtime, max_side)
    except OSError:
        return None

    with _cache_lock:
        hit = _path_src_cache.get(key)
    if hit is not None:
        cached_disk = os.path.join(ASSETS_DIR, hit.replace("/", os.sep))
        if os.path.isfile(cached_disk):
            return hit

    abs_assets = os.path.abspath(ASSETS_DIR)
    abs_path = os.path.abspath(path)
    inside_assets = False
    try:
        inside_assets = os.path.commonpath([abs_path, abs_assets]) == abs_assets
    except ValueError:
        inside_assets = False

    try:
        with Image.open(abs_path) as im:
            w, h = im.size
            exif = im.getexif()
            orientation = exif.get(274, 1) if exif else 1
            if inside_assets and max(w, h) <= max_side and orientation in (1, None):
                rel_str = os.path.relpath(abs_path, abs_assets).replace("\\", "/")
                with _cache_lock:
                    _path_src_cache[key] = rel_str
                return rel_str

            im.load()
            im = ImageOps.exif_transpose(im)
            has_alpha = im.mode in ("RGBA", "LA") or (
                im.mode == "P" and "transparency" in im.info
            )
            im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            os.makedirs(_ASSET_CACHE_DIR, exist_ok=True)
            sig = hashlib.sha1(f"{abs_path}:{mtime}:{max_side}".encode()).hexdigest()[:16]
            ext = ".png" if has_alpha else ".jpg"
            out_file = os.path.join(_ASSET_CACHE_DIR, f"{sig}{ext}")
            if not os.path.isfile(out_file):
                if has_alpha:
                    im.convert("RGBA").save(out_file, "PNG", optimize=True)
                else:
                    im.convert("RGB").save(out_file, "JPEG", quality=88)
            rel_cached = f"images/placeholder/_cache/{sig}{ext}"
    except Exception:
        return None

    with _cache_lock:
        if len(_path_src_cache) >= _MAX_CACHE_ITEMS:
            _path_src_cache.pop(next(iter(_path_src_cache)))
        _path_src_cache[key] = rel_cached
    return rel_cached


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
) -> str:
    """Kembalikan src path relatif assets_dir yang valid untuk ft.Image.

    - Bila file gambar di DB ditemukan dan valid: path relatif assets_dir (native & cepat).
    - Bila file kosong, hilang, atau rusak: path placeholder bermotif Tumpal.
    """
    p = resolve_path(rel_path)
    if p:
        asset_rel = _resolve_asset_src(p, max_side)
        if asset_rel:
            return asset_rel
    return get_placeholder_rel(kategori)


def build_tumpal_fallback(kategori: str = "default") -> ft.Control:
    """Kontrol fallback untuk parameter error_content pada ft.Image."""
    return ft.Image(
        src=get_placeholder_rel(kategori),
        fit=ft.BoxFit.COVER,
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
