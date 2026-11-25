# Bengkalis Kami — Aplikasi Budaya Kabupaten Bengkalis

Aplikasi desktop galeri museum digital yang menampilkan warisan budaya Kabupaten Bengkalis. Dibangun dengan **Flet** (Python), terhubung ke database **MySQL `Bengkalis_Kami`**, dan dirancang untuk layar pameran Lembaga Adat Melayu Riau.

---

## Cara Menjalankan

```bash
# Di Linux (venv yang sudah disiapkan)
env_linux/bin/python -m app.main

# Atau via flet run
env_linux/bin/flet run app/main.py --assets-dir assets
```

**Windows (venv asli):**
```bat
env\Scripts\pip install flet pillow
env\Scripts\python -m app.main
```

---

## Struktur Folder

```
bengkalis kami/
├── app/
│   ├── config.py          # Konfigurasi global (kiosk, idle timer, DB)
│   ├── main.py            # Entry point Flet
│   └── router.py          # Navigasi halaman & state
├── ui/
│   ├── theme/
│   │   ├── colors.py      # Design tokens warna
│   │   ├── typography.py  # Skala tipografi
│   │   ├── spacing.py     # Skala spacing & radius
│   │   └── effects.py     # Shadow, gradient, animasi
│   ├── components/
│   │   ├── hero_carousel.py   # Carousel hero full-bleed
│   │   ├── bento_grid.py      # Grid asimetris bento foto
│   │   ├── photo_card.py      # Kartu foto + hover scale
│   │   ├── category_card.py   # Kartu kategori besar
│   │   ├── top_bar.py         # Navigation bar atas
│   │   ├── tumpal.py          # Ornamen Melayu (badge, divider)
│   │   ├── lightbox.py        # Viewer foto fullscreen
│   │   └── idle_guard.py      # Kiosk idle timer
│   └── pages/
│       ├── home.py        # Beranda (hero + bento + kategori)
│       ├── category.py    # Daftar konten satu kategori
│       ├── detail.py      # Detail konten + galeri
│       ├── search.py      # Pencarian + chip kategori
│       └── admin_login.py # Overlay login admin (tersembunyi)
├── services/
│   ├── db.py              # Singleton wrapper Database
│   ├── content_service.py # Query konten
│   └── image_service.py   # Resolusi path + placeholder PIL
├── assets/
│   ├── fonts/             # PlayfairDisplay.ttf, PlusJakartaSans.ttf
│   └── images/placeholder/ # Placeholder bermotif tumpal (auto-generated)
├── database.py            # (existing) CRUD MySQL
├── media/                 # Foto konten
└── requirements.txt
```

---

## Cara Mengganti Foto

1. Simpan foto baru ke folder `media/` dengan nama yang deskriptif.
2. Upload via panel admin di aplikasi CustomTkinter (`python main.py`).
3. Foto akan langsung tampil di aplikasi Flet saat dihubungkan ke konten.

**Format yang didukung:** `.jpg`, `.jpeg`, `.png`, `.webp`, `.gif`, `.bmp`

Bila foto tidak ada, aplikasi otomatis menampilkan **placeholder bermotif tumpal** berwarna teal + emas.

---

## Mode Kiosk (Layar Pameran)

Edit `app/config.py`:

```python
KIOSK_FULLSCREEN  = True   # Layar penuh otomatis
KIOSK_HIDE_CURSOR = True   # Sembunyikan kursor (touch screen)
IDLE_TIMEOUT_SEC  = 60     # Kembali ke beranda setelah 60 detik idle
IDLE_WARNING_SEC  = 10     # Peringatan 10 detik sebelum kembali
```

**Login admin:** Long-press logo "BK" di pojok kiri atas selama 3 detik.

**Shortcut keyboard:**
- `F11` — toggle fullscreen
- `Escape` — kembali ke halaman sebelumnya

---

## Build Desktop (Distribusi)

```bash
# Install flet CLI
env_linux/bin/pip install flet

# Build executable
env_linux/bin/flet build linux --project "Bengkalis Kami" --description "Budaya Kabupaten Bengkalis"

# Atau untuk Windows (dari Windows)
flet build windows
```

---

## Palet Warna (Royal Melayu Riau)

| Token | Hex | Penggunaan |
|---|---|---|
| `BG_CREAM` | `#F7F1E3` | Latar utama |
| `PRIMARY_TEAL` | `#0F3D3E` | Hero, top bar, tombol utama |
| `ACCENT_GOLD` | `#D9A334` | Badge, highlight, indikator aktif |
| `ACCENT_MAROON` | `#8C2A2A` | Badge sekunder, ornamen |
| `TEXT_PRIMARY` | `#14201F` | Teks isi |
| `SURFACE_IVORY` | `#FFFBF2` | Kartu, panel |

---

## Font (Lokal, Offline)

- **PlayfairDisplay** — judul serif elegan
- **PlusJakartaSans** — teks isi sans-serif bersih

Tersimpan di `assets/fonts/`. Tidak memerlukan koneksi internet.

---

## Tim Pengembang

| Nama | NIM |
|---|---|
| Fitrizalina | 6404250028 |
| Farhan Ikhwan | 6404250057 |
| Ikhwanul Fahmy | 6404250048 |

**Dosen:** Zuliar Effendi, M.Kom  
**Program Studi:** Keamanan Sistem Informasi — Politeknik Negeri Bengkalis
