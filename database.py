"""database.py - Lapisan data & model OOP aplikasi "Bengkalis Kami".

Skema mengikuti rancangan database (phpMyAdmin):
    admin(id, username, password, nama_lengkap, status)
    konten(id, judul, deskripsi, gambar)
    sejarah(konten_id, tahun_peristiwa)
    makanan_khas(konten_id, bahan_utama)
    pakaian_adat(konten_id, daerah_asal)
    kesenian(konten_id, jenis_kesenian, path_video)
    tradisi(konten_id, waktu_pelaksanaan)

Koneksi menggunakan MySQL/MariaDB (mysql-connector-python).
"""
import hashlib
import os
import secrets
import shutil
import subprocess
import sys
import threading
import webbrowser

import mysql.connector
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEDIA_DIR = os.path.join(BASE_DIR, "assets", "images", "uploads")

load_dotenv(os.path.join(BASE_DIR, ".env"))


def _load_db_config() -> dict:
    """Muat konfigurasi koneksi MySQL dari environment variable / .env tanpa default kredensial."""
    required_non_empty = ("BK_DB_HOST", "BK_DB_PORT", "BK_DB_USER", "BK_DB_NAME")
    missing = [k for k in required_non_empty if not os.environ.get(k, "").strip()]
    if os.environ.get("BK_DB_PASSWORD") is None:
        missing.append("BK_DB_PASSWORD")
    if missing:
        raise RuntimeError(
            "Konfigurasi database belum lengkap. Environment variable berikut wajib diisi "
            f"(salin .env.example menjadi .env): {', '.join(missing)}"
        )
    try:
        port = int(os.environ["BK_DB_PORT"].strip())
    except ValueError as err:
        raise RuntimeError(
            f"BK_DB_PORT harus berupa angka port yang valid, diterima: {os.environ['BK_DB_PORT']!r}"
        ) from err
    return {
        "host": os.environ["BK_DB_HOST"].strip(),
        "port": port,
        "user": os.environ["BK_DB_USER"].strip(),
        "password": os.environ["BK_DB_PASSWORD"],
        "database": os.environ["BK_DB_NAME"].strip(),
        "connection_timeout": 5,
    }


DB_CONFIG = _load_db_config()
_LOCAL_SOCK = os.environ.get(
    "BK_DB_SOCKET", os.path.join(BASE_DIR, ".testdb", "mysql.sock")
)


class DatabaseUnavailableError(RuntimeError):
    """Dilempar saat server MySQL tidak bisa dihubungi / database tidak siap."""


