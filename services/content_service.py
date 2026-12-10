"""services/content_service.py – Lapisan layanan konten & admin (antara UI dan database).

Seluruh operasi baca maupun tulis (CRUD konten, unggah gambar ke
assets/images/{category_slug}/, kelola akun admin, ubah password, dan media)
wajib melewati modul ini agar UI tidak pernah mengakses database secara langsung.
"""
from __future__ import annotations
import logging
import os
import re
import threading
import time
from typing import Any
from urllib.parse import parse_qs, urlparse

from database import KATEGORI, KELAS, buka_file
from services.db import DatabaseUnavailableError, get_db
from services.image_service import (
    copy_hero_image_to_assets,
    copy_image_to_category,
    get_image_dimensions,
    resolve_path,
)

log = logging.getLogger("bengkalis.content")

__all__ = [
    "DatabaseUnavailableError",
    "clear_cache",
    "extract_youtube_id",
    "normalize_youtube_url",
    "get_kategori_meta",
    "get_all_konten",
    "list_all_konten",
    "get_konten_by_id",
    "search_konten",
    "get_terbaru",
    "get_hitung",
    "get_featured",
    "get_hero_featured",
    "get_hero_slides",
    "select_hero_items",
    "select_hero_slides",
    "create_konten",
    "update_konten",
    "delete_konten",
    "play_konten_video",
    "login_admin",
    "change_admin_password",
    "update_admin_profile",
    "list_admins",
    "save_admin_account",
    "list_media_files",
    "upload_media_files",
    "delete_media_file",
    "open_external_media",
]

CACHE_TTL_SEC = 20

_cache: dict[str, tuple[float, Any]] = {}
_cache_lock = threading.Lock()


def clear_cache() -> None:
    """Buang seluruh cache konten (dipanggil otomatis setelah create/update/delete)."""
    with _cache_lock:
        _cache.clear()


def _cached(key: str, loader):
    now = time.monotonic()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_TTL_SEC:
            return hit[1]
    value = loader()
    with _cache_lock:
        _cache[key] = (time.monotonic(), value)
    return value


def get_kategori_meta() -> dict[str, dict[str, Any]]:
    """Kembalikan metadata kategori beserta definisi kolom tambahan."""
    return KATEGORI


def get_all_konten(kategori: str) -> list[Any]:
    """Daftar semua objek konten satu kategori."""
    return list(_cached(f"daftar:{kategori}", lambda: get_db().daftar(kategori)))


def list_all_konten(kata: str = "", kategori: str = "") -> list[Any]:
    """Ambil daftar konten dengan filter pencarian dan kategori (untuk tabel Admin)."""
    q = (kata or "").strip().lower()
    kat_filter = (kategori or "").strip()
    categories = [kat_filter] if (kat_filter and kat_filter in KATEGORI) else list(KATEGORI.keys())

    results: list[Any] = []
    for kat in categories:
        items = get_all_konten(kat)
        for it in items:
            if q:
                haystack = f"{it.judul} {it.deskripsi} {it.ringkas()}".lower()
                if q not in haystack:
                    continue
            results.append(it)
    results.sort(key=lambda x: x.id or 0, reverse=True)
    return results


def get_konten_by_id(kategori: str, konten_id: int) -> Any | None:
    """Ambil satu konten berdasarkan kategori dan ID."""
    for item in get_all_konten(kategori):
        if item.id == konten_id:
            return item
    return None


def search_konten(kata: str) -> list[Any]:
    """Cari konten lintas kategori."""
    kata = (kata or "").strip()
    if not kata:
        return []
    return get_db().cari(kata)


def get_terbaru(n: int = 10) -> list[tuple[str, str]]:
    """Daftar (kategori, judul) konten terbaru."""
    return get_db().terbaru(n)


def get_hitung() -> dict[str, int]:
    """Jumlah konten per kategori."""
    return dict(_cached("hitung", lambda: get_db().hitung()))


