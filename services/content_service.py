"""services/content_service.py – Query konten dari database lewat db.py."""
from __future__ import annotations
from typing import Any
from services.db import get_db


def get_all_konten(kategori: str) -> list[Any]:
    """Daftar semua objek konten satu kategori."""
    return get_db().daftar(kategori)


def get_konten_by_id(kategori: str, konten_id: int) -> Any | None:
    """Ambil satu konten berdasarkan ID."""
    data = get_db().daftar(kategori)
    for item in data:
        if item.id == konten_id:
            return item
    return None


def search_konten(kata: str) -> list[Any]:
    """Cari konten lintas kategori."""
    return get_db().cari(kata)


def get_terbaru(n: int = 10) -> list[tuple[str, str]]:
    """Daftar (kategori, judul) konten terbaru."""
    return get_db().terbaru(n)


def get_hitung() -> dict[str, int]:
    """Jumlah konten per kategori."""
    return get_db().hitung()


def get_featured(n: int = 6) -> list[Any]:
    """Konten unggulan untuk hero carousel & bento grid.
    Ambil dari semua kategori, urutkan terbaru."""
    from app.config import KATEGORI_LIST
    all_items: list[Any] = []
    for kat in KATEGORI_LIST:
        all_items.extend(get_db().daftar(kat))
    # Urutkan berdasarkan id descending (terbaru dulu)
    all_items.sort(key=lambda x: x.id, reverse=True)
    return all_items[:n]


def login_admin(username: str, password: str) -> tuple[dict | None, str]:
    return get_db().login(username, password)
