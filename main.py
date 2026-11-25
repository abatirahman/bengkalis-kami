"""main.py - Aplikasi Desktop "Bengkalis Kami" (Budaya Kabupaten Bengkalis).

Cara menjalankan:
    env_linux/bin/python main.py   (Linux)
    env\\Scripts\\python main.py    (Windows)

Login admin bawaan:  username = admin   |   password = admin123
"""
import os
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk

from database import BASE_DIR, KATEGORI, KELAS, MEDIA_DIR, Database, buka_file

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

# ================================================================ PALET WARNA
# Royal Melayu Riau
ZAMRUD      = "#0B3B2E"   # Hijau Zamrud Tua — sidebar, header
ZAMRUD_MED  = "#0F4D3A"   # Zamrud medium — hover sidebar
ZAMRUD_LT   = "#145C45"   # Zamrud terang — aksen sidebar aktif
EMAS        = "#D4AF37"   # Emas Songket utama
EMAS_LT     = "#E5A93C"   # Emas muda — sub-judul, badge
KREM        = "#F8F6F0"   # Krem Gading Hangat — background utama
KREM_KARTU  = "#FFFFFF"   # Kartu putih bersih
BORDER      = "#E2DDD2"   # Border kartu halus
BORDER_H    = "#D4AF37"   # Border hover — emas

TEKS        = "#1A1A2E"   # Teks utama gelap
REDUP       = "#6B7060"   # Teks sekunder
PUTIH       = "#FFFFFF"

MAROON      = "#7B2335"   # Tombol Keluar / Hapus
ORANYE      = "#C87A1E"   # Tombol Ubah
HIJAU_OK    = "#1E6B3A"   # Tombol sukses
ABU         = "#7A8080"

# Warna per kategori (tetap wibawa — tidak terlalu terang)
WARNA = {
    "sejarah":      "#8B1A2A",
    "makanan_khas": "#B87018",
    "pakaian_adat": "#1A6070",
    "kesenian":     "#1E6B3A",
    "tradisi":      "#4A3A80",
}
IKON  = {
    "sejarah": "🏛", "makanan_khas": "🍲",
    "pakaian_adat": "👘", "kesenian": "🎭", "tradisi": "🏮",
}
DESKRIPSI_KAT = {
    "sejarah":      "Warisan & peristiwa bersejarah",
    "makanan_khas": "Kuliner ciri khas Bengkalis",
    "pakaian_adat": "Busana tradisional Melayu",
    "kesenian":     "Seni pertunjukan & musik",
    "tradisi":      "Upacara & adat istiadat",
}

SERIF = "Georgia"
SANS  = "Segoe UI"