def get_featured(n: int = 6) -> list[Any]:
    """Konten unggulan untuk bento grid (terbaru dulu)."""
    from app.config import KATEGORI_LIST

    all_items: list[Any] = []
    for kat in KATEGORI_LIST:
        all_items.extend(get_all_konten(kat))
    all_items.sort(key=lambda x: x.id or 0, reverse=True)
    return all_items[:n]


_last_hero_signature: tuple | None = None


def _order_hero_candidates(items: list[Any], hero_order: list[int]) -> list[Any]:
    """Urutkan kandidat hero berdasarkan HERO_ORDER (jika ada), lalu id menaik."""
    order_pos = {cid: idx for idx, cid in enumerate(hero_order)}
    return sorted(
        items,
        key=lambda it: (
            0 if getattr(it, "id", None) in order_pos else 1,
            order_pos.get(getattr(it, "id", None), 0),
            getattr(it, "id", 0) or 0,
        ),
    )


def select_hero_slides(
    items: list[Any] | None = None,
    max_items: int | None = None,
    precache: bool = True,
) -> tuple[list[tuple[Any, Any]], str]:
    """Bangun daftar slide Hero Carousel hingga HERO_MAX_ITEMS dengan variasi kategori.

    - Mengutamakan keberagaman kategori (round-robin antar kategori) serta urutan HERO_ORDER.
    - Memakai gambar utama konten langsung (atau assets/images/hero/{id}.<ext> jika ada).
    - Tidak pernah membuang slide karena resolusi; fallback ke placeholder Tumpal bila file hilang.
    """
    global _last_hero_signature
    from app.config import HERO_MAX_ITEMS, HERO_ORDER, KATEGORI_LIST, ROOT_DIR
    from services.image_service import (
        HeroImage,
        compute_hero_frame_size,
        ensure_missing_heroes,
        get_or_build_blurred_backdrop,
        resolve_hero_image,
    )

    limit = HERO_MAX_ITEMS if max_items is None else max_items
    if items is None:
        all_items: list[Any] = []
        for kat in KATEGORI_LIST:
            all_items.extend(get_all_konten(kat))
    else:
        all_items = list(items)

    order_set = set(HERO_ORDER)
    ordered_explicit = _order_hero_candidates(
        [it for it in all_items if getattr(it, "id", None) in order_set],
        list(HERO_ORDER),
    )

    # Resolusi HeroImage untuk semua kandidat agar tidak pernah skip resolusi & bisa prioritas non-placeholder
    resolved_map: dict[int, HeroImage] = {}
    for it in all_items:
        hero = resolve_hero_image(it, allow_main_fallback=True, prebuild_backdrop=False)
        if hero is not None:
            resolved_map[id(it)] = hero

    selected_slides: list[tuple[Any, HeroImage]] = []
    used_item_ids: set[int] = set()

    def _add_item(it: Any) -> bool:
        if id(it) in used_item_ids or (limit > 0 and len(selected_slides) >= limit):
            return False
        h = resolved_map.get(id(it))
        if h is None:
            return False
        selected_slides.append((it, h))
        used_item_ids.add(id(it))
        return True

    if limit > 0:
        for it in ordered_explicit:
            _add_item(it)
            if len(selected_slides) >= limit:
                break

    if limit > 0 and len(selected_slides) < limit:
        # Kelompokkan sisa item per kategori, urutkan: hero override -> foto asli -> placeholder, lalu id
        by_kat: dict[str, list[Any]] = {}
        for it in all_items:
            if id(it) in used_item_ids:
                continue
            kat = getattr(it, "kategori", "") or "default"
            by_kat.setdefault(kat, []).append(it)

        def _item_rank(it: Any) -> tuple[int, int]:
            h = resolved_map.get(id(it))
            if h is None or h.source_kind == "placeholder":
                tier = 2
            elif h.source_kind in ("hero_image", "hero_folder"):
                tier = 0
            else:
                tier = 1
            return (tier, getattr(it, "id", 0) or 0)

        for kat_items in by_kat.values():
            kat_items.sort(key=_item_rank)

        kat_order = [k for k in KATEGORI_LIST if k in by_kat] + [
            k for k in by_kat if k not in KATEGORI_LIST
        ]
        idx_per_kat = {k: 0 for k in kat_order}
        progressed = True
        while len(selected_slides) < limit and progressed:
            progressed = False
            for k in kat_order:
                if len(selected_slides) >= limit:
                    break
                lst = by_kat[k]
                pos = idx_per_kat[k]
                if pos < len(lst):
                    _add_item(lst[pos])
                    idx_per_kat[k] = pos + 1
                    progressed = True

    if not selected_slides:
        ph = resolve_hero_image(None, allow_main_fallback=True)
        if ph is not None:
            selected_slides.append((None, ph))

    cats = {getattr(it, "kategori", None) for it, _ in selected_slides if it is not None}
    override_cnt = sum(1 for _, h in selected_slides if h.source_kind in ("hero_image", "hero_folder"))
    ph_cnt = sum(1 for _, h in selected_slides if h.source_kind == "placeholder")
    main_cnt = len(selected_slides) - override_cnt - ph_cnt
    summary = (
        f"hero: {len(selected_slides)} slides ({len(cats)} categories, "
        f"{override_cnt} override, {main_cnt} main, {ph_cnt} placeholder)"
    )

    sig = tuple(
        (getattr(it, "id", None), h.path, h.mtime, h.mode, h.source_kind)
        for it, h in selected_slides
    )
    if sig != _last_hero_signature:
        _last_hero_signature = sig
        lines = []
        for idx, (item, hero) in enumerate(selected_slides, start=1):
            try:
                rel_path = os.path.relpath(hero.path, ROOT_DIR).replace("\\", "/")
            except ValueError:
                rel_path = hero.path
            fw, fh = compute_hero_frame_size(hero.width, hero.height, 540, 340)
            lines.append(
                f"hero[{idx}] id={getattr(item, 'id', None)} -> {rel_path} "
                f"({hero.width}x{hero.height}, frame={fw}x{fh})"
            )
        lines.append(summary)
        log.info("\n".join(lines))

    # Pre-generate blurred backdrop di background thread agar tidak memblokir UI
    if precache and selected_slides:
        real_slides = [(it, h) for it, h in selected_slides if h.mode != "placeholder"]
        if real_slides:
            if selected_slides[0][1].mode != "placeholder":
                first_it, first_h = selected_slides[0]
                bg_src = get_or_build_blurred_backdrop(
                    first_h.path, content_id=getattr(first_it, "id", None)
                )
                if bg_src:
                    selected_slides[0] = (
                        first_it,
                        HeroImage(
                            path=first_h.path,
                            src=first_h.src,
                            width=first_h.width,
                            height=first_h.height,
                            mode=first_h.mode,
                            source_kind=first_h.source_kind,
                            mtime=first_h.mtime,
                            backdrop_src=bg_src,
                        ),
                    )
            rest_items = [it for it, _ in real_slides if it is not None]
            if rest_items:
                threading.Thread(
                    target=ensure_missing_heroes,
                    args=(rest_items,),
                    name="hero-backdrop-precache",
                    daemon=True,
                ).start()

    return selected_slides, summary


