"""services/db.py – Singleton wrapper untuk database.Database (MySQL)."""
from __future__ import annotations
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database as _Database, DatabaseUnavailableError  # noqa: E402

__all__ = ["get_db", "close_db", "DatabaseUnavailableError"]

_instance: _Database | None = None
_lock = threading.Lock()


def get_db() -> _Database:
    """Kembalikan instance Database singleton; buat jika belum ada.

    Dilempar DatabaseUnavailableError (pesan jelas) bila MySQL tidak bisa
    dihubungi. Percobaan berikutnya akan mencoba menyambung ulang.
    """
    global _instance
    if _instance is None:
        with _lock:
            if _instance is None:
                _instance = _Database()
    return _instance


def close_db() -> None:
    """Tutup koneksi (milik thread pemanggil) saat aplikasi ditutup."""
    global _instance
    with _lock:
        if _instance is not None:
            c = getattr(_instance._local, "conn", None)
            if c is not None:
                try:
                    c.close()
                except Exception:
                    pass
                _instance._local.conn = None
        _instance = None
