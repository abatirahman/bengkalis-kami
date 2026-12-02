# Bengkalis Kami — Aplikasi Kiosk Budaya Kabupaten Bengkalis

Aplikasi desktop galeri museum digital yang menampilkan warisan budaya Melayu Kabupaten Bengkalis. Dibangun dengan **Flet 1.1.3** (Python), terhubung ke database **MySQL / MariaDB (`Bengkalis_Kami`)**, dan dirancang untuk layar pameran **Lembaga Adat Melayu Riau (LAMR)**.

---

## Cara Menjalankan

```bash
# Di Linux (menggunakan virtual environment env_linux)
env_linux/bin/python -m app.main

# Atau menjalankan main.py langsung
env_linux/bin/python main.py
```

**Di Windows:**
```bat
env\Scripts\pip install -r requirements.txt
env\Scripts\python -m app.main
```

---

## Struktur Folder Modular

```text
bengkalis kami/
├── app/
│   ├── config.py          # Konfigurasi global (kiosk, idle timer, DB, kategori)
│   ├── main.py            # Entry point utama Flet 1.1.3 (ft.run)
│   └── router.py          # Navigasi halaman, state, & proteksi Panel Admin
├── ui/
│   ├── theme/
│   │   ├── colors.py      # Design tokens warna tunggal (Royal Melayu Riau)
│   │   ├── typography.py  # Skala tipografi (PlayfairDisplay & PlusJakartaSans)
│   │   ├── spacing.py     # Skala spacing & radius
│   │   └── effects.py     # Shadow, gradient, animasi
│   ├── components/
│   │   ├── hero_carousel.py   # Carousel hero full-bleed + sabuk Tumpal
│   │   ├── bento_grid.py      # Grid asimetris Bento (2x2, 1x2, 2x1, 1x1)
│   │   ├── photo_card.py      # Kartu foto full-bleed + fallback Tumpal
│   │   ├── category_card.py   # Kartu kategori besar berfoto
│   │   ├── top_bar.py         # Navigation bar publik
│   │   ├── tumpal.py          # Ornamen Melayu (TumpalDivider, CornerOrnament, PatternBackground)
│   │   ├── lightbox.py        # Viewer foto layar penuh (panah + swipe)
│   │   └── idle_guard.py      # Kiosk idle timer (60 detik)
│   └── pages/
│       ├── home.py        # Beranda (Hero + Bento Grid + 5 Kartu Kategori)
│       ├── category.py    # Halaman daftar konten per kategori
│       ├── detail.py      # Halaman detail konten (cerita >=20px, galeri, konten terkait)
│       ├── search.py      # Halaman pencarian & filter kategori
│       ├── admin.py       # Panel Admin CRUD lengkap (Konten, Galeri, Akun, Media)
│       └── admin_login.py # Dialog login admin wajib (tersembunyi)
├── services/
│   ├── db.py              # Singleton wrapper Database MySQL/MariaDB
│   ├── content_service.py # Lapisan layanan CRUD konten, akun admin, & cache
│   └── image_service.py   # Resolusi path gambar, salin aset kategori, & placeholder Tumpal
├── assets/
│   ├── fonts/             # PlayfairDisplay.ttf, PlayfairDisplay-Italic.ttf, PlusJakartaSans.ttf
│   ├── patterns/          # Pola SVG Tumpal & Pucuk Rebung Melayu
│   └── images/
│       ├── README.md      # Panduan konvensi penamaan & rasio foto
│       ├── hero/          # Foto hero (16:9 landscape, min 1600px)
│       ├── sejarah/       # Foto kategori Sejarah
│       ├── makanan_khas/  # Foto kategori Makanan Khas
│       ├── pakaian_adat/  # Foto kategori Pakaian Adat
│       ├── kesenian/      # Foto kategori Kesenian
│       ├── tradisi/       # Foto kategori Tradisi
│       └── placeholder/   # Placeholder bermotif Tumpal / Pucuk Rebung (otomatis)
├── database.py            # Model OOP Konten & koneksi MySQL/MariaDB
├── main.py                # Launcher utama menuju app.main
└── requirements.txt       # Dependensi terkunci (flet==1.1.3)
```

---

## Cara Mengelola Konten & Mengganti Foto

Seluruh pengelolaan konten dan foto dilakukan langsung di dalam aplikasi **Flet** melalui **Panel Admin**:

1. **Membuka Login Admin (Tersembunyi untuk Kiosk):**
   - Tekan dan tahan (**long-press**) logo **"BK"** di pojok kiri atas selama 3 detik, **atau**
   - Tekan pintasan keyboard **`Ctrl+Shift+A`**.