def select_hero_items(
    items: list[Any] | None = None,
    max_items: int | None = None,
    precache: bool = True,
) -> tuple[list[Any], str]:
    """Wrapper kompatibilitas: kembalikan (list_item, summary)."""
    slides, summary = select_hero_slides(
        items=items,
        max_items=max_items,
        precache=precache,
    )
    return [it for it, _ in slides], summary


def get_hero_slides(max_items: int | None = None) -> list[tuple[Any, Any]]:
    """Ambil daftar (item, HeroImage) terbaru untuk Hero Carousel (hot-reload friendly)."""
    slides, _summary = select_hero_slides(max_items=max_items, precache=True)
    return slides


def get_hero_featured(max_items: int | None = None) -> list[Any]:
    """Ambil maksimal HERO_MAX_ITEMS konten untuk Hero Carousel."""
    selected, _summary = select_hero_items(max_items=max_items, precache=True)
    return selected


def _prepare_gallery_paths(
    kategori: str,
    main_image: str,
    extra_images: list[str] | None,
) -> list[str]:
    """Salin gambar baru ke assets/images/{category_slug}/ dan susun daftar galeri unik."""
    raw_list: list[str] = []
    if main_image and main_image.strip():
        raw_list.append(main_image.strip())
    for img in extra_images or []:
        if img and img.strip() and img.strip() not in raw_list:
            raw_list.append(img.strip())

    saved_paths: list[str] = []
    for p in raw_list:
        # Abaikan path placeholder relatif lama dari DB apabila file fisiknya belum diletakkan
        norm_p = p.replace("\\", "/")
        if not os.path.isabs(p) and norm_p.startswith(("assets/images/", "media/")) and not resolve_path(p):
            continue
        rel = copy_image_to_category(p, kategori)
        if rel and rel not in saved_paths:
            saved_paths.append(rel)
    return saved_paths


