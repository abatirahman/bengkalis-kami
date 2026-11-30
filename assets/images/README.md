# Panduan Gambar & Foto — Bengkalis Kami

Folder ini menyimpan seluruh aset foto konten budaya dan hero untuk aplikasi kiosk **Bengkalis Kami** (Lembaga Adat Melayu Riau — Kabupaten Bengkalis).

## Struktur Folder

```text
assets/images/
├── hero/           # Foto hero utama / banner pameran (16:9 landscape)
├── sejarah/        # Foto konten kategori Sejarah
├── makanan_khas/   # Foto konten kategori Makanan Khas
├── pakaian_adat/   # Foto konten kategori Pakaian Adat
├── kesenian/       # Foto konten kategori Kesenian
├── tradisi/        # Foto konten kategori Tradisi
└── placeholder/    # Placeholder bermotif Tumpal / Pucuk Rebung (otomatis)
```

## Konvensi Penamaan File (Naming Conventions)

1. Gunakan huruf kecil (`lowercase`), angka, dan garis bawah (`snake_case`) atau tanda hubung (`kebab-case`).
2. Hindari spasi, tanda kurung, atau karakter spesial non-ASCII.
3. Format penamaan yang disarankan:
   - **Gambar Utama Konten:** `{kategori}_{slug_judul}_utama.{ext}`
     - Contoh: `sejarah_penjara_belanda_utama.jpg`
     - Contoh: `makanan_khas_lempuk_durian_utama.jpg`
   - **Gambar Galeri Tambahan:** `{kategori}_{slug_judul}_{nomor_urut}.{ext}`
     - Contoh: `makanan_khas_lempuk_durian_01.jpg`, `makanan_khas_lempuk_durian_02.jpg`
   - **Gambar Hero:** `hero_{slug_subjek}.{ext}`
     - Contoh: `hero_lampu_colok_bengkalis.jpg`
4. Saat mengunggah foto melalui **Panel Admin** di aplikasi Flet, sistem secara otomatis menyalin file ke `assets/images/{category_slug}/` dengan nama file yang aman dan unik, lalu menyimpan path relatif (`assets/images/{category_slug}/{nama_file}`) ke dalam database.

## Rasio & Resolusi yang Direkomendasikan

- **Hero Carousel & Detail Hero:**
  - Rasio: **16:9 Landscape**
  - Resolusi minimum: **1600px pada sisi terpanjang** (disarankan `1600x900` px atau `1920x1080` px)
- **Kartu Bento & Kartu Kategori (Cards):**
  - Rasio: **4:3 Landscape** atau **3:4 Portrait**
  - Resolusi minimum: **1600px pada sisi terpanjang** (disarankan `1600x1200` px atau `1200x1600` px)
- **Format File yang Didukung:** `.jpg`, `.jpeg`, `.png`, `.webp`

## Perilaku Fallback & Audit Startup

- Seluruh komponen foto (`HeroCarousel`, `PhotoCard`, `CategoryCard`, `Detail`, `Lightbox`) merender gambar dengan `ft.Image(fit=ft.BoxFit.COVER)` dan lapisan gradasi gelap (`gradient overlay`).
- Apabila path gambar di database kosong, file belum tersedia di disk, atau gagal dimuat (`error_content`), aplikasi secara otomatis menampilkan placeholder bermotif **Tumpal / Pucuk Rebung Melayu** (emas `#D9A334` dan marun `#8C2A2A` di atas latar teal `#0F3D3E`).
- Saat aplikasi dijalankan, `services/image_service.py` mencatat peringatan (`WARNING`) untuk setiap gambar yang belum ditemukan beserta judul kontennya, diikuti satu baris ringkasan jumlah gambar yang hilang.