2. **Masuk dengan Akun Admin:**
   - Akun bawaan: `username = admin` | `password = admin123` (atau akun pengurus terdaftar).
3. **Menambah / Mengubah Konten & Foto:**
   - Klik **Tambah Konten** atau tombol **Ubah** pada baris konten.
   - Pilih **Gambar Utama (Sampul)** dan **Foto Galeri Tambahan** melalui **`ft.FilePicker`** (atau pustaka lokal).
   - File gambar otomatis disalin ke `assets/images/{category_slug}/` dengan nama file yang aman dan unik, lalu path relatifnya disimpan ke database.
   - Perubahan langsung tampil di halaman Beranda, Kategori, Pencarian, dan Detail tanpa perlu me-restart aplikasi.
4. **Video Dokumentasi Kesenian (Berbasis YouTube — Tanpa Beban Storage Lokal):**
   - Untuk kategori **Kesenian**, video pertunjukan **tidak disimpan di penyimpanan lokal**.
   - Cukup tempelkan tautan YouTube (`https://www.youtube.com/watch?v=...` atau `https://youtu.be/...`) pada kolom **Link Video YouTube** di form Panel Admin, lalu gunakan tombol **Uji Link YouTube** untuk memastikan tautan aktif.
   - Halaman Detail Kesenian otomatis menampilkan pratinjau sampul YouTube (dengan fallback motif Tumpal bila luring) beserta tombol **Tonton di YouTube**.
5. **Rekomendasi Ukuran Foto Manual:**
   - **Hero:** Rasio **16:9 landscape**, minimal **1600px** pada sisi terpanjang (`1600x900` atau `1920x1080`).
   - **Kartu Konten & Kategori:** Rasio **4:3** atau **3:4**, minimal **1600px** pada sisi terpanjang.
   - Lihat panduan lengkap di [`assets/images/README.md`](assets/images/README.md).
   - Apabila foto belum tersedia, sistem otomatis menampilkan placeholder bermotif **Tumpal / Pucuk Rebung Melayu** dan mencatat peringatan audit saat startup.

---

## Mode Kiosk (Layar Pameran)

Konfigurasi di `app/config.py`:

```python
KIOSK_FULLSCREEN  = False  # Ubah True untuk layar penuh otomatis di pameran
IDLE_TIMEOUT_SEC  = 60     # Kembali otomatis ke Beranda setelah 60 detik tanpa interaksi
IDLE_WARNING_SEC  = 10     # Tampilkan peringatan 10 detik sebelum kembali ke Beranda
```

- Saat dialog Login Admin atau Panel Admin dibuka, timer idle kiosk otomatis **dijeda** agar pengurus tidak dialihkan ke Beranda saat sedang bekerja.
- Pintasan keyboard:
  - `Ctrl+Shift+A` — buka dialog Login Admin
  - `F11` — layar penuh (fullscreen)
  - `Escape` — kembali ke halaman sebelumnya / tutup dialog

---

## Build Desktop (Distribusi)

```bash
# Pastikan flet==1.1.3 terpasang
env_linux/bin/pip install -r requirements.txt

# Build aplikasi desktop Linux
env_linux/bin/flet build linux --project "Bengkalis Kami" --description "Budaya Kabupaten Bengkalis"

# Build aplikasi desktop Windows (dijalankan di Windows)
flet build windows --project "Bengkalis Kami" --description "Budaya Kabupaten Bengkalis"
```

---

## Palet Warna Tunggal (Royal Melayu Riau)

| Token | Hex | Penggunaan |
|---|---|---|
| `PRIMARY_TEAL` | `#0F3D3E` | Top bar, header hero, latar kartu utama |
| `PRIMARY_TEAL_DK` | `#0A2526` | Sabuk Tumpal, dialog login, lightbox |
| `ACCENT_GOLD` | `#D9A334` | Ornamen Tumpal/Pucuk Rebung, badge, tombol aksi |
| `ACCENT_MAROON` | `#8C2A2A` | Inti segitiga Tumpal, tombol Keluar & Hapus |
| `BG_CREAM` | `#F7F1E3` | Latar halaman utama |
| `SURFACE_IVORY` | `#FFFBF2` | Kartu cerita, panel form, kartu daftar |

---

## Tim Pengembang

| Nama | NIM |
|---|---|
| Fitrizalina | 6404250028 |
| Farhan Ikhwan | 6404250057 |
| Ikhwanul Fahmy | 6404250048 |

**Dosen Pengampu:** Zuliar Effendi, M.Kom  
**Program Studi:** Keamanan Sistem Informasi — Politeknik Negeri Bengkalis