_YT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_VIDEO_EXTS = (".mp4", ".avi", ".mkv", ".mov", ".webm", ".flv", ".wmv", ".m4v")


def extract_youtube_id(url: str | None) -> str:
    """Ambil ID video YouTube (11 karakter) dari berbagai format URL YouTube."""
    if not url:
        return ""
    u = str(url).strip()
    if not u.lower().startswith(("http://", "https://")):
        return ""
    parsed = urlparse(u)
    host = parsed.netloc.lower().split(":")[0]
    candidate = ""
    if host in ("youtu.be", "www.youtu.be"):
        candidate = parsed.path.lstrip("/").split("/")[0]
    elif host.endswith(("youtube.com", "youtube-nocookie.com")):
        if parsed.path == "/watch":
            candidate = parse_qs(parsed.query).get("v", [""])[0]
        else:
            m = re.match(r"^/(?:embed|shorts|v|live)/([^/?&#]+)", parsed.path)
            if m:
                candidate = m.group(1)
    return candidate if _YT_ID_RE.match(candidate) else ""


def normalize_youtube_url(url: str | None) -> str:
    """Validasi dan normalisasi tautan YouTube ke format https://www.youtube.com/watch?v=<ID>."""
    cleaned = (url or "").strip()
    if not cleaned:
        return ""
    yt_id = extract_youtube_id(cleaned)
    if not yt_id:
        raise ValueError(
            "Video kesenian tidak disimpan di lokal. Masukkan link YouTube yang valid "
            "(contoh: https://www.youtube.com/watch?v=... atau https://youtu.be/...)."
        )
    return f"https://www.youtube.com/watch?v={yt_id}"


def _parse_extra_fields(kategori: str, extra_raw: dict[str, Any] | None) -> dict[str, Any]:
    """Validasi dan normalisasi atribut khusus per kategori."""
    if kategori not in KATEGORI:
        raise ValueError(f"Kategori '{kategori}' tidak valid.")
    raw = extra_raw or {}
    parsed: dict[str, Any] = {}

    for col_name, col_label, col_type in KATEGORI[kategori]["kolom"]:
        val = raw.get(col_name)
        text_val = "" if val is None else str(val).strip()
        if col_type == "int":
            if text_val == "":
                parsed[col_name] = None
            else:
                try:
                    parsed[col_name] = int(text_val)
                except ValueError as exc:
                    raise ValueError(f"{col_label} harus berupa angka bulat.") from exc
        elif col_type == "video":
            # Video kesenian wajib berupa link YouTube (tidak pernah disalin/disimpan lokal)
            parsed[col_name] = normalize_youtube_url(text_val)
        else:
            parsed[col_name] = text_val
    return parsed


def _prepare_hero_path(hero_image: str) -> str:
    """Salin gambar hero kustom ke assets/images/hero/ bila ada dan valid."""
    cleaned = (hero_image or "").strip()
    if not cleaned:
        return ""
    norm_p = cleaned.replace("\\", "/")
    if not os.path.isabs(cleaned) and norm_p.startswith(("assets/images/", "media/")) and not resolve_path(cleaned):
        return ""
    return copy_hero_image_to_assets(cleaned)


