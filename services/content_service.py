"""services/content_service.py – Lapisan layanan konten & admin (antara UI dan database).

Seluruh operasi baca maupun tulis (CRUD konten, unggah gambar ke
assets/images/{category_slug}/, kelola akun admin, ubah password, dan media)
wajib melewati modul ini agar UI tidak pernah mengakses database secara langsung.
"""
from __future__ import annotations
import os
import threading
import time
from typing import Any

from database import KATEGORI, KELAS, buka_file
from services.db import DatabaseUnavailableError, get_db
from services.image_service import copy_image_to_category, resolve_path

__all__ = [
    "DatabaseUnavailableError",
    "clear_cache",
    "get_kategori_meta",
    "get_all_konten",
    "list_all_konten",
    "get_konten_by_id",
    "search_konten",
    "get_terbaru",
    "get_hitung",
    "get_featured",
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
    """Konten unggulan untuk hero carousel & bento grid (terbaru dulu)."""
    from app.config import KATEGORI_LIST

    all_items: list[Any] = []
    for kat in KATEGORI_LIST:
        all_items.extend(get_all_konten(kat))
    all_items.sort(key=lambda x: x.id or 0, reverse=True)
    return all_items[:n]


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
        rel = copy_image_to_category(p, kategori)
        if rel and rel not in saved_paths:
            saved_paths.append(rel)
    return saved_paths


def _parse_extra_fields(kategori: str, extra_raw: dict[str, Any] | None) -> dict[str, Any]:
    """Validasi dan normalisasi atribut khusus per kategori."""
    if kategori not in KATEGORI:
        raise ValueError(f"Kategori '{kategori}' tidak valid.")
    raw = extra_raw or {}
    parsed: dict[str, Any] = {}
    db = get_db()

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
            if text_val and not text_val.lower().startswith(("http://", "https://")):
                resolved = resolve_path(text_val)
                if resolved:
                    text_val = db.simpan_media(resolved)
                else:
                    raise FileNotFoundError(f"File video tidak ditemukan: {text_val}")
            parsed[col_name] = text_val
        else:
            parsed[col_name] = text_val
    return parsed


def create_konten(
    kategori: str,
    judul: str,
    deskripsi: str,
    main_image: str = "",
    extra_images: list[str] | None = None,
    extra_fields: dict[str, Any] | None = None,
) -> Any:
    """Buat konten baru, salin gambar ke assets/images/{kategori}/, dan simpan ke DB."""
    judul_clean = (judul or "").strip()
    desk_clean = (deskripsi or "").strip()
    if not judul_clean:
        raise ValueError("Judul konten wajib diisi.")
    if kategori not in KATEGORI:
        raise ValueError("Kategori wajib dipilih.")
    if not desk_clean:
        raise ValueError("Deskripsi / cerita konten wajib diisi.")

    galeri_saved = _prepare_gallery_paths(kategori, main_image, extra_images)
    extra_parsed = _parse_extra_fields(kategori, extra_fields)
    cover = galeri_saved[0] if galeri_saved else ""

    cls = KELAS[kategori]
    obj = cls(
        None,
        judul_clean,
        desk_clean,
        cover,
        galeri=galeri_saved,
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
) -> Any:
    """Perbarui konten yang sudah ada (mendukung pergantian kategori)."""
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
    extra_parsed = _parse_extra_fields(kategori, extra_fields)
    cover = galeri_saved[0] if galeri_saved else ""

    cls = KELAS[kategori]
    obj = cls(
        konten_id,
        judul_clean,
        desk_clean,
        cover,
        galeri=galeri_saved,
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
                "full_path": full_p,
                "size_kb": size_kb,
                "used_count": used,
                "is_video": is_video,
            }
        )
    return items


def upload_media_files(paths: list[str]) -> list[str]:
    """Unggah/salin file ke folder media/."""
    db = get_db()
    saved: list[str] = []
    for p in paths:
        if p:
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