# ============================================================== HELPER FUNGSI
def gelap(hex_, f=0.82):
    r, g, b = (int(hex_[i:i+2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r*f), int(g*f), int(b*f))


def terang(hex_, f=1.12):
    r, g, b = (int(hex_[i:i+2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (min(255, int(r*f)), min(255, int(g*f)), min(255, int(b*f)))


def font(ukuran=14, tebal=False, serif=False):
    return ctk.CTkFont(family=SERIF if serif else SANS,
                       size=ukuran, weight="bold" if tebal else "normal")


def tombol(parent, teks, perintah, warna=ZAMRUD_LT, lebar=110, tinggi=36):
    return ctk.CTkButton(
        parent, text=teks, command=perintah, width=lebar, height=tinggi,
        corner_radius=10, fg_color=warna, hover_color=gelap(warna),
        font=font(13, True), cursor="hand2",
    )


def kartu(parent, **kw):
    kw.setdefault("fg_color", KREM_KARTU)
    return ctk.CTkFrame(parent, corner_radius=12, border_width=1,
                        border_color=BORDER, **kw)


def entry(parent, **kw):
    return ctk.CTkEntry(parent, height=38, corner_radius=10,
                        fg_color=KREM_KARTU, border_color="#C5C0B5",
                        font=font(13), **kw)


def label_form(parent, teks):
    ctk.CTkLabel(parent, text=teks, anchor="w", font=font(12, True),
                 text_color=REDUP).pack(fill="x", padx=16, pady=(10, 2))


def bersihkan_frame(frame):
    for w in frame.winfo_children():
        w.destroy()


def klik(widget, perintah):
    """Pasang klik + cursor ke widget dan seluruh isinya."""
    widget.bind("<Button-1>", lambda e: perintah())
    try:
        widget.configure(cursor="hand2")
    except Exception:
        pass
    for anak in widget.winfo_children():
        klik(anak, perintah)


def hover_kartu(frame, warna_normal=BORDER, warna_hover=BORDER_H,
                bg_normal=KREM_KARTU, bg_hover="#FFFDF5"):
    """Tambahkan efek hover border emas + sedikit terang pada kartu."""
    def on_enter(e):
        try:
            frame.configure(border_color=warna_hover, fg_color=bg_hover)
        except Exception:
            pass
    def on_leave(e):
        try:
            frame.configure(border_color=warna_normal, fg_color=bg_normal)
        except Exception:
            pass
    frame.bind("<Enter>", on_enter)
    frame.bind("<Leave>", on_leave)
    for anak in frame.winfo_children():
        anak.bind("<Enter>", on_enter)
        anak.bind("<Leave>", on_leave)


def muat_gambar(db, path, maks=(520, 300)):
    p = db.resolve(path)
    if not path or not os.path.isfile(p):
        return None
    try:
        img = Image.open(p)
        img.thumbnail(maks)
        return ctk.CTkImage(light_image=img, size=img.size)
    except Exception:
        return None


def ambil_nilai(widget):
    if isinstance(widget, FormGaleri):
        return widget.ambil()
    if isinstance(widget, ctk.CTkTextbox):
        return widget.get("1.0", "end").strip()
    return widget.get().strip()


def isi_nilai(widget, nilai):
    if isinstance(widget, FormGaleri):
        widget.atur(nilai if isinstance(nilai, (list, tuple)) else [])
        return
    nilai = "" if nilai is None else str(nilai)
    if isinstance(widget, ctk.CTkTextbox):
        widget.delete("1.0", "end")
        widget.insert("1.0", nilai)
    else:
        widget.delete(0, "end")
        widget.insert(0, nilai)


# ============================================================== FORM GALERI
class FormGaleri(ctk.CTkFrame):
    """Input banyak foto: tambah, hapus, dan pilih foto sampul."""

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.paths = []
        tombol(self, "+ Tambah foto", self.tambah, ZAMRUD_LT, 140, 34).pack(anchor="w")
        self.daftar = ctk.CTkFrame(self, fg_color="transparent")
        self.daftar.pack(fill="x", pady=(6, 0))

    def tambah(self):
        baru = filedialog.askopenfilenames(
            title="Pilih foto (boleh lebih dari satu)",
            filetypes=[("Gambar", "*.png *.jpg *.jpeg *.gif *.webp *.bmp")])
        for p in baru:
            if p not in self.paths:
                self.paths.append(p)
        self.render()

    def atur(self, paths):
        self.paths = list(paths)
        self.render()

    def ambil(self):
        return list(self.paths)

    def hapus(self, i):
        del self.paths[i]
        self.render()

    def sampul(self, i):
        self.paths.insert(0, self.paths.pop(i))
        self.render()

    def render(self):
        bersihkan_frame(self.daftar)
        if not self.paths:
            ctk.CTkLabel(self.daftar, text="Belum ada foto.", font=font(12),
                         text_color=REDUP).pack(anchor="w")
        for i, p in enumerate(self.paths):
            baris = ctk.CTkFrame(self.daftar, fg_color="#F5F3EE", corner_radius=8)
            baris.pack(fill="x", pady=2)
            baris.grid_columnconfigure(1, weight=1)
            asal = p if os.path.isabs(p) else os.path.join(BASE_DIR, p)
            try:
                im = Image.open(asal)
                im.thumbnail((44, 44))
                foto = ctk.CTkImage(light_image=im, size=im.size)
            except Exception:
                foto = None
            ctk.CTkLabel(baris, text="" if foto else "🖼", image=foto,
                         width=48, height=44).grid(row=0, column=0, padx=4, pady=3)
            nama = os.path.basename(p)
            ctk.CTkLabel(baris, text=(nama[:14]+"…") if len(nama) > 15 else nama,
                         anchor="w", font=font(12), text_color=TEKS).grid(
                row=0, column=1, sticky="w")
            if i == 0:
                ctk.CTkLabel(baris, text="Sampul", font=font(10, True),
                             text_color="white", fg_color=EMAS, corner_radius=10,
                             padx=8).grid(row=0, column=2, padx=3)
            else:
                ctk.CTkButton(baris, text="★", width=30, height=28,
                              fg_color=ABU, hover_color=gelap(ABU),
                              command=lambda x=i: self.sampul(x),
                              cursor="hand2").grid(row=0, column=2, padx=3)
            ctk.CTkButton(baris, text="✕", width=30, height=28,
                          fg_color=MAROON, hover_color=gelap(MAROON),
                          command=lambda x=i: self.hapus(x),
                          cursor="hand2").grid(row=0, column=3, padx=(0, 6))


# ============================================================== BANNER / HERO
def _buat_strip_pucuk(w, h, bg_rgb=(11, 59, 46)):
    """Gambar strip motif pucuk rebung untuk pembatas."""
    s = 2
    img = Image.new("RGB", (w * s, h * s), bg_rgb)
    d = ImageDraw.Draw(img)
    tw, th = 32 * s, (h - 2) * s
    base = h * s
    for i in range(w * s // tw + 2):
        x = i * tw
        # segitiga emas utama
        d.polygon([(x, base), (x + tw//2, base - th), (x + tw, base)],
                  fill=(212, 175, 55))
        # segitiga merah tengah
        d.polygon([(x + tw*.28, base),
                   (x + tw/2, base - th*.52),
                   (x + tw*.72, base)],
                  fill=(123, 35, 53))
        # belah ketupat kecil di puncak
        cx, cy = x + tw//2, base - th
        r = 5 * s
        d.polygon([(cx, cy-r), (cx+r, cy), (cx, cy+r), (cx-r, cy)],
                  fill=(229, 169, 60))
    return img.resize((w, h), Image.LANCZOS)


def _buat_banner_hero(w, h):
    """Gradien zamrud dengan motif pucuk rebung di bawah banner."""
    s = 2
    img = Image.new("RGB", (w * s, h * s))
    d = ImageDraw.Draw(img)
    # gradien zamrud vertikal
    a, b_ = (11, 59, 46), (15, 77, 59)
    for y in range(h * s):
        t = y / (h * s)
        d.line([(0, y), (w * s, y)],
               fill=tuple(int(p + (q - p) * t) for p, q in zip(a, b_)))
    # strip pucuk rebung di bagian paling bawah banner
    strip_h = 22 * s
    base = h * s
    tw = 36 * s
    for i in range(w * s // tw + 2):
        x = i * tw
        d.polygon([(x, base), (x + tw//2, base - strip_h), (x + tw, base)],
                  fill=(212, 175, 55))
        d.polygon([(x + tw*.28, base),
                   (x + tw/2, base - strip_h*.5),
                   (x + tw*.72, base)],
                  fill=(123, 35, 53))
    return img.resize((w, h), Image.LANCZOS)


class HeroBanner(tk.Canvas):
    """Banner responsif zamrud dengan teks sambutan dan strip pucuk rebung."""

    def __init__(self, parent, tinggi, judul, sub="", ukuran=30):
        super().__init__(parent, height=tinggi, bg=ZAMRUD,
                         highlightthickness=0)
        self.tinggi = tinggi
        self.judul  = judul
        self.sub    = sub
        self.ukuran = ukuran
        self._lebar = 0
        self.bind("<Configure>", self._gambar)

    def _gambar(self, e):
        if e.width < 80 or e.width == self._lebar:
            return
        self._lebar = e.width
        self.foto = ImageTk.PhotoImage(_buat_banner_hero(e.width, self.tinggi))
        self.delete("all")
        self.create_image(0, 0, anchor="nw", image=self.foto)
        # Dekorasi garis emas tipis di atas teks
        pad_x = 36
        self.create_rectangle(pad_x, self.tinggi*0.18,
                               pad_x + 48, self.tinggi*0.18 + 3,
                               fill=EMAS, outline="")
        # Judul
        self.create_text(pad_x, self.tinggi*0.35,
                         text=self.judul, fill="white", anchor="w",
                         font=(SERIF, self.ukuran, "bold"))
        # Sub
        if self.sub:
            self.create_text(pad_x, self.tinggi*0.35 + self.ukuran + 10,
                             text=self.sub, fill=EMAS_LT, anchor="w",
                             font=(SANS, 12))


class SidebarBrand(tk.Canvas):
    """Brand header sidebar: teks zamrud tua, strip pucuk rebung di bawah."""

    BRAND_H  = 90   # tinggi zona teks
    STRIP_H  = 14   # tinggi strip pucuk rebung pembatas

    def __init__(self, parent):
        total = self.BRAND_H + self.STRIP_H
        super().__init__(parent, height=total, bg=ZAMRUD,
                         highlightthickness=0)
        self._lebar = 0
        self.bind("<Configure>", self._gambar)

    def _gambar(self, e):
        if e.width < 20 or e.width == self._lebar:
            return
        self._lebar = e.width
        self.delete("all")

        # --- zona teks (bg zamrud solid)
        self.create_rectangle(0, 0, e.width, self.BRAND_H,
                               fill=ZAMRUD, outline="")

        # Judul "Bengkalis Kami"
        self.create_text(e.width // 2, 32,
                         text="Bengkalis Kami",
                         fill="white", anchor="center",
                         font=(SERIF, 15, "bold"))

        # Sub-judul kuning emas
        self.create_text(e.width // 2, 56,
                         text="Budaya Negeri Istimewa",
                         fill=EMAS_LT, anchor="center",
                         font=(SANS, 10))

        # Garis pemisah tipis emas
        self.create_rectangle(0, self.BRAND_H - 1, e.width, self.BRAND_H,
                               fill=EMAS, outline="")

        # --- strip pucuk rebung (pembatas bawah, tidak menyentuh teks)
        strip_img = _buat_strip_pucuk(e.width, self.STRIP_H,
                                       bg_rgb=(11, 59, 46))
        self._strip = ImageTk.PhotoImage(strip_img)
        self.create_image(0, self.BRAND_H, anchor="nw", image=self._strip)


def judul_halaman(parent, judul, sub=""):
    ctk.CTkLabel(parent, text=judul, font=font(26, True, True),
                 text_color=TEKS, anchor="w").pack(fill="x", padx=4, pady=(4, 0))
    if sub:
        ctk.CTkLabel(parent, text=sub, font=font(13), text_color=REDUP,
                     anchor="w").pack(fill="x", padx=4)


class Halaman(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.db  = app.db


# =========================================================== FRONT END
class PanelDetail(ctk.CTkScrollableFrame):
    """Panel detail konten: pita kategori berwarna, judul, gambar, deskripsi."""

    def __init__(self, parent, db):
        super().__init__(parent, fg_color=KREM_KARTU, corner_radius=12,
                         border_width=1, border_color=BORDER)
        self.db = db
        self.kosong()

    def kosong(self):
        bersihkan_frame(self)
        ctk.CTkLabel(self, text="📖", font=font(54)).pack(pady=(90, 6))
        ctk.CTkLabel(self, text="Pilih konten di sebelah kiri",
                     font=font(17, True, True), text_color=TEKS).pack()
        ctk.CTkLabel(self, text="Detail, gambar, dan video akan tampil di sini.",
                     font=font(13), text_color=REDUP).pack(pady=4)

    def tampil(self, obj):
        bersihkan_frame(self)
        warna = WARNA[obj.kategori]
        kepala = ctk.CTkFrame(self, fg_color=warna, corner_radius=12)
        kepala.pack(fill="x", padx=6, pady=(6, 10))
        # badge kategori
        ctk.CTkLabel(kepala,
                     text=f"{IKON[obj.kategori]}  {KATEGORI[obj.kategori]['label']}",
                     font=font(11, True), text_color=warna, fg_color="white",
                     corner_radius=20, padx=12, pady=3).pack(
            anchor="w", padx=18, pady=(16, 6))
        ctk.CTkLabel(kepala, text=obj.judul, font=font(24, True, True),
                     text_color="white", wraplength=520, justify="left",
                     anchor="w").pack(anchor="w", padx=18, pady=(0, 18))
        self.galeri_ui(obj.galeri, warna)
        ctk.CTkLabel(self, text=obj.tampilkan(), font=font(14),
                     text_color=TEKS, wraplength=540, justify="left",
                     anchor="w").pack(anchor="w", padx=14, pady=10)
        if obj.kategori == "kesenian":
            tombol(self, "▶  Putar Video", lambda: self.putar(obj),
                   HIJAU_OK, 160, 40).pack(anchor="w", padx=14, pady=10)

    def galeri_ui(self, paths, warna):
        ada = [p for p in paths if os.path.isfile(self.db.resolve(p))]
        if not ada:
            return
        besar = ctk.CTkLabel(self, text="")
        besar.pack(padx=12, pady=(6, 2))
        thumbs, nomor = [], {"i": 0}
        info = ctk.CTkLabel(self, text="", font=font(12), text_color=REDUP)

        def buka(i):
            nomor["i"] = i % len(ada)
            img = muat_gambar(self.db, ada[nomor["i"]], (540, 320))
            besar.configure(image=img)
            besar.image = img
            info.configure(text=f"Foto {nomor['i']+1} dari {len(ada)}")
            for j, t in enumerate(thumbs):
                t.configure(border_width=3 if j == nomor["i"] else 0)

        if len(ada) > 1:
            nav = ctk.CTkFrame(self, fg_color="transparent")
            nav.pack(pady=2)
            tombol(nav, "‹", lambda: buka(nomor["i"]-1), warna, 40, 30).pack(
                side="left", padx=6)
            info.pack(in_=nav, side="left", padx=6)
            tombol(nav, "›", lambda: buka(nomor["i"]+1), warna, 40, 30).pack(
                side="left", padx=6)
            strip = ctk.CTkScrollableFrame(self, orientation="horizontal",
                                           height=84, fg_color="transparent")
            strip.pack(fill="x", padx=12, pady=(2, 6))
            for j, p in enumerate(ada):
                im = muat_gambar(self.db, p, (76, 54))
                t = ctk.CTkButton(strip, text="", image=im, width=80, height=58,
                                  fg_color="#EEE9DE", hover_color="#E4DDD0",
                                  border_color=warna, corner_radius=8,
                                  command=lambda x=j: buka(x), cursor="hand2")
                t.pack(side="left", padx=3)
                thumbs.append(t)
        buka(0)

    def putar(self, obj):
        try:
            obj.putarVideo(self.db)
        except Exception as e:
            messagebox.showwarning("Video", str(e))


class HalamanKonten(Halaman):
    """Daftar + detail satu kategori. kategori=None → mode pencarian."""

    def __init__(self, parent, app, kategori=None, kata=""):
        super().__init__(parent, app)
        self.kategori, self.dipilih = kategori, None
        warna = WARNA.get(kategori, ZAMRUD_LT)

        kiri = kartu(self, width=320)
        kiri.pack(side="left", fill="y", padx=(0, 12))
        kiri.pack_propagate(False)
        # pita warna kategori
        ctk.CTkFrame(kiri, height=5, fg_color=warna,
                     corner_radius=0).pack(fill="x", padx=14, pady=(1, 0))

        if kategori:
            ctk.CTkLabel(kiri,
                         text=f"{IKON[kategori]}  {KATEGORI[kategori]['label']}",
                         font=font(20, True, True), text_color=TEKS).pack(
                anchor="w", padx=18, pady=(14, 8))
        else:
            ctk.CTkLabel(kiri, text="🔎  Pencarian",
                         font=font(20, True, True), text_color=TEKS).pack(
                anchor="w", padx=18, pady=(14, 8))
            baris = ctk.CTkFrame(kiri, fg_color="transparent")
            baris.pack(fill="x", padx=14)
            self.entry_cari = entry(baris,
                                    placeholder_text="Cari budaya Bengkalis...")
            self.entry_cari.pack(side="left", fill="x", expand=True)
            self.entry_cari.bind("<Return>", lambda e: self.muat())
            tombol(baris, "Cari", self.muat, ZAMRUD_LT, 60, 38).pack(
                side="left", padx=(6, 0))
            if kata:
                self.entry_cari.insert(0, kata)

        self.daftar = ctk.CTkScrollableFrame(kiri, fg_color="transparent")
        self.daftar.pack(fill="both", expand=True, padx=6, pady=8)
        self.detail = PanelDetail(self, self.db)
        self.detail.pack(side="left", fill="both", expand=True)
        if kategori or kata:
            self.muat()

    def pilih(self, obj, btn):
        if self.dipilih and self.dipilih.winfo_exists():
            self.dipilih.configure(fg_color="transparent")
        btn.configure(fg_color="#EDF5EF")
        self.dipilih = btn
        self.detail.tampil(obj)

    def muat(self):
        bersihkan_frame(self.daftar)
        self.detail.kosong()
        if self.kategori:
            data = self.db.daftar(self.kategori)
        else:
            kata = self.entry_cari.get().strip()
            if not kata:
                ctk.CTkLabel(self.daftar,
                             text="Ketik kata kunci,\nlalu tekan Cari.",
                             text_color=REDUP, font=font(13)).pack(pady=30)
                return
            data = self.db.cari(kata)
        if not data:
            ctk.CTkLabel(self.daftar,
                         text="Tidak ada hasil.\nCoba kata kunci lain.",
                         text_color=REDUP, font=font(13)).pack(pady=30)
        for obj in data:
            teks = f"{IKON[obj.kategori]}  {obj.judul}"
            if not self.kategori:
                teks += f"\n      {KATEGORI[obj.kategori]['label']}"
            b = ctk.CTkButton(
                self.daftar, text=teks, anchor="w",
                fg_color="transparent", text_color=TEKS,
                hover_color="#EDF5EF", height=44, corner_radius=10,
                font=font(13), cursor="hand2",
            )
            b.configure(command=lambda o=obj, x=b: self.pilih(o, x))
            b.pack(fill="x", pady=2)


# ============================================================= BERANDA
class GirdKategori(ctk.CTkFrame):
    """Grid kartu 5 kategori: responsif 5 / 3 / 2 kolom."""

    def __init__(self, parent, jumlah, app):
        super().__init__(parent, fg_color="transparent")
        self.app    = app
        self.jumlah = jumlah
        self._kartu = []
        self._buat()
        self.bind("<Configure>", self._reflow)

    def _buat(self):
        bersihkan_frame(self)
        self._kartu = []
        for kat, cfg in KATEGORI.items():
            k = ctk.CTkFrame(self, fg_color=KREM_KARTU, corner_radius=12,
                             border_width=1, border_color=BORDER, cursor="hand2")
            # pita warna atas
            ctk.CTkFrame(k, height=5, fg_color=WARNA[kat],
                         corner_radius=0).pack(fill="x", padx=14, pady=(1, 0))
            ctk.CTkLabel(k, text=IKON[kat], font=font(32)).pack(pady=(14, 2))
            ctk.CTkLabel(k, text=cfg["label"], font=font(13, True),
                         text_color=TEKS).pack()
            ctk.CTkLabel(k, text=DESKRIPSI_KAT[kat], font=font(11),
                         text_color=REDUP, wraplength=140).pack(pady=(2, 4))
            # badge jumlah
            ctk.CTkLabel(k, text=f"{self.jumlah[kat]} konten",
                         font=font(11, True), text_color="white",
                         fg_color=WARNA[kat], corner_radius=20,
                         padx=10, pady=2).pack(pady=(2, 14))
            klik(k, lambda x=kat: self.app.tampil_kategori(x))
            hover_kartu(k)
            self._kartu.append(k)

    def _reflow(self, e=None):
        w = self.winfo_width()
        if w < 50:
            return
        ncol = 5 if w >= 950 else (3 if w >= 650 else 2)
        for i, k in enumerate(self._kartu):
            self.grid_columnconfigure(i % ncol, weight=1, uniform="kat")
            k.grid(row=i // ncol, column=i % ncol, padx=5, pady=6, sticky="nsew")


class Beranda(Halaman):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        isi = ctk.CTkScrollableFrame(self, fg_color="transparent")
        isi.pack(fill="both", expand=True)

        # --- Hero Banner
        HeroBanner(
            isi, 220,
            "Selamat Datang di Bengkalis Kami",
            "Portal budaya Kabupaten Bengkalis",
            22,
        ).pack(fill="x", pady=(0, 18))

        # --- Search bar
        cari_frame = kartu(isi)
        cari_frame.pack(fill="x", pady=(0, 20))
        ctk.CTkLabel(cari_frame, text="Mau tahu apa hari ini?",
                     font=font(14, True), text_color=TEKS).pack(
            side="left", padx=(18, 12), pady=14)
        self.kata = entry(cari_frame,
                          placeholder_text="Misalnya: zapin, lempuk, lampu colok")
        self.kata.pack(side="left", fill="x", expand=True, pady=14)
        self.kata.bind("<Return>", lambda e: self.cari())
        b_cari = ctk.CTkButton(
            cari_frame, text="Cari", command=self.cari,
            width=90, height=38, corner_radius=10,
            fg_color=EMAS, hover_color=gelap(EMAS),
            text_color=ZAMRUD, font=font(13, True), cursor="hand2",
        )
        b_cari.pack(side="left", padx=14)

        # --- Jelajahi Budaya
        ctk.CTkLabel(isi, text="Jelajahi Budaya", font=font(20, True, True),
                     text_color=ZAMRUD, anchor="w").pack(
            fill="x", padx=4, pady=(0, 10))
        jumlah = self.db.hitung()
        self._grid = GirdKategori(isi, jumlah, app)
        self._grid.pack(fill="x", pady=(0, 4))

        # --- Konten Terbaru
        ctk.CTkLabel(isi, text="Konten Terbaru", font=font(20, True, True),
                     text_color=ZAMRUD, anchor="w").pack(
            fill="x", padx=4, pady=(22, 10))
        for kat, judul in self.db.terbaru(5):
            self._buat_item_terbaru(isi, kat, judul, app)

    def _buat_item_terbaru(self, parent, kat, judul, app):
        baris = ctk.CTkFrame(parent, fg_color=KREM_KARTU, corner_radius=12,
                             border_width=1, border_color=BORDER, cursor="hand2")
        baris.pack(fill="x", pady=4)
        baris.grid_columnconfigure(1, weight=1)
        # strip warna kiri
        ctk.CTkFrame(baris, width=4, height=36, fg_color=WARNA[kat],
                     corner_radius=2).grid(row=0, column=0, padx=(12, 8), pady=12)
        ctk.CTkLabel(baris, text=f"{IKON[kat]}  {judul}", font=font(14),
                     text_color=TEKS, anchor="w").grid(
            row=0, column=1, sticky="w", pady=12)
        # badge kategori kanan
        ctk.CTkLabel(baris, text=KATEGORI[kat]["label"], font=font(11, True),
                     text_color="white", fg_color=WARNA[kat],
                     corner_radius=20, padx=10, pady=3).grid(
            row=0, column=2, padx=16)
        klik(baris, lambda x=kat: app.tampil_kategori(x))
        hover_kartu(baris)

    def cari(self):
        self.app.tampil(HalamanKonten, None, self.kata.get().strip(), key="cari")


# ============================================================= TENTANG
class Tentang(Halaman):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        isi = ctk.CTkScrollableFrame(self, fg_color="transparent")
        isi.pack(fill="both", expand=True)
        HeroBanner(isi, 150, "Tentang Aplikasi",
                   "Budaya Bengkalis dalam satu genggaman", 24).pack(
            fill="x", pady=(0, 14))
        k = kartu(isi)
        k.pack(fill="x", pady=4)
        ctk.CTkLabel(
            k, wraplength=760, justify="left", font=font(14),
            text_color=TEKS,
            text=(
                "Bengkalis Kami adalah aplikasi desktop untuk memperkenalkan dan "
                "mendokumentasikan budaya Kabupaten Bengkalis: Sejarah, Makanan Khas, "
                "Pakaian Adat, Kesenian, dan Tradisi.\n\n"
                "Pengunjung dapat melihat dan mencari konten tanpa login. Admin login "
                "untuk mengelola konten, media, dan akun admin."
            ),
        ).pack(padx=22, pady=20, anchor="w")

        ctk.CTkLabel(isi, text="Tim Pengembang", font=font(20, True, True),
                     text_color=ZAMRUD, anchor="w").pack(
            fill="x", padx=4, pady=(18, 8))
        grid = ctk.CTkFrame(isi, fg_color="transparent")
        grid.pack(fill="x")
        for i, (nama, nim) in enumerate([
            ("Fitrizalina", "6404250028"),
            ("Farhan Ikhwan", "6404250057"),
            ("Ikhwanul Fahmy", "6404250048"),
        ]):
            grid.grid_columnconfigure(i, weight=1, uniform="d")
            c = kartu(grid)
            c.grid(row=0, column=i, padx=5, sticky="nsew")
            ctk.CTkLabel(c, text=nama[0], width=52, height=52,
                         corner_radius=26, fg_color=ZAMRUD_LT,
                         text_color="white", font=font(22, True, True)).pack(
                pady=(18, 8))
            ctk.CTkLabel(c, text=nama, font=font(14, True),
                         text_color=TEKS).pack()
            ctk.CTkLabel(c, text=nim, font=font(12),
                         text_color=REDUP).pack(pady=(0, 18))
        ctk.CTkLabel(
            isi, justify="left", anchor="w", font=font(13), text_color=REDUP,
            text=(
                "Dosen pengampu: Zuliar Effendi, M.Kom\n"
                "Program Studi Keamanan Sistem Informasi\n"
                "Politeknik Negeri Bengkalis"
            ),
        ).pack(fill="x", padx=6, pady=16)


# ============================================================= LOGIN
class HalamanLogin(Halaman):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        # background krem
        self.configure(fg_color=KREM)
        box = ctk.CTkFrame(self, fg_color=KREM_KARTU, corner_radius=16,
                           border_width=1, border_color=BORDER, width=420)
        box.place(relx=.5, rely=.45, anchor="center")
        # header box
        hdr = ctk.CTkFrame(box, fg_color=ZAMRUD, corner_radius=12,
                           height=90)
        hdr.pack(fill="x", padx=1, pady=(1, 0))
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="🔐  Login Admin", font=font(20, True, True),
                     text_color="white").pack(pady=(18, 2))
        ctk.CTkLabel(hdr, text="Kelola konten budaya Bengkalis",
                     font=font(11), text_color=EMAS_LT).pack()

        self.user = entry(box, placeholder_text="Username", width=320)
        self.user.pack(pady=(24, 8), padx=50)
        self.pw = entry(box, placeholder_text="Password", show="•", width=320)
        self.pw.pack(pady=8, padx=50)
        self.pw.bind("<Return>", lambda e: self.masuk())
        self.lihat = ctk.CTkCheckBox(
            box, text="Tampilkan password", font=font(12),
            text_color=REDUP, fg_color=ZAMRUD_LT, command=self.toggle)
        self.lihat.pack(anchor="w", padx=52, pady=2)
        self.pesan = ctk.CTkLabel(box, text="", text_color=MAROON,
                                  font=font(12))
        self.pesan.pack(pady=(4, 0))
        tombol(box, "Masuk", self.masuk, ZAMRUD_LT, 320, 42).pack(
            pady=(6, 28), padx=50)
        self.user.focus()

    def toggle(self):
        self.pw.configure(show="" if self.lihat.get() else "•")

    def masuk(self):
        admin, err = self.db.login(self.user.get().strip(), self.pw.get())
        if admin:
            self.app.admin = admin
            self.app.bangun_menu()
            self.app.tampil_dashboard()
        else:
            self.pesan.configure(text=err)


# =========================================================== BACK END
class Dashboard(Halaman):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        isi = ctk.CTkScrollableFrame(self, fg_color="transparent")
        isi.pack(fill="both", expand=True)
        HeroBanner(
            isi, 150,
            f"Selamat datang, {app.admin['nama_lengkap']}",
            "Ringkasan konten Bengkalis Kami", 22,
        ).pack(fill="x", pady=(0, 14))

        jumlah = self.db.hitung()
        total  = sum(jumlah.values())
        maks   = max(max(jumlah.values()), 1)

        grid = ctk.CTkFrame(isi, fg_color="transparent")
        grid.pack(fill="x")
        item = [("total", "Total konten", total, ZAMRUD, "📚")] + [
            (k, c["label"], jumlah[k], WARNA[k], IKON[k])
            for k, c in KATEGORI.items()
        ]
        for i, (kat, nama, n, warna, ikon) in enumerate(item):
            grid.grid_columnconfigure(i, weight=1, uniform="s")
            k = kartu(grid)
            k.grid(row=0, column=i, padx=4, sticky="nsew")
            ctk.CTkFrame(k, height=5, fg_color=warna,
                         corner_radius=0).pack(fill="x", padx=14, pady=(1, 0))
            ctk.CTkLabel(k, text=ikon, font=font(20)).pack(pady=(10, 0))
            ctk.CTkLabel(k, text=str(n), font=font(28, True, True),
                         text_color=warna).pack()
            ctk.CTkLabel(k, text=nama, font=font(12),
                         text_color=REDUP).pack(pady=(0, 12))

        bawah = ctk.CTkFrame(isi, fg_color="transparent")
        bawah.pack(fill="x", pady=14)
        bawah.grid_columnconfigure((0, 1), weight=1, uniform="b")
        dist = kartu(bawah)
        dist.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        ctk.CTkLabel(dist, text="Sebaran konten", font=font(16, True, True),
                     text_color=TEKS).pack(anchor="w", padx=18, pady=(16, 8))
        for kat, cfg in KATEGORI.items():
            r = ctk.CTkFrame(dist, fg_color="transparent")
            r.pack(fill="x", padx=18, pady=4)
            ctk.CTkLabel(r, text=cfg["label"], width=100, anchor="w",
                         font=font(12), text_color=TEKS).pack(side="left")
            p = ctk.CTkProgressBar(r, height=10, progress_color=WARNA[kat],
                                   fg_color="#E6E0D6")
            p.set(jumlah[kat] / maks)
            p.pack(side="left", fill="x", expand=True, padx=8)
            ctk.CTkLabel(r, text=str(jumlah[kat]), width=24, font=font(12, True),
                         text_color=TEKS).pack(side="left")
        ctk.CTkLabel(dist, text="").pack(pady=2)

        akt = kartu(bawah)
        akt.grid(row=0, column=1, padx=(6, 0), sticky="nsew")
        ctk.CTkLabel(akt, text="Aktivitas terbaru", font=font(16, True, True),
                     text_color=TEKS).pack(anchor="w", padx=18, pady=(16, 8))
        for kat, judul in self.db.terbaru(5):
            ctk.CTkLabel(akt, text=f"{IKON[kat]}  {judul}", anchor="w",
                         font=font(13), text_color=TEKS).pack(
                fill="x", padx=18, pady=3)
        ctk.CTkLabel(akt, text="").pack(pady=2)

        ctk.CTkLabel(isi, text="Aksi cepat", font=font(16, True, True),
                     text_color=TEKS, anchor="w").pack(
            fill="x", padx=4, pady=(4, 6))
        aksi = ctk.CTkFrame(isi, fg_color="transparent")
        aksi.pack(fill="x")
        for kat, cfg in KATEGORI.items():
            tombol(aksi, f"+ {cfg['label']}",
                   lambda k=kat: app.tampil_admin(
                       KelolaKonten, k, key=f"kelola:{k}"),
                   WARNA[kat], 130).pack(side="left", padx=(0, 8))


class KelolaKonten(Halaman):
    def __init__(self, parent, app, kat):
        super().__init__(parent, app)
        self.kat, self.cfg, self.edit_id = kat, KATEGORI[kat], None
        warna = WARNA[kat]

        kiri = ctk.CTkScrollableFrame(self, width=340, fg_color=KREM_KARTU,
                                      corner_radius=12, border_width=1,
                                      border_color=BORDER)
        kiri.pack(side="left", fill="y", padx=(0, 12))
        ctk.CTkLabel(kiri, text=f"{IKON[kat]}  Form {self.cfg['label']}",
                     font=font(18, True, True), text_color=warna,
                     anchor="w").pack(fill="x", padx=16, pady=(12, 2))
        self.w = {}
        self._field(kiri, "judul", "Judul", "str")
        self._field(kiri, "deskripsi", "Deskripsi", "text")
        self._field(kiri, "gambar", "Foto (boleh lebih dari satu)", "gambar")
        for kolom, label, tipe in self.cfg["kolom"]:
            self._field(kiri, kolom, label, tipe)
        self.btn_simpan = tombol(kiri, "Simpan ke database",
                                 self.simpan, warna, 280, 40)
        self.btn_simpan.pack(pady=(20, 6), padx=16)
        tombol(kiri, "Bersihkan form", self.bersihkan, ABU, 280, 36).pack(
            pady=4, padx=16)

        kanan = kartu(self)
        kanan.pack(side="left", fill="both", expand=True)
        ctk.CTkLabel(kanan, text=f"Data {self.cfg['label']}",
                     font=font(18, True, True), text_color=TEKS,
                     anchor="w").pack(fill="x", padx=18, pady=(16, 4))
        self.list_frame = ctk.CTkScrollableFrame(kanan, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.muat()

    def _field(self, parent, nama, label, tipe):
        label_form(parent, label)
        if tipe == "text":
            w = ctk.CTkTextbox(parent, height=100, border_width=1,
                               border_color="#C5C0B5", corner_radius=10,
                               fg_color=KREM_KARTU, font=font(13))
            w.pack(fill="x", padx=16)
        elif tipe == "gambar":
            w = FormGaleri(parent)
            w.pack(fill="x", padx=16)
        elif tipe == "video":
            baris = ctk.CTkFrame(parent, fg_color="transparent")
            baris.pack(fill="x", padx=16)
            w = entry(baris)
            w.pack(side="left", fill="x", expand=True)
            tombol(baris, "Pilih",
                   lambda e=w, t=tipe: self.pilih_file(e, t),
                   ABU, 60, 38).pack(side="left", padx=(5, 0))
        else:
            w = entry(parent)
            w.pack(fill="x", padx=16)
        self.w[nama] = w

    def pilih_file(self, ent, tipe):
        jenis = ([(("Gambar", "*.png *.jpg *.jpeg *.gif *.webp *.bmp"))]
                 if tipe == "gambar"
                 else [("Video", "*.mp4 *.avi *.mkv *.mov *.webm")])
        path = filedialog.askopenfilename(
            title="Pilih file",
            filetypes=jenis + [("Semua file", "*.*")])
        if path:
            isi_nilai(ent, path)

    def bersihkan(self):
        for w in self.w.values():
            isi_nilai(w, "")
        self.edit_id = None
        self.btn_simpan.configure(text="Simpan ke database")

    def simpan(self):
        judul = ambil_nilai(self.w["judul"])
        if not judul:
            messagebox.showwarning("Validasi", "Judul wajib diisi.")
            return
        extra = {}
        try:
            galeri = [self.db.simpan_media(p)
                      for p in ambil_nilai(self.w["gambar"])]
            for kolom, label, tipe in self.cfg["kolom"]:
                v = ambil_nilai(self.w[kolom])
                if tipe == "int":
                    v = int(v) if v else None
                elif (tipe == "video" and v
                      and not v.lower().startswith(("http://", "https://"))):
                    v = self.db.simpan_media(v)
                extra[kolom] = v
        except ValueError:
            messagebox.showwarning("Validasi", f"{label} harus berupa angka.")
            return
        except FileNotFoundError as e:
            messagebox.showwarning("File", str(e))
            return
        obj = KELAS[self.kat](
            self.edit_id, judul, ambil_nilai(self.w["deskripsi"]),
            galeri[0] if galeri else "", galeri=galeri, **extra,
        )
        obj.simpanKeDatabase(self.db)
        self.bersihkan()
        self.muat()
        messagebox.showinfo("Berhasil", "Data berhasil disimpan ke database.")

    def ubah(self, obj):
        self.bersihkan()
        self.edit_id = obj.id
        isi_nilai(self.w["judul"], obj.judul)
        isi_nilai(self.w["deskripsi"], obj.deskripsi)
        isi_nilai(self.w["gambar"], obj.galeri)
        for kolom, _, _ in self.cfg["kolom"]:
            isi_nilai(self.w[kolom], obj.extra.get(kolom))
        self.btn_simpan.configure(text="Simpan perubahan")

    def hapus(self, obj):
        if messagebox.askyesno("Konfirmasi", f"Hapus '{obj.judul}'?"):
            self.db.hapus(obj.id)
            if self.edit_id == obj.id:
                self.bersihkan()
            self.muat()

    def muat(self):
        bersihkan_frame(self.list_frame)
        data = self.db.daftar(self.kat)
        if not data:
            ctk.CTkLabel(self.list_frame,
                         text="Belum ada data.\nIsi form di sebelah kiri untuk menambah.",
                         text_color=REDUP).pack(pady=30)
        for obj in data:
            baris = ctk.CTkFrame(self.list_frame, fg_color="#F5F3EE",
                                 corner_radius=10)
            baris.pack(fill="x", pady=3, padx=2)
            baris.grid_columnconfigure(1, weight=1)
            ctk.CTkFrame(baris, width=5, height=30,
                         fg_color=WARNA[self.kat], corner_radius=3).grid(
                row=0, column=0, padx=(8, 4), pady=8)
            ctk.CTkLabel(baris, text=obj.judul, anchor="w", wraplength=240,
                         justify="left", font=font(13, True),
                         text_color=TEKS).grid(
                row=0, column=1, sticky="w", padx=6)
            ctk.CTkLabel(baris, text=obj.ringkas(), anchor="w", width=120,
                         font=font(12), text_color=REDUP).grid(
                row=0, column=2, padx=6)
            tombol(baris, "Ubah", lambda o=obj: self.ubah(o),
                   ORANYE, 60, 30).grid(row=0, column=3, padx=3)
            tombol(baris, "Hapus", lambda o=obj: self.hapus(o),
                   MAROON, 60, 30).grid(row=0, column=4, padx=(3, 8))


class KelolaMedia(Halaman):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        panel = kartu(self)
        panel.pack(fill="both", expand=True)
        atas = ctk.CTkFrame(panel, fg_color="transparent")
        atas.pack(fill="x", padx=18, pady=14)
        ctk.CTkLabel(atas, text="🖼  Kelola Media", font=font(20, True, True),
                     text_color=TEKS).pack(side="left")
        tombol(atas, "+ Unggah media", self.unggah, ZAMRUD_LT, 150, 38).pack(
            side="right")
        self.list_frame = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.muat()

    def unggah(self):
        paths = filedialog.askopenfilenames(title="Pilih gambar / video")
        try:
            for p in paths:
                self.db.simpan_media(p)
        except Exception as e:
            messagebox.showerror("Gagal", str(e))
        self.muat()

    def hapus(self, nama):
        dipakai = self.db.pemakaian_media(nama)
        pesan = f"Hapus file '{nama}'?"
        if dipakai:
            pesan += f"\n\nFile dipakai {dipakai} konten; referensinya akan dikosongkan."
        if messagebox.askyesno("Konfirmasi", pesan):
            self.db.hapus_media(nama)
            self.muat()

    def muat(self):
        bersihkan_frame(self.list_frame)
        files = self.db.daftar_media()
        if not files:
            ctk.CTkLabel(self.list_frame,
                         text="Belum ada media.\nKlik Unggah media untuk menambah.",
                         text_color=REDUP).pack(pady=30)
        for nama in files:
            ukuran = os.path.getsize(os.path.join(MEDIA_DIR, nama)) / 1024
            video  = nama.lower().endswith((".mp4", ".avi", ".mkv", ".mov", ".webm"))
            baris  = ctk.CTkFrame(self.list_frame, fg_color="#F5F3EE",
                                  corner_radius=10)
            baris.pack(fill="x", pady=3, padx=2)
            baris.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(baris, text="🎞" if video else "🖼", font=font(20),
                         width=40).grid(row=0, column=0, padx=(8, 0), pady=8)
            ctk.CTkLabel(baris, text=nama, anchor="w", font=font(13, True),
                         text_color=TEKS).grid(row=0, column=1, sticky="w", padx=8)
            ctk.CTkLabel(baris,
                         text=f"{ukuran:,.0f} KB  |  dipakai {self.db.pemakaian_media(nama)}x",
                         font=font(12), text_color=REDUP).grid(
                row=0, column=2, padx=8)
            tombol(baris, "Buka",
                   lambda n=nama: buka_file(os.path.join(MEDIA_DIR, n)),
                   HIJAU_OK, 60, 30).grid(row=0, column=3, padx=3)
            tombol(baris, "Hapus", lambda n=nama: self.hapus(n),
                   MAROON, 60, 30).grid(row=0, column=4, padx=(3, 8))


class KelolaAdmin(Halaman):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.edit_id = None
        kiri = kartu(self, width=340)
        kiri.pack(side="left", fill="y", padx=(0, 12))
        kiri.pack_propagate(False)
        ctk.CTkLabel(kiri, text="👤  Form Admin", font=font(18, True, True),
                     text_color=TEKS, anchor="w").pack(
            fill="x", padx=16, pady=(16, 4))
        self.username = self._entry(kiri, "Username")
        self.nama     = self._entry(kiri, "Nama lengkap")
        self.password = self._entry(kiri,
                                    "Password (kosongkan jika tidak diubah)", True)
        label_form(kiri, "Status")
        self.status = ctk.CTkOptionMenu(
            kiri, values=["aktif", "nonaktif"], height=36,
            fg_color=ZAMRUD_LT, button_color=gelap(ZAMRUD_LT), corner_radius=10)
        self.status.pack(fill="x", padx=16)
        self.btn = tombol(kiri, "Tambah admin", self.simpan, ZAMRUD_LT, 300, 40)
        self.btn.pack(pady=(22, 6), padx=16)
        tombol(kiri, "Bersihkan form", self.bersihkan, ABU, 300, 36).pack(
            pady=4, padx=16)

        kanan = kartu(self)
        kanan.pack(side="left", fill="both", expand=True)
        ctk.CTkLabel(kanan, text="Daftar admin", font=font(18, True, True),
                     text_color=TEKS, anchor="w").pack(
            fill="x", padx=18, pady=(16, 4))
        self.list_frame = ctk.CTkScrollableFrame(kanan, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.muat()

    def _entry(self, parent, label, rahasia=False):
        label_form(parent, label)
        e = entry(parent, show="•" if rahasia else "")
        e.pack(fill="x", padx=16)
        return e

    def bersihkan(self):
        for e in (self.username, self.nama, self.password):
            e.delete(0, "end")
        self.status.set("aktif")
        self.edit_id = None
        self.btn.configure(text="Tambah admin")

    def simpan(self):
        u = self.username.get().strip()
        n = self.nama.get().strip()
        p = self.password.get()
        s = self.status.get()
        try:
            if self.edit_id:
                if self.edit_id == self.app.admin["id"] and s == "nonaktif":
                    raise ValueError("Anda tidak dapat menonaktifkan akun sendiri.")
                self.db.ubah_admin(self.edit_id, u, n, s, p)
                if self.edit_id == self.app.admin["id"]:
                    self.app.admin.update(username=u, nama_lengkap=n)
            else:
                self.db.tambah_admin(u, n, p, s)
        except ValueError as e:
            messagebox.showwarning("Validasi", str(e))
            return
        self.bersihkan()
        self.muat()

    def ubah(self, a):
        self.bersihkan()
        self.edit_id = a["id"]
        self.username.insert(0, a["username"])
        self.nama.insert(0, a["nama_lengkap"])
        self.status.set(a["status"])
        self.btn.configure(text="Simpan perubahan")

    def toggle(self, a):
        baru = "nonaktif" if a["status"] == "aktif" else "aktif"
        if a["id"] == self.app.admin["id"] and baru == "nonaktif":
            messagebox.showwarning("Ditolak",
                                   "Anda tidak dapat menonaktifkan akun sendiri.")
            return
        try:
            self.db.ubah_admin(a["id"], a["username"], a["nama_lengkap"], baru)
        except ValueError as e:
            messagebox.showwarning("Ditolak", str(e))
        self.muat()

    def muat(self):
        bersihkan_frame(self.list_frame)
        for a in self.db.daftar_admin():
            baris = ctk.CTkFrame(self.list_frame, fg_color="#F5F3EE",
                                 corner_radius=10)
            baris.pack(fill="x", pady=3, padx=2)
            baris.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(baris, text=a["nama_lengkap"][:1].upper(),
                         width=36, height=36, corner_radius=18,
                         fg_color=ZAMRUD_LT, text_color="white",
                         font=font(15, True)).grid(
                row=0, column=0, padx=(10, 4), pady=8)
            ctk.CTkLabel(baris,
                         text=f"{a['nama_lengkap']}\n@{a['username']}",
                         anchor="w", justify="left", font=font(13),
                         text_color=TEKS).grid(row=0, column=1, sticky="w", padx=6)
            aktif = a["status"] == "aktif"
            ctk.CTkLabel(baris, text=a["status"], font=font(11, True),
                         text_color="white", corner_radius=20,
                         fg_color=HIJAU_OK if aktif else MAROON,
                         padx=10, pady=2).grid(row=0, column=2, padx=8)
            tombol(baris, "Ubah", lambda x=a: self.ubah(x),
                   ORANYE, 60, 30).grid(row=0, column=3, padx=3)
            tombol(baris, "Nonaktifkan" if aktif else "Aktifkan",
                   lambda x=a: self.toggle(x), ABU, 100, 30).grid(
                row=0, column=4, padx=(3, 8))


class PengaturanAkun(Halaman):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        isi = ctk.CTkScrollableFrame(self, fg_color="transparent")
        isi.pack(fill="both", expand=True)
        judul_halaman(isi, "Pengaturan akun",
                      "Perbarui profil dan keamanan akun Anda")
        wrap = ctk.CTkFrame(isi, fg_color="transparent")
        wrap.pack(fill="x", pady=12)
        wrap.grid_columnconfigure((0, 1), weight=1, uniform="p")
        p1, p2 = kartu(wrap), kartu(wrap)
        p1.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        p2.grid(row=0, column=1, padx=(6, 0), sticky="nsew")
        ctk.CTkLabel(p1, text="Profil", font=font(17, True, True),
                     text_color=TEKS, anchor="w").pack(
            fill="x", padx=18, pady=(16, 0))
        self.username = self._entry(p1, "Username")
        self.nama_lbl = self._entry(p1, "Nama lengkap")
        self.username.insert(0, app.admin["username"])
        self.nama_lbl.insert(0, app.admin["nama_lengkap"])
        tombol(p1, "Simpan profil", self.simpan_profil, ZAMRUD_LT, 200, 40).pack(
            pady=20, padx=16, anchor="w")
        ctk.CTkLabel(p2, text="Ubah password", font=font(17, True, True),
                     text_color=TEKS, anchor="w").pack(
            fill="x", padx=18, pady=(16, 0))
        self.lama      = self._entry(p2, "Password lama", True)
        self.baru      = self._entry(p2, "Password baru", True)
        self.konfirmasi = self._entry(p2, "Konfirmasi password baru", True)
        tombol(p2, "Ubah password", self.ubah_password, ORANYE, 200, 40).pack(
            pady=20, padx=16, anchor="w")

    def _entry(self, parent, label, rahasia=False):
        label_form(parent, label)
        e = entry(parent, show="•" if rahasia else "")
        e.pack(fill="x", padx=16)
        return e

    def simpan_profil(self):
        a = self.app.admin
        try:
            self.db.ubah_admin(a["id"], self.username.get().strip(),
                               self.nama_lbl.get().strip(), a["status"])
        except ValueError as e:
            messagebox.showwarning("Validasi", str(e))
            return
        a.update(username=self.username.get().strip(),
                 nama_lengkap=self.nama_lbl.get().strip())
        self.app.bangun_menu()
        messagebox.showinfo("Berhasil", "Profil berhasil diperbarui.")

    def ubah_password(self):
        if self.baru.get() != self.konfirmasi.get():
            messagebox.showwarning("Validasi", "Konfirmasi password tidak sama.")
            return
        try:
            self.db.ubah_password(self.app.admin["id"],
                                  self.lama.get(), self.baru.get())
        except ValueError as e:
            messagebox.showwarning("Validasi", str(e))
            return
        for e in (self.lama, self.baru, self.konfirmasi):
            e.delete(0, "end")
        messagebox.showinfo("Berhasil", "Password berhasil diubah.")


# ================================================================== APP
class App(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=KREM)
        self.db    = Database()
        self.admin = None
        self.nav   = {}
        self.title("Bengkalis Kami — Budaya Kabupaten Bengkalis")
        self.geometry("1280x760")
        self.minsize(1100, 660)
        ikon = os.path.join(BASE_DIR, "polbeng.ico")
        if os.path.isfile(ikon):
            self.after(300, lambda: self._pasang_ikon(ikon))

        # Sidebar lebar tetap 240 px
        self.sidebar = ctk.CTkFrame(self, width=240, fg_color=ZAMRUD,
                                    corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(side="left", fill="both", expand=True,
                            padx=16, pady=16)
        self.halaman = None
        self.bangun_menu()
        self.tampil_beranda()
        self.protocol("WM_DELETE_WINDOW", self.keluar_aplikasi)

    def _pasang_ikon(self, ikon):
        try:
            self.iconbitmap(ikon)
        except Exception:
            pass

    # ---- sidebar
    def _item(self, parent, key, teks, perintah):
        b = ctk.CTkButton(
            parent, text=teks, command=perintah, anchor="w",
            height=38, corner_radius=10,
            fg_color="transparent", hover_color=ZAMRUD_MED,
            text_color="#C8DDD5", font=font(13), cursor="hand2",
        )
        b.pack(fill="x", padx=10, pady=1)
        self.nav[key] = b

    def _grup(self, parent, teks):
        ctk.CTkLabel(parent, text=teks, font=font(10, True),
                     text_color="#5A8070", anchor="w").pack(
            fill="x", padx=20, pady=(14, 3))

    def bangun_menu(self):
        bersihkan_frame(self.sidebar)
        self.nav = {}

        # Brand header (teks + strip pucuk rebung terpisah)
        SidebarBrand(self.sidebar).pack(fill="x")

        pbb = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent",
                                     corner_radius=0)
        pbb.pack(fill="both", expand=True)

        self._grup(pbb, "JELAJAHI")
        self._item(pbb, "beranda", "🏠   Beranda", self.tampil_beranda)
        for kat, cfg in KATEGORI.items():
            self._item(pbb, f"kat:{kat}", f"{IKON[kat]}   {cfg['label']}",
                       lambda k=kat: self.tampil_kategori(k))
        self._item(pbb, "cari", "🔎   Pencarian",
                   lambda: self.tampil(HalamanKonten, None, key="cari"))

        if self.admin:
            self._grup(pbb, "PENGELOLAAN")
            self._item(pbb, "dashboard", "📊   Dashboard",
                       self.tampil_dashboard)
            for kat, cfg in KATEGORI.items():
                self._item(pbb, f"kelola:{kat}",
                           f"✏️   Kelola {cfg['label']}",
                           lambda k=kat: self.tampil_admin(
                               KelolaKonten, k, key=f"kelola:{k}"))
            self._item(pbb, "media", "🖼   Kelola Media",
                       lambda: self.tampil_admin(KelolaMedia, key="media"))
            self._item(pbb, "admin", "👥   Kelola Admin",
                       lambda: self.tampil_admin(KelolaAdmin, key="admin"))
            self._item(pbb, "akun", "⚙️   Pengaturan Akun",
                       lambda: self.tampil_admin(PengaturanAkun, key="akun"))

        # Footer sidebar
        bawah = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bawah.pack(fill="x", side="bottom", pady=(4, 10))

        # Garis pemisah emas tipis
        ctk.CTkFrame(bawah, height=1, fg_color="#1E5040",
                     corner_radius=0).pack(fill="x", padx=0, pady=(0, 8))

        self._item(bawah, "tentang", "ℹ️   Tentang Aplikasi",
                   lambda: self.tampil(Tentang, key="tentang"))

        if self.admin:
            ctk.CTkLabel(bawah,
                         text=f"Masuk sebagai {self.admin['nama_lengkap']}",
                         font=font(10), text_color="#5A8070", anchor="w").pack(
                fill="x", padx=20, pady=(6, 2))
            tombol(bawah, "Keluar", self.logout, MAROON, 216, 34).pack(
                padx=12, pady=4)
        else:
            # Tombol Login Admin — gaya subtle / sekunder
            btn_login = ctk.CTkButton(
                bawah,
                text="🔐  Login Admin",
                command=self.tampil_login,
                width=216, height=34,
                corner_radius=8,
                fg_color="transparent",
                hover_color=ZAMRUD_MED,
                border_width=1,
                border_color="#2A4D43",
                text_color="#94B0A7",
                font=font(12),
                cursor="hand2",
            )
            btn_login.pack(padx=12, pady=(6, 4))

    def set_aktif(self, key):
        for k, b in self.nav.items():
            aktif = k == key
            b.configure(
                fg_color=ZAMRUD_LT if aktif else "transparent",
                text_color=EMAS if aktif else "#C8DDD5",
            )

    # ---- navigasi
    def tampil(self, kelas, *args, key=None):
        if self.halaman is not None:
            self.halaman.destroy()
        self.halaman = kelas(self.container, self, *args)
        self.halaman.pack(fill="both", expand=True)
        self.set_aktif(key)

    def tampil_admin(self, kelas, *args, key=None):
        if not self.admin:
            self.tampil_login()
            return
        self.tampil(kelas, *args, key=key)

    def tampil_beranda(self):
        self.tampil(Beranda, key="beranda")

    def tampil_kategori(self, kat):
        self.tampil(HalamanKonten, kat, key=f"kat:{kat}")

    def tampil_login(self):
        self.tampil(HalamanLogin)

    def tampil_dashboard(self):
        self.tampil_admin(Dashboard, key="dashboard")

    def logout(self):
        self.admin = None
        self.bangun_menu()
        self.tampil_beranda()

    def keluar_aplikasi(self):
        self.db.conn.close()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