def create_konten(
    kategori: str,
    judul: str,
    deskripsi: str,
    main_image: str = "",
    extra_images: list[str] | None = None,
    extra_fields: dict[str, Any] | None = None,
    hero_image: str = "",
) -> Any:
    """Buat konten baru, salin gambar ke assets/images/{kategori}/, generate hero, dan simpan ke DB."""
    judul_clean = (judul or "").strip()
    desk_clean = (deskripsi or "").strip()
    if not judul_clean:
        raise ValueError("Judul konten wajib diisi.")
    if kategori not in KATEGORI:
        raise ValueError("Kategori wajib dipilih.")
    if not desk_clean:
        raise ValueError("Deskripsi / cerita konten wajib diisi.")

    galeri_saved = _prepare_gallery_paths(kategori, main_image, extra_images)
    hero_saved = _prepare_hero_path(hero_image)
    extra_parsed = _parse_extra_fields(kategori, extra_fields)
    cover = galeri_saved[0] if galeri_saved else ""

    cls = KELAS[kategori]
    obj = cls(
        None,
        judul_clean,
        desk_clean,
        cover,
        galeri=galeri_saved,
        hero_image=hero_saved,
        **extra_parsed,
    )
    db = get_db()
    db.tambah(obj)
    clear_cache()
    return obj


def update_konten(
    konten_id: int,
    kategori: str,
    judul: str,
    deskripsi: str,
    main_image: str = "",
    extra_images: list[str] | None = None,
    extra_fields: dict[str, Any] | None = None,
    old_kategori: str | None = None,
    hero_image: str = "",
) -> Any:
    """Perbarui konten yang sudah ada (mendukung pergantian kategori & gambar hero)."""
    if not konten_id:
        raise ValueError("ID konten tidak valid untuk pembaruan.")
    judul_clean = (judul or "").strip()
    desk_clean = (deskripsi or "").strip()
    if not judul_clean:
        raise ValueError("Judul konten wajib diisi.")
    if kategori not in KATEGORI:
        raise ValueError("Kategori wajib dipilih.")
    if not desk_clean:
        raise ValueError("Deskripsi / cerita konten wajib diisi.")

    galeri_saved = _prepare_gallery_paths(kategori, main_image, extra_images)
    hero_saved = _prepare_hero_path(hero_image)
    extra_parsed = _parse_extra_fields(kategori, extra_fields)
    cover = galeri_saved[0] if galeri_saved else ""

    cls = KELAS[kategori]
    obj = cls(
        konten_id,
        judul_clean,
        desk_clean,
        cover,
        galeri=galeri_saved,
        hero_image=hero_saved,
        **extra_parsed,
    )
    db = get_db()

    # Jika kategori berubah, pindahkan baris subtabel dalam satu transaksi
    if old_kategori and old_kategori != kategori and old_kategori in KATEGORI:
        cur = db._get_cursor()
        try:
            cur.execute(f"DELETE FROM {old_kategori} WHERE konten_id=%s", (konten_id,))
            kol = [c for c, _, _ in KATEGORI[kategori]["kolom"]]
            placeholders = ", ".join(["%s"] * (len(kol) + 1))
            cur.execute(
                f"INSERT INTO {kategori}(konten_id, {', '.join(kol)}) VALUES ({placeholders})",
                [konten_id] + [extra_parsed.get(c) for c in kol],
            )
            db.conn.commit()
        except Exception:
            db.conn.rollback()
            raise
        finally:
            cur.close()

    db.ubah(obj)
    clear_cache()
    return obj


def delete_konten(konten_id: int) -> None:
    """Hapus konten berdasarkan ID dan bersihkan cache."""
    if not konten_id:
        raise ValueError("ID konten tidak valid.")
    get_db().hapus(konten_id)
    clear_cache()


def play_konten_video(item: Any) -> None:
    """Putar video kesenian menggunakan helper database."""
    if hasattr(item, "putarVideo"):
        item.putarVideo(get_db())


