"""app/config.py – Konfigurasi global aplikasi Bengkalis Kami."""
import os

ROOT_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(ROOT_DIR, "assets")
FONTS_DIR  = os.path.join(ASSETS_DIR, "fonts")
MEDIA_DIR  = os.path.join(ROOT_DIR, "media")

# ── Jendela
WINDOW_TITLE  = "Bengkalis Kami — Budaya Kabupaten Bengkalis"
WINDOW_W      = 1280
WINDOW_H      = 760
WINDOW_MIN_W  = 1024
WINDOW_MIN_H  = 640

# ── Mode kiosk
KIOSK_FULLSCREEN    = False   # Ubah True untuk layar pameran
KIOSK_HIDE_CURSOR   = False   # Ubah True di kiosk touch-screen
IDLE_TIMEOUT_SEC    = 60      # Kembali ke beranda setelah idle
IDLE_WARNING_SEC    = 10      # Peringatan sebelum kembali
ADMIN_LONGPRESS_MS  = 3000    # Long-press logo untuk login admin

# ── Carousel
CAROUSEL_INTERVAL_MS = 7000   # Ganti slide tiap 7 detik
CAROUSEL_FADE_MS     = 600    # Durasi fade antar slide

# ── Database (MySQL)
DB_CONFIG = {
    "host":     "127.0.0.1",
    "user":     "root",
    "password": "root",
    "database": "Bengkalis_Kami",
}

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