def _connect_with_db_creation(cfg: dict):
    """Hubungkan ke MySQL; buat database secara otomatis bila belum ada (errno 1049)."""
    try:
        return mysql.connector.connect(**cfg)
    except mysql.connector.Error as e:
        if getattr(e, "errno", None) != 1049:  # 1049 = unknown database
            raise
        nama = cfg.pop("database")
        tmp = mysql.connector.connect(**cfg)
        cur = tmp.cursor()
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{nama}` CHARACTER SET utf8mb4")
        cur.close()
        tmp.close()
        return mysql.connector.connect(database=nama, **cfg)


def _koneksi_baru():
    """Buka koneksi MySQL baru; buat database bila belum ada.
    Jika TCP gagal dan terdapat socket lokal (.testdb/mysql.sock), gunakan unix_socket.
    Error koneksi dibungkus DatabaseUnavailableError dengan pesan yang jelas."""
    cfg = dict(DB_CONFIG)
    if os.environ.get("BK_DB_SOCKET") and os.path.exists(_LOCAL_SOCK):
        sock_cfg = {
            "unix_socket": _LOCAL_SOCK,
            "user": cfg["user"],
            "password": cfg["password"],
            "database": cfg["database"],
        }
        try:
            return _connect_with_db_creation(sock_cfg)
        except mysql.connector.Error:
            pass
    try:
        return _connect_with_db_creation(dict(cfg))
    except mysql.connector.Error as tcp_err:
        if os.path.exists(_LOCAL_SOCK):
            for pw in (cfg["password"], ""):
                try:
                    sock_cfg = {
                        "unix_socket": _LOCAL_SOCK,
                        "user": cfg["user"],
                        "password": pw,
                        "database": cfg["database"],
                    }
                    return _connect_with_db_creation(sock_cfg)
                except mysql.connector.Error:
                    continue
        raise DatabaseUnavailableError(
            f"Tidak bisa terhubung ke MySQL di {DB_CONFIG['host']}:{DB_CONFIG['port']} "
            f"(database '{DB_CONFIG['database']}', user '{DB_CONFIG['user']}'): {tcp_err}"
        ) from tcp_err

# tipe kolom: str = teks pendek, int = angka, text = teks panjang, video = URL video YouTube
KATEGORI = {
    "sejarah": {"label": "Sejarah", "kolom": [("tahun_peristiwa", "Tahun Peristiwa", "int")]},
    "makanan_khas": {"label": "Makanan Khas", "kolom": [("bahan_utama", "Bahan Utama", "text")]},
    "pakaian_adat": {"label": "Pakaian Adat", "kolom": [("daerah_asal", "Daerah Asal", "str")]},
    "kesenian": {
        "label": "Kesenian",
        "kolom": [("jenis_kesenian", "Jenis Kesenian", "str"), ("path_video", "Link Video YouTube", "video")],
    },
    "tradisi": {"label": "Tradisi", "kolom": [("waktu_pelaksanaan", "Waktu Pelaksanaan", "str")]},
}


def buka_file(path):
    """Buka file/URL dengan aplikasi bawaan sistem (dipakai untuk memutar video)."""
    if str(path).lower().startswith(("http://", "https://")):
        webbrowser.open(path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


# ----------------------------------------------------------------- MODEL OOP
class Konten:
    """Class induk semua konten budaya."""

    kategori = ""

    def __init__(self, id, judul, deskripsi, gambar, galeri=None, hero_image="", **extra):
        self.id = id
        self.judul = judul
        self.deskripsi = deskripsi or ""
        # galeri = daftar foto; gambar = foto pertama (sampul)
        self.galeri = [g for g in (galeri or []) if g] or ([gambar] if gambar else [])
        self.gambar = self.galeri[0] if self.galeri else ""
        self.hero_image = hero_image or ""
        self.extra = extra

    def tampilkan(self):
        return self.deskripsi

    def ringkas(self):
        for nilai in self.extra.values():
            return str("-" if nilai in (None, "") else nilai)[:24]
        return ""

    def simpanKeDatabase(self, db):
        if self.id:
            db.ubah(self)
        else:
            db.tambah(self)
        return self.id


class Sejarah(Konten):
    kategori = "sejarah"

    def tampilkanWaktunya(self):
        tahun = self.extra.get("tahun_peristiwa")
        return f"Tahun peristiwa: {tahun if tahun else '-'}"

    def tampilkan(self):
        return f"{self.tampilkanWaktunya()}\n\n{self.deskripsi}"


class MakananKhas(Konten):
    kategori = "makanan_khas"

    def tampilkanResep(self):
        return f"Bahan utama:\n{self.extra.get('bahan_utama') or '-'}"

    def tampilkan(self):
        return f"{self.deskripsi}\n\n{self.tampilkanResep()}"


class PakaianAdat(Konten):
    kategori = "pakaian_adat"

    def tampilkanMaknaSimbol(self):
        return f"Daerah asal: {self.extra.get('daerah_asal') or '-'}"

    def tampilkan(self):
        return f"{self.tampilkanMaknaSimbol()}\n\n{self.deskripsi}"


class Kesenian(Konten):
    kategori = "kesenian"

    def putarVideo(self, db=None):
        url = (self.extra.get("path_video") or "").strip()
        if not url:
            raise ValueError("Link video YouTube belum diisi untuk kesenian ini.")
        if not url.lower().startswith(("http://", "https://")):
            raise ValueError(
                "Video kesenian tidak disimpan di lokal. Silakan isi link YouTube melalui Panel Admin."
            )
        buka_file(url)

    def tampilkan(self):
        return f"Jenis kesenian: {self.extra.get('jenis_kesenian') or '-'}\n\n{self.deskripsi}"


class Tradisi(Konten):
    kategori = "tradisi"

    def tampilkanJadwal(self):
        return f"Waktu pelaksanaan: {self.extra.get('waktu_pelaksanaan') or '-'}"

    def tampilkan(self):
        return f"{self.tampilkanJadwal()}\n\n{self.deskripsi}"


KELAS = {c.kategori: c for c in (Sejarah, MakananKhas, PakaianAdat, Kesenian, Tradisi)}


# ------------------------------------------------------------------ PASSWORD
def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100_000).hex()
    return f"{salt}${h}"


def cek_password(password, tersimpan):
    try:
        salt, _ = tersimpan.split("$", 1)
    except ValueError:
        return False
    return secrets.compare_digest(hash_password(password, salt), tersimpan)


# ------------------------------------------------------------------ DATABASE
class Database:
    """Kelas akses database MySQL/MariaDB untuk aplikasi Bengkalis Kami."""

    def __init__(self):
        os.makedirs(MEDIA_DIR, exist_ok=True)
        self._local = threading.local()   # satu koneksi per thread
        self._pastikan_skema()
        self._pastikan_kolom_hero()
        self._pastikan_tabel_galeri()
        self._migrasi_galeri()
        self._isi_awal()

    @property
    def conn(self):
        """Koneksi milik thread pemanggil (dibuat bila belum ada)."""
        c = getattr(self._local, "conn", None)
        if c is None:
            c = _koneksi_baru()
            c.autocommit = False
            self._local.conn = c
        return c

    @conn.setter
    def conn(self, value):
        self._local.conn = value

    def _get_cursor(self):
        """Buat cursor dictionary; reconnect kalau koneksi terputus."""
        try:
            self.conn.ping(reconnect=True, attempts=3, delay=1)
        except mysql.connector.Error:
            self._local.conn = None
        return self.conn.cursor(dictionary=True)

    def _pastikan_skema(self):
        """Buat tabel utama bila belum ada (database kosong). Tabel yang sudah
        dibuat lewat phpMyAdmin tidak diubah."""
        ddl = [
            """CREATE TABLE IF NOT EXISTS admin(
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) NOT NULL UNIQUE,
                password VARCHAR(200) NOT NULL,
                nama_lengkap VARCHAR(100) NOT NULL,
                status VARCHAR(10) NOT NULL DEFAULT 'aktif'
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS konten(
                id INT AUTO_INCREMENT PRIMARY KEY,
                judul VARCHAR(200) NOT NULL,
                deskripsi TEXT,
                gambar VARCHAR(500)
            ) ENGINE=InnoDB""",
        ]
        for kat, info in KATEGORI.items():
            kolom = []
            for nama, _, tipe in info["kolom"]:
                sql_tipe = {"int": "INT NULL", "text": "TEXT NULL"}.get(tipe, "VARCHAR(500) NULL")
                kolom.append(f"{nama} {sql_tipe}")
            ddl.append(
                f"CREATE TABLE IF NOT EXISTS {kat}("
                f"konten_id INT PRIMARY KEY, {', '.join(kolom)}, "
                f"FOREIGN KEY (konten_id) REFERENCES konten(id) "
                f"ON DELETE CASCADE ON UPDATE CASCADE) ENGINE=InnoDB"
            )
        cur = self.conn.cursor()
        try:
            for stmt in ddl:
                cur.execute(stmt)
            self.conn.commit()
        except mysql.connector.Error as e:
            self.conn.rollback()
            raise DatabaseUnavailableError(f"Gagal menyiapkan skema database: {e}") from e
        finally:
            cur.close()

    def _pastikan_kolom_hero(self):
        """Tambahkan kolom opsional hero_image pada tabel konten secara kompatibel mundur."""
        cur = self._get_cursor()
        try:
            cur.execute(
                "SELECT 1 FROM INFORMATION_SCHEMA.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'konten' AND COLUMN_NAME = 'hero_image'"
            )
            if not cur.fetchone():
                cur.execute("ALTER TABLE konten ADD COLUMN hero_image VARCHAR(500) NULL DEFAULT ''")
                self.conn.commit()
        except mysql.connector.Error:
            self.conn.rollback()
        finally:
            cur.close()

    # ---- struktur tabel tambahan (tabel utama sudah ada di phpMyAdmin)
    def _pastikan_tabel_galeri(self):
        """Buat tabel konten_gambar jika belum ada (tabel ini mungkin
        belum dibuat di phpMyAdmin karena ditambahkan belakangan)."""
        cur = self._get_cursor()
        try:
            cur.execute(
                """CREATE TABLE IF NOT EXISTS konten_gambar(
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    konten_id INT NOT NULL,
                    path VARCHAR(500) NOT NULL,
                    urutan INT NOT NULL DEFAULT 0,
                    FOREIGN KEY (konten_id) REFERENCES konten(id)
                        ON DELETE CASCADE ON UPDATE CASCADE
                ) ENGINE=InnoDB"""
            )
            self.conn.commit()
        except mysql.connector.Error:
            self.conn.rollback()
        finally:
            cur.close()

    def _migrasi_galeri(self):
        """Gambar tunggal dari versi lama dipindahkan ke tabel galeri."""
        cur = self._get_cursor()
        try:
            cur.execute(
                """INSERT INTO konten_gambar(konten_id, path, urutan)
                   SELECT id, gambar, 0 FROM konten
                   WHERE gambar IS NOT NULL AND gambar != ''
                     AND id NOT IN (SELECT konten_id FROM konten_gambar)"""
            )
            self.conn.commit()
        except mysql.connector.Error:
            self.conn.rollback()
        finally:
            cur.close()

    def _isi_awal(self):
        """Admin bawaan + data contoh (hanya saat database masih kosong)."""
        cur = self._get_cursor()
        try:
            cur.execute("SELECT 1 FROM admin LIMIT 1")
            if not cur.fetchone():
                initial_pw = os.environ.get("BK_ADMIN_PASSWORD", "").strip()
                if not initial_pw:
                    initial_pw = secrets.token_urlsafe(12)
                    print(
                        f"[Bengkalis Kami] Admin awal dibuat: username='admin', password='{initial_pw}' "
                        "(simpan password ini dan segera ubah di panel Admin)."
                    )
                cur.execute(
                    "INSERT INTO admin(username, password, nama_lengkap, status) VALUES (%s, %s, %s, 'aktif')",
                    ("admin", hash_password(initial_pw), "Administrator"),
                )
            cur.execute("SELECT 1 FROM konten LIMIT 1")
            if not cur.fetchone():
                self.conn.commit()
                cur.close()
                contoh = [
                    Sejarah(None, "Penjara Peninggalan Belanda", "Contoh data. Ubah lewat menu Kelola Sejarah.", "", tahun_peristiwa=None),
                    MakananKhas(None, "Lempuk Durian", "Contoh data kuliner khas Bengkalis.", "", bahan_utama="Durian, gula"),
                    PakaianAdat(None, "Busana Adat Melayu", "Contoh data pakaian adat Melayu.", "", daerah_asal="Bengkalis"),
                    Kesenian(
                        None,
                        "Tari Zapin Melayu",
                        "Contoh data kesenian.",
                        "",
                        jenis_kesenian="Tari",
                        path_video="https://www.youtube.com/watch?v=IUYnaBfV5Ic",
                    ),
                    Tradisi(None, "Festival Lampu Colok", "Contoh data tradisi.", "", waktu_pelaksanaan="Menjelang Idulfitri"),
                ]
                for k in contoh:
                    self.tambah(k)
                return
            self.conn.commit()
        except mysql.connector.Error:
            self.conn.rollback()
        finally:
            try:
                cur.close()
            except Exception:
                pass

    # ---- util
    @staticmethod
    def resolve(path):
        if not path:
            return ""
        return path if os.path.isabs(path) else os.path.join(BASE_DIR, path)

    def _objek(self, kat, row, galeri=None):
        extra = {c: row[c] for c, _, _ in KATEGORI[kat]["kolom"]}
        if galeri is None:
            galeri = self.daftar_gambar(row["id"])
        return KELAS[kat](
            row["id"],
            row["judul"],
            row["deskripsi"],
            row["gambar"],
            galeri=galeri,
            hero_image=row.get("hero_image") or "",
            **extra,
        )

    def _galeri_map(self, cur, ids):
        """Ambil galeri banyak konten sekaligus -> {konten_id: [path, ...]}."""
        peta = {}
        if not ids:
            return peta
        fmt = ", ".join(["%s"] * len(ids))
        cur.execute(
            f"SELECT konten_id, path FROM konten_gambar WHERE konten_id IN ({fmt}) "
            "ORDER BY urutan, id", list(ids))
        for r in cur.fetchall():
            peta.setdefault(r["konten_id"], []).append(r["path"])
        return peta

    def daftar_gambar(self, konten_id):
        cur = self._get_cursor()
        try:
            cur.execute(
                "SELECT path FROM konten_gambar WHERE konten_id=%s ORDER BY urutan, id", (konten_id,))
            return [r["path"] for r in cur.fetchall()]
        finally:
            cur.close()

    def _simpan_galeri(self, obj, cur):
        """Simpan galeri foto (dipanggil dalam transaksi yang sudah terbuka)."""
        cur.execute("DELETE FROM konten_gambar WHERE konten_id=%s", (obj.id,))
        for i, p in enumerate(obj.galeri):
            cur.execute("INSERT INTO konten_gambar(konten_id, path, urutan) VALUES (%s, %s, %s)",
                        (obj.id, p, i))

    # ---- konten (CRUD)
    def daftar(self, kat, kata_kunci=""):
        cur = self._get_cursor()
        try:
            sql = f"SELECT k.*, t.* FROM konten k JOIN {kat} t ON t.konten_id = k.id"
            param = []
            if kata_kunci:
                sql += " WHERE k.judul LIKE %s OR k.deskripsi LIKE %s"
                param = [f"%{kata_kunci}%"] * 2
            sql += " ORDER BY k.judul"
            cur.execute(sql, param)
            rows = cur.fetchall()
            peta = self._galeri_map(cur, [r["id"] for r in rows])
            return [self._objek(kat, r, peta.get(r["id"], [])) for r in rows]
        finally:
            cur.close()

    def cari(self, kata_kunci):
        hasil = []
        for kat in KATEGORI:
            hasil += self.daftar(kat, kata_kunci)
        return hasil

    def tambah(self, obj):
        kol = [c for c, _, _ in KATEGORI[obj.kategori]["kolom"]]
        cur = self._get_cursor()
        try:
            cur.execute(
                "INSERT INTO konten(judul, deskripsi, gambar, hero_image) VALUES (%s, %s, %s, %s)",
                (obj.judul, obj.deskripsi, obj.gambar, getattr(obj, "hero_image", "") or ""),
            )
            obj.id = cur.lastrowid
            placeholders = ", ".join(["%s"] * (len(kol) + 1))
            cur.execute(
                f"INSERT INTO {obj.kategori}(konten_id, {', '.join(kol)}) VALUES ({placeholders})",
                [obj.id] + [obj.extra.get(c) for c in kol],
            )
            self._simpan_galeri(obj, cur)
            self.conn.commit()
        except mysql.connector.Error:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def ubah(self, obj):
        kol = [c for c, _, _ in KATEGORI[obj.kategori]["kolom"]]
        cur = self._get_cursor()
        try:
            cur.execute(
                "UPDATE konten SET judul=%s, deskripsi=%s, gambar=%s, hero_image=%s WHERE id=%s",
                (obj.judul, obj.deskripsi, obj.gambar, getattr(obj, "hero_image", "") or "", obj.id),
            )
            cur.execute(
                f"UPDATE {obj.kategori} SET {', '.join(c + '=%s' for c in kol)} WHERE konten_id=%s",
                [obj.extra.get(c) for c in kol] + [obj.id],
            )
            self._simpan_galeri(obj, cur)
            self.conn.commit()
        except mysql.connector.Error:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def hapus(self, konten_id):
        cur = self._get_cursor()
        try:
            cur.execute("DELETE FROM konten WHERE id=%s", (konten_id,))
            self.conn.commit()
        except mysql.connector.Error:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def hitung(self):
        cur = self._get_cursor()
        try:
            hasil = {}
            for k in KATEGORI:
                cur.execute(f"SELECT COUNT(*) AS cnt FROM {k}")
                hasil[k] = cur.fetchone()["cnt"]
            return hasil
        finally:
            cur.close()

    def terbaru(self, n=5):
        bagian = [
            f"SELECT k.id AS id, k.judul AS judul, '{kat}' AS kat FROM konten k JOIN {kat} t ON t.konten_id=k.id"
            for kat in KATEGORI
        ]
        sql = f"SELECT * FROM ({' UNION ALL '.join(bagian)}) AS gabungan ORDER BY id DESC LIMIT %s"
        cur = self._get_cursor()
        try:
            cur.execute(sql, (n,))
            return [(r["kat"], r["judul"]) for r in cur.fetchall()]
        finally:
            cur.close()

    # ---- media
    def daftar_media(self):
        os.makedirs(MEDIA_DIR, exist_ok=True)
        return sorted(f for f in os.listdir(MEDIA_DIR) if os.path.isfile(os.path.join(MEDIA_DIR, f)))

    def simpan_media(self, sumber):
        """Salin file ke folder assets/images/uploads/ dan kembalikan path relatifnya."""
        if not sumber:
            return ""
        os.makedirs(MEDIA_DIR, exist_ok=True)
        asal = os.path.abspath(self.resolve(sumber))
        if not os.path.isfile(asal):
            raise FileNotFoundError("File tidak ditemukan:\n" + asal)
        nama = os.path.basename(asal)
        if os.path.dirname(asal) == os.path.abspath(MEDIA_DIR):
            return f"assets/images/uploads/{nama}"
        pangkal, ekstensi = os.path.splitext(nama)
        tujuan, i = os.path.join(MEDIA_DIR, nama), 1
        while os.path.exists(tujuan):
            tujuan = os.path.join(MEDIA_DIR, f"{pangkal}_{i}{ekstensi}")
            i += 1
        shutil.copy2(asal, tujuan)
        return f"assets/images/uploads/{os.path.basename(tujuan)}"

    def pemakaian_media(self, nama):
        rel_new = f"assets/images/uploads/{nama}"
        rel_old = f"media/{nama}"
        cur = self._get_cursor()
        try:
            cur.execute("SELECT COUNT(*) AS cnt FROM konten_gambar WHERE path IN (%s, %s)", (rel_new, rel_old))
            a = cur.fetchone()["cnt"]
            cur.execute("SELECT COUNT(*) AS cnt FROM kesenian WHERE path_video IN (%s, %s)", (rel_new, rel_old))
            b = cur.fetchone()["cnt"]
            return a + b
        finally:
            cur.close()

    def hapus_media(self, nama):
        rel_new = f"assets/images/uploads/{nama}"
        rel_old = f"media/{nama}"
        cur = self._get_cursor()
        try:
            cur.execute("SELECT DISTINCT konten_id FROM konten_gambar WHERE path IN (%s, %s)", (rel_new, rel_old))
            ids = [r["konten_id"] for r in cur.fetchall()]
            cur.execute("DELETE FROM konten_gambar WHERE path IN (%s, %s)", (rel_new, rel_old))
            cur.execute("UPDATE konten SET gambar='' WHERE gambar IN (%s, %s)", (rel_new, rel_old))
            for kid in ids:  # sampul = foto pertama yang tersisa
                sisa = self.daftar_gambar(kid)
                cur.execute("UPDATE konten SET gambar=%s WHERE id=%s", (sisa[0] if sisa else "", kid))
            cur.execute("UPDATE kesenian SET path_video='' WHERE path_video IN (%s, %s)", (rel_new, rel_old))
            self.conn.commit()
        except mysql.connector.Error:
            self.conn.rollback()
            raise
        finally:
            cur.close()
        path = os.path.join(MEDIA_DIR, nama)
        if os.path.isfile(path):
            os.remove(path)

    # ---- admin
    def login(self, username, password):
        cur = self._get_cursor()
        try:
            cur.execute("SELECT * FROM admin WHERE username=%s", (username,))
            row = cur.fetchone()
        finally:
            cur.close()
        if not row or not cek_password(password, row["password"]):
            return None, "Username atau password salah."
        if row["status"] != "aktif":
            return None, "Akun admin ini tidak aktif."
        return dict(row), ""

    def daftar_admin(self):
        cur = self._get_cursor()
        try:
            cur.execute("SELECT * FROM admin ORDER BY username")
            return [dict(r) for r in cur.fetchall()]
        finally:
            cur.close()

    def _jumlah_aktif(self):
        cur = self._get_cursor()
        try:
            cur.execute("SELECT COUNT(*) AS cnt FROM admin WHERE status='aktif'")
            return cur.fetchone()["cnt"]
        finally:
            cur.close()

    def tambah_admin(self, username, nama, password, status="aktif"):
        if not username or not nama:
            raise ValueError("Username dan nama lengkap wajib diisi.")
        if len(password) < 6:
            raise ValueError("Password minimal 6 karakter.")
        cur = self._get_cursor()
        try:
            cur.execute(
                "INSERT INTO admin(username, password, nama_lengkap, status) VALUES (%s, %s, %s, %s)",
                (username, hash_password(password), nama, status),
            )
            self.conn.commit()
        except mysql.connector.IntegrityError:
            self.conn.rollback()
            raise ValueError("Username sudah dipakai.")
        except mysql.connector.Error:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def ubah_admin(self, admin_id, username, nama, status, password=""):
        if not username or not nama:
            raise ValueError("Username dan nama lengkap wajib diisi.")
        cur = self._get_cursor()
        try:
            cur.execute("SELECT * FROM admin WHERE id=%s", (admin_id,))
            lama = cur.fetchone()
            if lama["status"] == "aktif" and status == "nonaktif" and self._jumlah_aktif() <= 1:
                raise ValueError("Minimal harus ada satu admin aktif.")
            if password and len(password) < 6:
                raise ValueError("Password minimal 6 karakter.")
            cur.execute(
                "UPDATE admin SET username=%s, nama_lengkap=%s, status=%s WHERE id=%s",
                (username, nama, status, admin_id),
            )
            if password:
                cur.execute(
                    "UPDATE admin SET password=%s WHERE id=%s", (hash_password(password), admin_id)
                )
            self.conn.commit()
        except mysql.connector.IntegrityError:
            self.conn.rollback()
            raise ValueError("Username sudah dipakai.")
        except mysql.connector.Error:
            self.conn.rollback()
            raise
        finally:
            cur.close()

    def ubah_password(self, admin_id, lama, baru):
        cur = self._get_cursor()
        try:
            cur.execute("SELECT password FROM admin WHERE id=%s", (admin_id,))
            row = cur.fetchone()
            if not row or not cek_password(lama, row["password"]):
                raise ValueError("Password lama salah.")
            if len(baru) < 6:
                raise ValueError("Password baru minimal 6 karakter.")
            cur.execute("UPDATE admin SET password=%s WHERE id=%s", (hash_password(baru), admin_id))
            self.conn.commit()
        except mysql.connector.Error:
            self.conn.rollback()
            raise
        finally:
            cur.close()