# ── Admin Auth & Pengaturan Akun
def login_admin(username: str, password: str) -> tuple[dict | None, str]:
    """Login admin. Mengembalikan (admin|None, pesan_error)."""
    if not username or not password:
        return None, "Username dan password wajib diisi."
    try:
        return get_db().login(username, password)
    except DatabaseUnavailableError as e:
        return None, f"Database tidak tersedia: {e}"
    except Exception as e:
        return None, f"Gagal memproses login: {e}"


def change_admin_password(
    admin_id: int,
    old_pw: str,
    new_pw: str,
    confirm_pw: str,
) -> None:
    """Ubah password admin dengan validasi password lama, baru, dan konfirmasi."""
    if not old_pw:
        raise ValueError("Password lama wajib diisi.")
    if not new_pw:
        raise ValueError("Password baru wajib diisi.")
    if len(new_pw) < 6:
        raise ValueError("Password baru minimal 6 karakter.")
    if new_pw != confirm_pw:
        raise ValueError("Konfirmasi password baru tidak sama.")
    get_db().ubah_password(admin_id, old_pw, new_pw)


def update_admin_profile(
    admin_id: int,
    username: str,
    nama_lengkap: str,
    status: str = "aktif",
) -> dict[str, Any]:
    """Perbarui username dan nama lengkap akun admin aktif."""
    u = (username or "").strip()
    n = (nama_lengkap or "").strip()
    if not u or not n:
        raise ValueError("Username dan nama lengkap wajib diisi.")
    get_db().ubah_admin(admin_id, u, n, status)
    return {"id": admin_id, "username": u, "nama_lengkap": n, "status": status}


def list_admins() -> list[dict[str, Any]]:
    """Daftar seluruh akun admin."""
    return get_db().daftar_admin()


def save_admin_account(
    username: str,
    nama_lengkap: str,
    status: str = "aktif",
    password: str = "",
    edit_id: int | None = None,
    current_admin_id: int | None = None,
) -> None:
    """Tambah atau ubah akun pengurus/admin."""
    u = (username or "").strip()
    n = (nama_lengkap or "").strip()
    db = get_db()
    if edit_id:
        if current_admin_id and edit_id == current_admin_id and status == "nonaktif":
            raise ValueError("Anda tidak dapat menonaktifkan akun yang sedang digunakan.")
        db.ubah_admin(edit_id, u, n, status, password)
    else:
        db.tambah_admin(u, n, password, status)


# ── Kelola Media
def list_media_files() -> list[dict[str, Any]]:
    """Daftar file media beserta ukuran dan jumlah pemakaian."""
    db = get_db()
    from app.config import MEDIA_DIR

    items: list[dict[str, Any]] = []
    for nama in db.daftar_media():
        full_p = os.path.join(MEDIA_DIR, nama)
        size_kb = (os.path.getsize(full_p) / 1024.0) if os.path.isfile(full_p) else 0.0
        used = db.pemakaian_media(nama)
        is_video = nama.lower().endswith((".mp4", ".avi", ".mkv", ".mov", ".webm"))
        items.append(
            {
                "name": nama,
                "rel_path": f"assets/images/uploads/{nama}",
                "full_path": full_p,
                "size_kb": size_kb,
                "used_count": used,
                "is_video": is_video,
            }
        )
    return items


def upload_media_files(paths: list[str]) -> list[str]:
    """Unggah/salin file gambar ke folder media/ (menolak file video agar hemat storage)."""
    db = get_db()
    saved: list[str] = []
    for p in paths:
        if not p:
            continue
        if p.lower().endswith(_VIDEO_EXTS):
            raise ValueError(
                "File video tidak boleh disimpan di penyimpanan lokal. Gunakan link YouTube pada form Kesenian."
            )
        saved.append(db.simpan_media(p))
    clear_cache()
    return saved


def delete_media_file(nama: str) -> None:
    """Hapus file dari folder media/ dan lepaskan referensinya di DB."""
    get_db().hapus_media(nama)
    clear_cache()


def open_external_media(path: str) -> None:
    """Buka file atau URL media menggunakan aplikasi sistem."""
    buka_file(path)
