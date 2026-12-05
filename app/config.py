"""app/config.py – Konfigurasi global aplikasi Bengkalis Kami."""
import os

ROOT_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(ROOT_DIR, "assets")
FONTS_DIR  = os.path.join(ASSETS_DIR, "fonts")
MEDIA_DIR  = os.path.join(ASSETS_DIR, "images", "uploads")

LOGO_BASENAME   = "logo"
LOGO_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")


def get_logo_path() -> str | None:
    """Kembalikan path file logo pertama yang ditemukan di assets/images/logo.<ext>, atau None."""
    images_dir = os.path.join(ASSETS_DIR, "images")
    for ext in LOGO_EXTENSIONS:
        cand = os.path.join(images_dir, f"{LOGO_BASENAME}{ext}")
        if os.path.isfile(cand):
            return cand
    return None

# ── Jendela
# Default 1280x720 agar muat di layar 720p / laptop 1366x768 (jendela yang lebih
# tinggi dari layar membuat GTK/Flutter gagal mendapat frame OpenGL ukuran penuh).
WINDOW_TITLE  = "Bengkalis Kami — Budaya Kabupaten Bengkalis"
WINDOW_W      = 1280
WINDOW_H      = 720
WINDOW_MIN_W  = 1100
WINDOW_MIN_H  = 600

# ── Mode kiosk
KIOSK_FULLSCREEN    = False   # Ubah True untuk layar pameran
KIOSK_HIDE_CURSOR   = False   # Ubah True di kiosk touch-screen
IDLE_TIMEOUT_SEC    = 60      # Kembali ke beranda setelah idle
IDLE_WARNING_SEC    = 10      # Peringatan sebelum kembali
ADMIN_LONGPRESS_MS  = 3000    # Long-press logo untuk login admin

# ── Carousel
CAROUSEL_INTERVAL_MS = 7000   # Ganti slide tiap 7 detik
CAROUSEL_FADE_MS     = 600    # Durasi fade antar slide
HERO_DIR             = os.path.join(ASSETS_DIR, "images", "hero")
HERO_CACHE_DIR       = os.path.join(ASSETS_DIR, "cache", "hero")
HERO_MAX_ITEMS       = 6      # Maksimal slide pada Hero Carousel
HERO_ORDER: list[int] = []    # Urutan ID konten hero (kosong = urut berdasarkan id)
HERO_MIN_SHARP_EDGE  = 1200   # Ambang resolusi sharp vs blurred-backdrop (>=1200px sharp)

# ── Database (MySQL) — satu sumber konfigurasi: database.py
# (bisa dioverride lewat env BK_DB_HOST/PORT/USER/PASSWORD/NAME)
from database import DB_CONFIG  # noqa: E402,F401

# ── Kategori
KATEGORI_LABEL = {
    "sejarah":      "Sejarah",
    "makanan_khas": "Makanan Khas",
    "pakaian_adat": "Pakaian Adat",
    "kesenian":     "Kesenian",
    "tradisi":      "Tradisi",
}
KATEGORI_DESC = {
    "sejarah":      "Warisan & peristiwa bersejarah Bengkalis",
    "makanan_khas": "Kuliner tradisional khas negeri istimewa",
    "pakaian_adat": "Busana tradisional Melayu Bengkalis",
    "kesenian":     "Seni pertunjukan, musik, dan tari Melayu",
    "tradisi":      "Upacara adat & ritual budaya Bengkalis",
}
KATEGORI_LIST = list(KATEGORI_LABEL.keys())
