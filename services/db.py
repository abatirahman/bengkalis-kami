"""services/db.py – Singleton wrapper untuk database.Database (MySQL)."""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database as _Database

_instance: _Database | None = None


def get_db() -> _Database:
    """Kembalikan instance Database singleton; buat jika belum ada."""
    global _instance
    if _instance is None:
        _instance = _Database()
    return _instance


def close_db() -> None:
    """Tutup koneksi saat aplikasi ditutup."""
    global _instance
    if _instance is not None:
        try:
            _instance.conn.close()
        except Exception:
            pass
        _instance = None
