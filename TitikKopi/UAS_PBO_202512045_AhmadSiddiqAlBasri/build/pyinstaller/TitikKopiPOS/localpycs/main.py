import ctypes
import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from pathlib import Path

from models import ProdukTitikKopi, MinumanCoffee, MinumanNonCoffee
from database import BasisDataTitikKopi
from exceptions import TitikKopiError, InputKosongError, NilaiTidakValidError

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk
    ADA_PIL = True
except ImportError:
    ADA_PIL = False

DAFTAR_CABANG = ["Gunsar", "PKM", "Loktuan", "RS Badak / BU", "YABIS"]

BASE_DIR = Path(__file__).parent
FOLDER_GAMBAR = BASE_DIR / "assets"
FOLDER_MENU = FOLDER_GAMBAR / "menu"

# Palet Hijau Botani & Krem Hangat (serasi dengan identitas hijau Titik Kopi)
WARNA = {
    "latar": "#F2F6F1",         # Sage-cream lembut
    "panel": "#FFFFFF",         # Panel putih bersih
    "kartu": "#FAF7F2",         # Krem hangat bagian bawah kartu (seperti desain foto)
    "kartu_border": "#D7E0D4",  # Garis tepi kartu lembut
    "sidebar": "#163827",       # Hijau hutan tua (header & sidebar)
    "sidebar_item": "#1D4632",  # Hijau hover sidebar
    "hijau_tua": "#1B4332",     # Hijau judul utama
    "hijau_sedang": "#2D6A4F",  # Hijau tombol sekunder
    "aksen": "#3D8B5E",         # Hijau matcha-forest segar
    "aksen_hover": "#2B6B46",   # Hijau hover utama
    "aksen2": "#D8EBDC",        # Highlight mint lembut
    "teks": "#1B2A21",          # Teks utama hijau-gelap
    "abu": "#627368",           # Teks sekunder sage-abu
    "garis": "#D3DDD0",         # Garis pemisah
    "pill_bg": "#F3E8D2",       # Badge krem hangat (seperti '+ Cream Cheese' di foto)
    "pill_fg": "#5A4426",       # Teks badge hangat
    "pill_border": "#E3D3B3",   # Border badge halus
    "hijau": "#2E7D32",         # Hijau sukses
    "hijau_muda": "#E6F4E9",    # Latar tombol Uang Pas
    "merah": "#C62828",         # Merah peringatan/hapus
    "merah_muda": "#FCE8E6",    # Latar tombol hapus
    "kuning": "#B7791F",        # Peringatan stok menipis
    "status_bg": "#E4EDE2",     # Latar status bar bawah
    "keluar_bg": "#6B2D26",     # Merah kecokelatan lembut tombol keluar
    "keluar_hv": "#8A3A31",
}

HARI_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN_ID = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]


def format_waktu_indo(dt=None) -> str:
    if dt is None:
        dt = datetime.now()
    return f"{HARI_ID[dt.weekday()]}, {dt.day:02d} {BULAN_ID[dt.month]} {dt.year}  •  {dt.strftime('%H:%M:%S')}"


def rupiah(nilai: float) -> str:
    return "Rp {:,.0f}".format(nilai).replace(",", ".")


def bersihkan_angka_input(teks: str) -> str:
    """Membersihkan titik, koma, spasi, dan awalan Rp dari input uang."""
    return (
        teks.strip()
        .lower()
        .replace("rp", "")
        .replace(".", "")
        .replace(",", "")
        .replace(" ", "")
    )


class AplikasiTitikKopi(tk.Tk):
    """Antarmuka GUI Tkinter berbasis OOP untuk Kasir & Katalog Titik Kopi."""

    def __init__(self):
        super().__init__()
        if getattr(sys, "frozen", False):
            data_dir = Path(
                os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
            ) / "TitikKopiPOS"
            data_dir.mkdir(parents=True, exist_ok=True)
            self.db = BasisDataTitikKopi(str(data_dir / "titik_kopi_pos.db"))
        else:
            self.db = BasisDataTitikKopi()
        self.pengguna = None
        self.keranjang = []
        self.kategori_aktif = "Semua"
        self.halaman_aktif = "kasir"

        self.cache_pil_sumber = {}
        self.cache_gambar = {}
        self.cache_pill = {}
        self.logo_light_tk = None
        self.logo_header_tk = None

        self._resize_job = None
        self._kolom_terakhir = 4
        self._lebar_kartu_terakhir = 0
        self._canvas_produk = None
        self._canvas_keranjang = None

        self.var_cari = tk.StringVar()
        self.var_status = tk.StringVar(value="Selamat datang di Sistem Kasir Titik Kopi.")

        self.title("Titik Kopi — Sistem Kasir & Katalog UMKM")
        self.geometry("1320x820")
        self.minsize(1080, 680)
        try:
            self.state("zoomed")
        except Exception:
            pass
        self.configure(bg=WARNA["latar"])

        self._muat_logo()
        self._setup_style()
        self.tampilkan_login()
        self._jam_berjalan()

    def _muat_logo(self):
        if not ADA_PIL:
            return
        try:
            penuh = Image.open(FOLDER_GAMBAR / "logo_full.png").convert("RGBA")
            ikon = Image.open(FOLDER_GAMBAR / "logo_icon.png").convert("RGBA")
            self.logo_light_tk = ImageTk.PhotoImage(penuh.resize((300, 300), Image.Resampling.LANCZOS))
            self.logo_header_tk = ImageTk.PhotoImage(ikon.resize((44, 44), Image.Resampling.LANCZOS))
            self.ikon_tk = ImageTk.PhotoImage(ikon)
            self.iconphoto(True, self.ikon_tk)
        except Exception:
            pass

    def _setup_style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(
            "Treeview",
            background=WARNA["panel"],
            fieldbackground=WARNA["panel"],
            foreground=WARNA["teks"],
            rowheight=32,
            font=("Segoe UI", 10),
            borderwidth=0,
        )
        s.configure(
            "Treeview.Heading",
            background=WARNA["hijau_tua"],
            foreground="white",
            font=("Segoe UI", 10, "bold"),
            padding=8,
            relief="flat",
        )
        s.map(
            "Treeview.Heading",
            background=[("active", WARNA["hijau_sedang"])],
        )
        s.map(
            "Treeview",
            background=[("selected", WARNA["aksen2"])],
            foreground=[("selected", WARNA["hijau_tua"])],
        )
        s.configure(
            "Vertical.TScrollbar",
            background=WARNA["garis"],
            troughcolor=WARNA["latar"],
            borderwidth=0,
            arrowsize=13,
        )
        s.configure(
            "Horizontal.TScrollbar",
            background=WARNA["garis"],
            troughcolor=WARNA["latar"],
            borderwidth=0,
            arrowsize=13,
        )

    def _bersihkan(self):
        for w in self.winfo_children():
            w.destroy()

    def _tengah_dialog(self, dlg: tk.Toplevel, lebar: int, tinggi: int):
        """Memusatkan dialog pada jendela utama dan memastikan tidak keluar layar."""
        dlg.update_idletasks()
        sw = dlg.winfo_screenwidth()
        sh = dlg.winfo_screenheight()
        w = min(lebar, sw - 40)
        h = min(tinggi, sh - 70)
        px = self.winfo_rootx() + max(0, (self.winfo_width() - w) // 2)
        py = self.winfo_rooty() + max(0, (self.winfo_height() - h) // 2)
        px = max(10, min(px, sw - w - 10))
        py = max(10, min(py, sh - h - 50))
        dlg.geometry(f"{w}x{h}+{px}+{py}")

    def _pasang_scroll_canvas(self, canvas: tk.Canvas):
        """Mengikat scroll mousewheel hanya saat kursor berada di atas canvas terkait."""
        def on_wheel(event):
            if not canvas.winfo_exists():
                return
            if event.delta:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def bind_scroll(_):
            canvas.bind_all("<MouseWheel>", on_wheel)

        def unbind_scroll(_):
            canvas.unbind_all("<MouseWheel>")

        canvas.bind("<Enter>", bind_scroll)
        canvas.bind("<Leave>", unbind_scroll)

    def _jam_berjalan(self):
        if self.winfo_exists():
            if hasattr(self, "label_jam") and self.label_jam.winfo_exists():
                self.label_jam.config(text=format_waktu_indo())
            self.after(1000, self._jam_berjalan)

    def _tombol(self, parent, teks, perintah, utama=False, warna_bg=None, warna_hover=None, **kwargs):
        bg = warna_bg or (WARNA["aksen"] if utama else WARNA["hijau_sedang"])
        hv = warna_hover or (WARNA["aksen_hover"] if utama else WARNA["hijau_tua"])
        opsi = dict(
            text=teks,
            command=perintah,
            bg=bg,
            fg="white",
            activebackground=hv,
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=9,
        )
        opsi.update(kwargs)
        btn = tk.Button(parent, **opsi)
        btn.bind("<Enter>", lambda e: btn.config(bg=hv) if str(btn["state"]) != "disabled" else None)
        btn.bind("<Leave>", lambda e: btn.config(bg=bg) if str(btn["state"]) != "disabled" else None)
        return btn

    # --- ILUSTRASI, FOTO MENU & BADGE PILL ---
    def _cari_file_gambar(self, kode: str):
        for folder in (FOLDER_MENU, FOLDER_GAMBAR):
            for ext in (".png", ".jpg", ".jpeg", ".webp"):
                p = folder / f"{kode}{ext}"
                if p.exists():
                    return p
        return None

    def _muat_sumber_pil(self, produk: ProdukTitikKopi):
        kode = produk.kode
        if kode in self.cache_pil_sumber:
            return self.cache_pil_sumber[kode]

        file_img = self._cari_file_gambar(kode)
        if file_img and ADA_PIL:
            try:
                im = Image.open(file_img).convert("RGB")
                self.cache_pil_sumber[kode] = im
                return im
            except Exception:
                pass

        if ADA_PIL:
            # Ilustrasi cadangan bertema hijau/kafe jika ada menu baru tanpa foto
            w, h, scale = 400, 300, 2
            img = Image.new("RGB", (w * scale, h * scale), "#EAF0E7")
            draw = ImageDraw.Draw(img)
            draw.rectangle([0, 210 * scale, w * scale, h * scale], fill="#C9B396")
            draw.ellipse([115 * scale, 218 * scale, 285 * scale, 258 * scale], fill="#B09370")
            # Cup
            draw.polygon(
                [(148 * scale, 92 * scale), (252 * scale, 92 * scale),
                 (236 * scale, 236 * scale), (164 * scale, 236 * scale)],
                fill=produk.warna_utama, outline="#1B4332", width=4
            )
            draw.polygon(
                [(150 * scale, 92 * scale), (250 * scale, 92 * scale),
                 (245 * scale, 128 * scale), (155 * scale, 128 * scale)],
                fill=produk.warna_aksen
            )
            draw.arc([144 * scale, 78 * scale, 256 * scale, 108 * scale], 0, 360, fill="#FFFFFF", width=5)
            draw.ellipse([186 * scale, 154 * scale, 214 * scale, 182 * scale], fill="#1B4332")
            im_out = img.resize((w, h), Image.Resampling.LANCZOS)
            self.cache_pil_sumber[kode] = im_out
            return im_out
        return None

    def _buat_photo_kartu(self, produk: ProdukTitikKopi, width: int, height: int):
        """Merender foto 4:3 dengan sudut atas membulat mulus (anti-aliased)."""
        radius = 12
        key = (produk.kode, width, height, radius)
        if key in self.cache_gambar:
            return self.cache_gambar[key]

        src = self._muat_sumber_pil(produk)
        if src is None or not ADA_PIL:
            return None

        # Fit tanpa distorsi (jaga rasio asli, fokus sedikit di tengah-atas agar tutup/foam tidak terpotong)
        fitted = ImageOps.fit(
            src,
            (width, height),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.45),
        ).convert("RGBA")

        # Mask sudut atas membulat halus dengan supersampling 2x
        ss = 2
        mask = Image.new("L", (width * ss, height * ss), 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle([0, 0, width * ss - 1, height * ss + radius * ss], radius=radius * ss, fill=255)
        mask = mask.resize((width, height), Image.Resampling.LANCZOS)

        bg = Image.new("RGBA", (width, height), WARNA["kartu"])
        bg.paste(fitted, (0, 0), mask)
        photo = ImageTk.PhotoImage(bg)
        self.cache_gambar[key] = photo
        return photo

    def _buat_pill_badge(self, teks: str, max_width: int = 0):
        """Membuat pill badge membulat halus seperti desain foto (+ Cream Cheese / + Seasalt & Crumble)."""
        if not teks or not ADA_PIL:
            return None
        key = (teks, max_width)
        if key in self.cache_pill:
            return self.cache_pill[key]

        ss = 3
        font_size = 10 * ss
        font = None
        for fp in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "segoeui.ttf"):
            try:
                font = ImageFont.truetype(fp, font_size)
                break
            except Exception:
                continue
        if font is None:
            font = ImageFont.load_default()

        dummy = Image.new("RGBA", (10, 10))
        dd = ImageDraw.Draw(dummy)
        bbox = dd.textbbox((0, 0), teks, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        pw = tw + 16 * ss
        ph = max(20 * ss, th + 8 * ss)

        img = Image.new("RGBA", (pw, ph), WARNA["kartu"])
        dr = ImageDraw.Draw(img)
        dr.rounded_rectangle(
            [1, 1, pw - 2, ph - 2],
            radius=ph // 2,
            fill=WARNA["pill_bg"],
            outline=WARNA["pill_border"],
            width=max(1, ss // 2),
        )
        tx = (pw - tw) // 2 - bbox[0]
        ty = (ph - th) // 2 - bbox[1]
        dr.text((tx, ty), teks, font=font, fill=WARNA["pill_fg"])

        out_w, out_h = pw // ss, ph // ss
        if max_width and out_w > max_width:
            ratio = max_width / out_w
            out_w = max_width
            out_h = max(14, int(out_h * ratio))
        out = img.resize((out_w, out_h), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(out)
        self.cache_pill[key] = photo
        return photo

    # --- TAMPILAN AWAL MASUK (LOGIN HIJAU BOTANI MODERN) ---
    def tampilkan_login(self):
        self._bersihkan()
        area = tk.Frame(self, bg="#E7EFE5")
        area.pack(fill="both", expand=True)

        # Wrapper terpusat tanpa tinggi statis yang memotong teks pada DPI tinggi
        pembungkus = tk.Frame(area, bg="#E7EFE5")
        pembungkus.place(relx=0.5, rely=0.5, anchor="center")

        kartu = tk.Frame(
            pembungkus,
            bg=WARNA["panel"],
            highlightbackground="#C5D5C1",
            highlightthickness=1,
        )
        kartu.pack(padx=20, pady=20)

        # Panel Kiri: logo Titik Kopi
        kiri = tk.Frame(kartu, bg="#009476", padx=30, pady=30)
        kiri.grid(row=0, column=0, sticky="nsew")
        if self.logo_light_tk:
            tk.Label(kiri, image=self.logo_light_tk, bg="#009476", bd=0).pack(expand=True)
        else:
            tk.Label(kiri, text="TITIK KOPI", font=("Segoe UI", 26, "bold"), bg="#009476", fg="white").pack(expand=True)

        # Panel Kanan Form PIN
        kanan = tk.Frame(kartu, bg=WARNA["panel"], padx=46, pady=40)
        kanan.grid(row=0, column=1, sticky="nsew")

        self.label_jam = tk.Label(
            kanan,
            text=format_waktu_indo(),
            font=("Segoe UI", 9, "bold"),
            bg=WARNA["latar"],
            fg=WARNA["hijau_tua"],
            padx=12,
            pady=6,
        )
        self.label_jam.pack(anchor="e")

        tk.Label(kanan, text="Selamat Datang!", font=("Segoe UI", 22, "bold"), bg=WARNA["panel"], fg=WARNA["hijau_tua"]).pack(anchor="w", pady=(26, 4))
        tk.Label(
            kanan,
            text="Masukkan sandi atau PIN akun Anda untuk memulai shift.",
            font=("Segoe UI", 10),
            bg=WARNA["panel"],
            fg=WARNA["abu"],
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(0, 22))

        tk.Label(kanan, text="SANDI / PIN AKSES", font=("Segoe UI", 9, "bold"), bg=WARNA["panel"], fg=WARNA["hijau_sedang"]).pack(anchor="w", pady=(0, 6))
        self.var_pin = tk.StringVar()
        self.var_lihat_sandi = tk.BooleanVar(value=False)
        ent_wrap = tk.Frame(kanan, bg=WARNA["panel"], highlightbackground=WARNA["garis"], highlightthickness=1)
        ent_wrap.pack(fill="x")
        ent = tk.Entry(
            ent_wrap,
            textvariable=self.var_pin,
            show="●",
            justify="center",
            font=("Segoe UI", 18),
            relief="flat",
            bd=0,
            bg="#FAFBF9",
            fg=WARNA["hijau_tua"],
            width=18,
        )
        ent.pack(side="left", fill="x", expand=True, ipady=8, padx=(6, 2), pady=2)

        def toggle_sandi():
            tampil = not self.var_lihat_sandi.get()
            self.var_lihat_sandi.set(tampil)
            ent.config(show="" if tampil else "●")
            btn_eye.config(text="Sembunyi" if tampil else "Lihat")

        btn_eye = tk.Button(
            ent_wrap,
            text="Lihat",
            command=toggle_sandi,
            bg="#FAFBF9",
            fg=WARNA["abu"],
            activebackground="#EEF3EC",
            activeforeground=WARNA["hijau_tua"],
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI", 8, "bold"),
            padx=8,
        )
        btn_eye.pack(side="right", fill="y", padx=(0, 4))

        ent.focus()
        ent.bind("<Return>", lambda e: self.proses_login())

        self._tombol(kanan, "MASUK KE KASIR  ➔", self.proses_login, True, pady=12).pack(fill="x", pady=(22, 6))

        kartu.grid_columnconfigure(0, minsize=360)
        kartu.grid_columnconfigure(1, minsize=410)

    def proses_login(self):
        try:
            sandi = self.var_pin.get().strip()
            if not sandi:
                raise InputKosongError("Sandi / PIN Akses")
            user = self.db.masuk(sandi)
            if not user:
                raise NilaiTidakValidError("Sandi / PIN salah atau akun telah dinonaktifkan!")
        except TitikKopiError as err:
            messagebox.showwarning("Gagal Masuk", str(err))
            self.var_pin.set("")
        else:
            self.pengguna = user
            self.keranjang = []
            self.tampilkan_pilih_cabang()
        finally:
            self.var_status.set("Autentikasi pengguna diperiksa.")

    # --- PILIH TEMPAT / CABANG ---
    def tampilkan_pilih_cabang(self):
        self._bersihkan()
        area = tk.Frame(self, bg=WARNA["latar"])
        area.pack(fill="both", expand=True)
        kotak = tk.Frame(area, bg=WARNA["latar"])
        kotak.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(kotak, text=f"Halo, {self.pengguna['nama']}!", font=("Segoe UI", 24, "bold"),
                 bg=WARNA["latar"], fg=WARNA["hijau_tua"]).pack()
        tk.Label(kotak, text="Pilih tempat Anda bertugas:", font=("Segoe UI", 12),
                 bg=WARNA["latar"], fg=WARNA["abu"]).pack(pady=(4, 18))
        for nama in DAFTAR_CABANG:
            self._tombol(kotak, "📍  " + nama, lambda n=nama: self._pilih_cabang(n), True,
                         width=26, pady=12, font=("Segoe UI", 13, "bold")).pack(pady=5)
        self._tombol(kotak, "Kembali ke Login", self.keluar, warna_bg=WARNA["keluar_bg"],
                     warna_hover=WARNA["keluar_hv"]).pack(pady=(16, 0))

    def _pilih_cabang(self, nama: str):
        if nama != self.pengguna.get("cabang"):
            self.keranjang = []
        self.pengguna["cabang"] = nama
        self.tampilkan_dashboard()

    # --- DASHBOARD UTAMA ---
    def tampilkan_dashboard(self):
        self._bersihkan()
        is_admin = self.pengguna["peran"] == "Admin"

        atas = tk.Frame(self, bg=WARNA["sidebar"])
        atas.pack(fill="x")

        brand = tk.Frame(atas, bg=WARNA["sidebar"])
        brand.pack(side="left", padx=20, pady=10)
        if self.logo_header_tk:
            tk.Label(brand, image=self.logo_header_tk, bg=WARNA["sidebar"], bd=0).pack(side="left", padx=(0, 12))
        brand_txt = tk.Frame(brand, bg=WARNA["sidebar"])
        brand_txt.pack(side="left")
        tk.Label(
            brand_txt, text="TITIK KOPI", font=("Segoe UI", 16, "bold"),
            bg=WARNA["sidebar"], fg="#F4F7F2"
        ).pack(anchor="w")
        tk.Label(
            brand_txt, text="Coffee  •  Fresh  •  Quality", font=("Segoe UI", 8, "bold"),
            bg=WARNA["sidebar"], fg="#8CD3A8"
        ).pack(anchor="w", pady=(1, 0))

        kanan = tk.Frame(atas, bg=WARNA["sidebar"])
        kanan.pack(side="right", padx=22, pady=10)
        self.label_jam = tk.Label(kanan, text=format_waktu_indo(), font=("Segoe UI", 9), bg=WARNA["sidebar"], fg="#CFE1D2")
        self.label_jam.pack(anchor="e")
        tk.Label(
            kanan,
            text=f"{self.pengguna['nama']}  •  Peran: {self.pengguna['peran']}  •  📍 {self.pengguna['cabang']}",
            font=("Segoe UI", 10, "bold"),
            bg=WARNA["sidebar"],
            fg="#FFFFFF",
        ).pack(anchor="e")

        status_bar = tk.Label(
            self,
            textvariable=self.var_status,
            anchor="w",
            bg=WARNA["status_bg"],
            fg=WARNA["hijau_tua"],
            font=("Segoe UI", 9),
            padx=18,
            pady=5,
        )
        status_bar.pack(side="bottom", fill="x")

        utama = tk.Frame(self, bg=WARNA["latar"], padx=14, pady=12)
        utama.pack(fill="both", expand=True)

        # Sidebar lebar 230px agar semua label navigasi tampil utuh tanpa terpotong
        nav = tk.Frame(utama, bg=WARNA["sidebar"], width=230, padx=10, pady=14)
        nav.pack(side="left", fill="y", padx=(0, 14))
        nav.pack_propagate(False)

        tk.Label(nav, text="MENU UTAMA", bg=WARNA["sidebar"], fg="#95B8A1", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(2, 10))

        menu_nav = [
            ("kasir", "🛒  Kasir Transaksi", self.halaman_kasir),
            ("laporan", "📊  Laporan & Riwayat", self.halaman_laporan),
        ]
        if is_admin:
            menu_nav.append(("katalog", "☕  Kelola Menu", self.halaman_katalog))
            menu_nav.append(("akun", "👥  Kelola Akun", self.halaman_akun))

        self.tombol_nav = {}
        for key, teks, cmd in menu_nav:
            btn = tk.Button(
                nav,
                text=teks,
                command=cmd,
                anchor="w",
                bg=WARNA["sidebar"],
                fg="#EFF5EF",
                activebackground=WARNA["aksen"],
                activeforeground="white",
                relief="flat",
                bd=0,
                cursor="hand2",
                font=("Segoe UI", 10, "bold"),
                padx=10,
                pady=11,
            )
            btn.pack(fill="x", pady=3)
            btn.bind("<Enter>", lambda e, b=btn, k=key: b.config(bg=WARNA["aksen"] if self.halaman_aktif == k else WARNA["sidebar_item"]))
            btn.bind("<Leave>", lambda e, b=btn, k=key: b.config(bg=WARNA["aksen"] if self.halaman_aktif == k else WARNA["sidebar"]))
            self.tombol_nav[key] = btn

        self._tombol(
            nav,
            "🚪   Keluar Akun",
            self.keluar,
            warna_bg=WARNA["keluar_bg"],
            warna_hover=WARNA["keluar_hv"],
            anchor="w",
            padx=12,
        ).pack(side="bottom", fill="x", pady=4)

        self._tombol(nav, "📍   Ganti Tempat", self.tampilkan_pilih_cabang,
                     anchor="w", padx=12).pack(side="bottom", fill="x", pady=4)

        self.konten = tk.Frame(utama, bg=WARNA["latar"])
        self.konten.pack(side="left", fill="both", expand=True)
        self.halaman_kasir()

    def _set_nav_aktif(self, key: str):
        self.halaman_aktif = key
        for k, btn in self.tombol_nav.items():
            btn.config(
                bg=WARNA["aksen"] if k == key else WARNA["sidebar"],
                fg="white" if k == key else "#EFF5EF",
            )

    def _ganti_konten(self):
        self.unbind_all("<MouseWheel>")
        for w in self.konten.winfo_children():
            w.destroy()

    # --- 1. HALAMAN KASIR (DESAIN GRID 4 KOLOM SEPERTI FOTO + TEMA HIJAU) ---
    def halaman_kasir(self):
        self._set_nav_aktif("kasir")
        self._ganti_konten()

        head = tk.Frame(self.konten, bg=WARNA["latar"])
        head.pack(fill="x", pady=(0, 8))

        judul_wrap = tk.Frame(head, bg=WARNA["latar"])
        judul_wrap.pack(side="left")
        tk.Label(judul_wrap, text="Menu Titik Kopi", font=("Segoe UI", 20, "bold"), bg=WARNA["latar"], fg=WARNA["hijau_tua"]).pack(anchor="w")
        tk.Label(judul_wrap, text="Klik menu atau '+ Tambah' untuk memasukkan pesanan ke keranjang", font=("Segoe UI", 9), bg=WARNA["latar"], fg=WARNA["abu"]).pack(anchor="w")

        cari_box = tk.Frame(head, bg=WARNA["panel"], highlightbackground=WARNA["garis"], highlightthickness=1, padx=10, pady=6)
        cari_box.pack(side="right", pady=4)
        tk.Label(cari_box, text="🔍", bg=WARNA["panel"], fg=WARNA["hijau_sedang"], font=("Segoe UI", 10)).pack(side="left")
        ent_cari = tk.Entry(cari_box, textvariable=self.var_cari, font=("Segoe UI", 10), bd=0, bg=WARNA["panel"], fg=WARNA["teks"], width=22)
        ent_cari.pack(side="left", padx=6)

        placeholder_lbl = tk.Label(cari_box, text="Cari menu...", bg=WARNA["panel"], fg="#96A59A", font=("Segoe UI", 9), cursor="xterm")
        if not self.var_cari.get():
            placeholder_lbl.place(in_=ent_cari, x=2, y=1)

        def sync_placeholder(*_):
            if not ent_cari.winfo_exists():
                return
            if self.var_cari.get():
                placeholder_lbl.place_forget()
            else:
                placeholder_lbl.place(in_=ent_cari, x=2, y=1)

        placeholder_lbl.bind("<Button-1>", lambda e: ent_cari.focus_set())
        ent_cari.bind("<FocusIn>", lambda e: placeholder_lbl.place_forget())
        ent_cari.bind("<FocusOut>", sync_placeholder)
        ent_cari.bind("<KeyRelease>", lambda e: (sync_placeholder(), self.render_produk()))

        body = tk.Frame(self.konten, bg=WARNA["latar"])
        body.pack(fill="both", expand=True)

        # Panel Kanan: Keranjang Pesanan (scrollable agar tidak pernah terpotong!)
        kanan = tk.Frame(
            body,
            bg=WARNA["panel"],
            width=318,
            padx=14,
            pady=12,
            highlightbackground=WARNA["garis"],
            highlightthickness=1,
        )
        kanan.pack(side="right", fill="y")
        kanan.pack_propagate(False)

        top_keranjang = tk.Frame(kanan, bg=WARNA["panel"])
        top_keranjang.pack(fill="x", pady=(0, 8))
        tk.Label(top_keranjang, text="Pesanan", font=("Segoe UI", 16, "bold"), bg=WARNA["panel"], fg=WARNA["hijau_tua"]).pack(side="left")
        tk.Button(
            top_keranjang,
            text="Kosongkan",
            command=self._kosongkan_keranjang,
            bg=WARNA["merah_muda"],
            fg=WARNA["merah"],
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
            padx=9,
            pady=3,
        ).pack(side="right")

        ttk.Separator(kanan).pack(fill="x", pady=(0, 6))

        # Bagian bawah keranjang dipack duluan agar tombol bayar selalu terlihat
        bawah_k = tk.Frame(kanan, bg=WARNA["panel"])
        bawah_k.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Separator(bawah_k).pack(fill="x", pady=(0, 8))

        bar_total = tk.Frame(bawah_k, bg=WARNA["panel"])
        bar_total.pack(fill="x", pady=(0, 8))
        tk.Label(bar_total, text="Total Bayar", font=("Segoe UI", 11, "bold"), bg=WARNA["panel"], fg=WARNA["abu"]).pack(side="left")
        self.label_total = tk.Label(bar_total, text="Rp 0", font=("Segoe UI", 17, "bold"), bg=WARNA["panel"], fg=WARNA["hijau_tua"])
        self.label_total.pack(side="right")

        self._tombol(bawah_k, "LANJUT KE PEMBAYARAN  ➔", self.pembayaran, True, pady=12).pack(fill="x")

        # Daftar item keranjang scrollable
        bungkus_k = tk.Frame(kanan, bg=WARNA["panel"])
        bungkus_k.pack(fill="both", expand=True)
        cv_k = tk.Canvas(bungkus_k, bg=WARNA["panel"], highlightthickness=0)
        sb_k = ttk.Scrollbar(bungkus_k, orient="vertical", command=cv_k.yview)
        self.area_keranjang = tk.Frame(cv_k, bg=WARNA["panel"])
        self.area_keranjang.bind("<Configure>", lambda e: cv_k.configure(scrollregion=cv_k.bbox("all")))
        win_k = cv_k.create_window((0, 0), window=self.area_keranjang, anchor="nw")
        cv_k.bind("<Configure>", lambda e: cv_k.itemconfig(win_k, width=e.width))
        cv_k.configure(yscrollcommand=sb_k.set)
        cv_k.pack(side="left", fill="both", expand=True)
        sb_k.pack(side="right", fill="y")
        self._pasang_scroll_canvas(cv_k)
        self._canvas_keranjang = cv_k

        # Panel Kiri: Filter Kategori + Grid Menu Scrollable
        kiri = tk.Frame(body, bg=WARNA["latar"])
        kiri.pack(side="left", fill="both", expand=True, padx=(0, 12))

        bar_kat = tk.Frame(kiri, bg=WARNA["latar"])
        bar_kat.pack(fill="x", pady=(0, 8))
        for kode_kat, label_kat in [("Semua", "Semua Varian"), ("Coffee", "Coffee"), ("Non-Coffee", "Non-Coffee")]:
            aktif = kode_kat == self.kategori_aktif
            self._tombol(
                bar_kat,
                label_kat,
                lambda k=kode_kat: self._pilih_kategori(k),
                utama=aktif,
                warna_bg=WARNA["aksen"] if aktif else "#DCE6DA",
                warna_hover=WARNA["aksen_hover"] if aktif else "#C8D9C5",
                fg="white" if aktif else WARNA["hijau_tua"],
                activeforeground="white" if aktif else WARNA["hijau_tua"],
                pady=7,
                padx=15,
            ).pack(side="left", padx=(0, 6))

        self.label_jumlah_menu = tk.Label(bar_kat, text="", font=("Segoe UI", 9), bg=WARNA["latar"], fg=WARNA["abu"])
        self.label_jumlah_menu.pack(side="right", padx=6)

        bungkus = tk.Frame(kiri, bg=WARNA["latar"])
        bungkus.pack(fill="both", expand=True)
        canvas = tk.Canvas(bungkus, bg=WARNA["latar"], highlightthickness=0)
        sb = ttk.Scrollbar(bungkus, orient="vertical", command=canvas.yview)
        self.area_produk = tk.Frame(canvas, bg=WARNA["latar"])

        self.area_produk.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win_id = canvas.create_window((0, 0), window=self.area_produk, anchor="nw")

        def on_canvas_resize(event):
            canvas.itemconfig(win_id, width=event.width)
            if abs(event.width - self._lebar_kartu_terakhir) >= 18:
                if self._resize_job:
                    self.after_cancel(self._resize_job)
                self._resize_job = self.after(80, lambda w=event.width: self.render_produk(w))

        canvas.bind("<Configure>", on_canvas_resize)
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self._pasang_scroll_canvas(canvas)
        self._canvas_produk = canvas

        self._lebar_kartu_terakhir = 0
        self.render_produk()
        self.render_keranjang()

    def _pilih_kategori(self, k: str):
        self.kategori_aktif = k
        self.halaman_kasir()

    def render_produk(self, lebar_canvas: int = None):
        if not hasattr(self, "area_produk") or not self.area_produk.winfo_exists():
            return

        if lebar_canvas is None and self._canvas_produk and self._canvas_produk.winfo_exists():
            lebar_canvas = self._canvas_produk.winfo_width()
        if not lebar_canvas or lebar_canvas < 200:
            lebar_canvas = max(680, self.winfo_width() - 600)

        self._lebar_kartu_terakhir = lebar_canvas

        # Responsif: 4 kolom di layar standar/besar (sesuai foto 4x3!), 3/2 kolom bila layar sempit
        if lebar_canvas >= 690:
            cols = 4
        elif lebar_canvas >= 530:
            cols = 3
        else:
            cols = 2
        self._kolom_terakhir = cols

        gap = 8
        total_gap = gap * (cols * 2) + 8
        lebar_kartu = max(140, (lebar_canvas - total_gap) // cols)
        lebar_foto = max(130, lebar_kartu - 2)
        tinggi_foto = max(96, min(205, int(lebar_foto * 0.72)))

        for w in self.area_produk.winfo_children():
            w.destroy()

        daftar = self.db.filter_produk(self.kategori_aktif, self.var_cari.get())
        if hasattr(self, "label_jumlah_menu") and self.label_jumlah_menu.winfo_exists():
            self.label_jumlah_menu.config(text=f"{len(daftar)} menu")

        if not daftar:
            tk.Label(
                self.area_produk,
                text="Menu tidak ditemukan.\nCoba kata kunci lain.",
                font=("Segoe UI", 11),
                bg=WARNA["latar"],
                fg=WARNA["abu"],
                justify="center",
            ).pack(pady=48)
            return

        for i, prod in enumerate(daftar):
            r, c = divmod(i, cols)
            card = tk.Frame(
                self.area_produk,
                bg=WARNA["kartu"],
                highlightbackground=WARNA["kartu_border"],
                highlightthickness=1,
                bd=0,
            )
            card.grid(row=r, column=c, sticky="nsew", padx=gap // 2 + 1, pady=gap // 2 + 2)

            def bind_klik(widget, p=prod):
                widget.bind("<Button-1>", lambda e, pr=p: self._pilih_topping(pr) if pr.stok > 0 else None)
                widget.bind("<Enter>", lambda e, f=card: f.config(highlightbackground=WARNA["aksen"], highlightthickness=2))
                widget.bind("<Leave>", lambda e, f=card: f.config(highlightbackground=WARNA["kartu_border"], highlightthickness=1))

            bind_klik(card)

            # Foto produk 4:3 full width bagian atas (tanpa distorsi / terpotong!)
            photo = self._buat_photo_kartu(prod, lebar_foto, tinggi_foto)
            if photo is not None:
                lbl_img = tk.Label(card, image=photo, bg=WARNA["kartu"], bd=0, cursor="hand2" if prod.stok > 0 else "arrow")
                lbl_img.pack(fill="x", padx=0, pady=(0, 6))
                bind_klik(lbl_img)
            else:
                lbl_ph = tk.Label(card, text=prod.nama, bg=WARNA["aksen2"], fg=WARNA["hijau_tua"], height=5, font=("Segoe UI", 10, "bold"))
                lbl_ph.pack(fill="x", pady=(0, 6))
                bind_klik(lbl_ph)

            # Tombol Tambah di bagian paling bawah kartu
            btn_wrap = tk.Frame(card, bg=WARNA["kartu"], padx=8, pady=8)
            btn_wrap.pack(fill="x", side="bottom")
            if prod.stok > 0:
                btn_add = self._tombol(
                    btn_wrap,
                    "+ Tambah",
                    lambda p=prod: self._pilih_topping(p),
                    utama=True,
                    font=("Segoe UI", 9, "bold"),
                    pady=5,
                )
            else:
                btn_add = tk.Button(
                    btn_wrap,
                    text="Stok Habis",
                    state="disabled",
                    bg="#D5DBD4",
                    fg="#6C756E",
                    relief="flat",
                    bd=0,
                    font=("Segoe UI", 9, "bold"),
                    pady=5,
                )
            btn_add.pack(fill="x")

            # Area informasi bawah kartu — disusun sejajar antar kartu dalam satu baris!
            info = tk.Frame(card, bg=WARNA["kartu"], padx=6, pady=2)
            info.pack(fill="both", expand=True)
            bind_klik(info)

            # Pack dari bawah ke atas: stok -> pill -> harga -> nama (supaya semua baris rapi sejajar!)
            warna_stok = WARNA["merah"] if prod.stok == 0 else (WARNA["kuning"] if prod.stok <= 5 else WARNA["abu"])
            teks_stok = "Habis" if prod.stok == 0 else f"Stok: {prod.stok}"
            lbl_stok = tk.Label(info, text=teks_stok, font=("Segoe UI", 8), bg=WARNA["kartu"], fg=warna_stok)
            lbl_stok.pack(side="bottom", pady=(1, 2))
            bind_klik(lbl_stok)

            pill_slot = tk.Frame(info, bg=WARNA["kartu"], height=23)
            pill_slot.pack(side="bottom", fill="x", pady=(1, 1))
            pill_slot.pack_propagate(False)
            bind_klik(pill_slot)

            teks_rek = getattr(prod, "rekomendasi_topping", "")
            if teks_rek:
                pill_img = self._buat_pill_badge(teks_rek, max_width=max(96, lebar_kartu - 16))
                if pill_img is not None:
                    lbl_pill = tk.Label(pill_slot, image=pill_img, bg=WARNA["kartu"], bd=0)
                    lbl_pill.pack(anchor="center", expand=True)
                    bind_klik(lbl_pill)
                else:
                    lbl_pill = tk.Label(
                        pill_slot,
                        text=teks_rek,
                        font=("Segoe UI", 8, "bold"),
                        bg=WARNA["pill_bg"],
                        fg=WARNA["pill_fg"],
                        padx=6,
                        pady=1,
                    )
                    lbl_pill.pack(anchor="center", expand=True)
                    bind_klik(lbl_pill)

            lbl_harga = tk.Label(
                info,
                text=rupiah(prod.hitung_harga_akhir()),
                font=("Segoe UI", 10 if lebar_kartu >= 155 else 9, "bold"),
                bg=WARNA["kartu"],
                fg=WARNA["hijau_tua"],
            )
            lbl_harga.pack(side="bottom", pady=(0, 1))
            bind_klik(lbl_harga)

            nama_font = 10 if lebar_kartu >= 165 else 9
            lbl_nama = tk.Label(
                info,
                text=prod.nama,
                font=("Segoe UI", nama_font, "bold"),
                bg=WARNA["kartu"],
                fg=WARNA["teks"],
                wraplength=max(100, lebar_kartu - 18),
                justify="center",
            )
            lbl_nama.pack(side="top", expand=True, fill="both", pady=(1, 0))
            bind_klik(lbl_nama)

        for c in range(8):
            self.area_produk.grid_columnconfigure(c, weight=0, uniform="", minsize=0)
        for c in range(cols):
            self.area_produk.grid_columnconfigure(c, weight=1, uniform="kartu_menu")

    def _pilih_topping(self, produk: ProdukTitikKopi):
        dialog = tk.Toplevel(self)
        dialog.title("Pilih Topping & Jumlah")
        dialog.configure(bg=WARNA["panel"])
        dialog.transient(self)
        dialog.grab_set()
        dialog.minsize(400, 420)
        self._tengah_dialog(dialog, 430, 480)

        # Header hijau ringkas
        hdr = tk.Frame(dialog, bg=WARNA["sidebar"], padx=20, pady=14)
        hdr.pack(fill="x")
        tk.Label(hdr, text=produk.nama, font=("Segoe UI", 15, "bold"), bg=WARNA["sidebar"], fg="white").pack(anchor="w")
        tk.Label(
            hdr,
            text=f"{rupiah(produk.hitung_harga_akhir())}  •  {produk.keterangan_varian()}  •  Stok {produk.stok}",
            font=("Segoe UI", 9),
            bg=WARNA["sidebar"],
            fg="#CBE2D0",
            wraplength=380,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))

        # Tombol bawah dipack duluan supaya tidak pernah terpotong
        bawah = tk.Frame(dialog, bg=WARNA["panel"], padx=22, pady=14)
        bawah.pack(side="bottom", fill="x")
        lbl_sub = tk.Label(bawah, text=f"Subtotal: {rupiah(produk.hitung_harga_akhir())}", font=("Segoe UI", 12, "bold"), bg=WARNA["panel"], fg=WARNA["hijau_tua"])
        lbl_sub.pack(anchor="e", pady=(0, 8))

        isi = tk.Frame(dialog, bg=WARNA["panel"], padx=22, pady=12)
        isi.pack(fill="both", expand=True)

        rek = getattr(produk, "rekomendasi_topping", "")
        if rek:
            tk.Label(
                isi,
                text=f"Rekomendasi menu: {rek}",
                font=("Segoe UI", 9, "bold"),
                bg=WARNA["pill_bg"],
                fg=WARNA["pill_fg"],
                padx=10,
                pady=4,
            ).pack(anchor="w", pady=(0, 10))

        jumlah = tk.IntVar(value=1)
        bar = tk.Frame(isi, bg=WARNA["panel"])
        bar.pack(fill="x", pady=(2, 10))
        tk.Label(bar, text="Jumlah Cup:", font=("Segoe UI", 10, "bold"), bg=WARNA["panel"], fg=WARNA["teks"]).pack(side="left")
        spin = tk.Spinbox(bar, from_=1, to=max(1, min(99, produk.stok)), textvariable=jumlah, width=6, font=("Segoe UI", 11))
        spin.pack(side="left", padx=10)

        tk.Label(isi, text="Pilih Topping Tambahan (Opsional):", font=("Segoe UI", 9, "bold"), bg=WARNA["panel"], fg=WARNA["hijau_sedang"]).pack(anchor="w", pady=(4, 4))

        daftar_top_db = self.db.daftar_topping()
        pilihan = []
        top_box = tk.Frame(isi, bg=WARNA["kartu"], highlightbackground=WARNA["garis"], highlightthickness=1, padx=10, pady=8)
        top_box.pack(fill="x")

        for t in daftar_top_db:
            v = tk.BooleanVar()
            cb = tk.Checkbutton(
                top_box,
                text=f"{t['nama']} (+{rupiah(t['harga'])})  —  stok {t['stok']}",
                variable=v,
                bg=WARNA["kartu"],
                activebackground=WARNA["kartu"],
                fg=WARNA["teks"],
                font=("Segoe UI", 9),
                selectcolor=WARNA["panel"],
                anchor="w",
            )
            cb.pack(fill="x", pady=3)
            pilihan.append((dict(t), v))

        def update_subtotal(*_):
            try:
                q = int(jumlah.get())
                if q < 1:
                    q = 1
            except Exception:
                q = 1
            harga_top = sum(t["harga"] for t, v in pilihan if v.get())
            sub = (int(produk.hitung_harga_akhir()) + harga_top) * q
            lbl_sub.config(text=f"Subtotal: {rupiah(sub)}")

        jumlah.trace_add("write", update_subtotal)
        for _, v in pilihan:
            v.trace_add("write", update_subtotal)

        def konfirmasi_item():
            try:
                try:
                    q = int(jumlah.get())
                except Exception:
                    raise NilaiTidakValidError("Jumlah cup harus berupa angka bulat!")
                produk.validasi_pembelian(q)
                tops = [
                    {"kode": t["kode"], "nama": t["nama"], "harga": t["harga"], "jumlah": 1}
                    for t, v in pilihan if v.get()
                ]
                for top in tops:
                    stok_top = next(x["stok"] for x in self.db.daftar_topping() if x["kode"] == top["kode"])
                    if top["jumlah"] * q > stok_top:
                        raise NilaiTidakValidError(f"Stok topping '{top['nama']}' tidak mencukupi!")
                harga_sat = int(produk.hitung_harga_akhir()) + sum(t["harga"] * t["jumlah"] for t in tops)
                self.keranjang.append({
                    "kode": produk.kode,
                    "nama": produk.nama,
                    "harga_satuan": harga_sat,
                    "jumlah": q,
                    "topping": tops,
                    "subtotal": harga_sat * q,
                })
            except TitikKopiError as err:
                messagebox.showwarning("Validasi Pesanan", str(err), parent=dialog)
            else:
                dialog.destroy()
                self.render_keranjang()
                self.var_status.set(f"{q}x {produk.nama} ditambahkan ke keranjang.")

        self._tombol(bawah, "TAMBAHKAN KE PESANAN", konfirmasi_item, True, pady=11).pack(fill="x")

    def render_keranjang(self):
        if not hasattr(self, "area_keranjang") or not self.area_keranjang.winfo_exists():
            return
        for w in self.area_keranjang.winfo_children():
            w.destroy()

        total = 0
        if not self.keranjang:
            tk.Label(
                self.area_keranjang,
                text="Belum ada pesanan.\nKlik menu atau '+ Tambah'\nuntuk memulai transaksi.",
                bg=WARNA["panel"],
                fg=WARNA["abu"],
                font=("Segoe UI", 9),
                justify="center",
            ).pack(pady=42)

        for idx, item in enumerate(self.keranjang):
            total += item["subtotal"]
            f = tk.Frame(self.area_keranjang, bg=WARNA["panel"], padx=2)
            f.pack(fill="x", pady=4)

            # Harga dipack kanan dulu supaya nama panjang tidak memotong nominal harga
            baris_atas = tk.Frame(f, bg=WARNA["panel"])
            baris_atas.pack(fill="x")
            tk.Label(
                baris_atas,
                text=rupiah(item["subtotal"]),
                font=("Segoe UI", 10, "bold"),
                bg=WARNA["panel"],
                fg=WARNA["hijau_tua"],
            ).pack(side="right", anchor="ne", padx=(6, 0))
            tk.Label(
                baris_atas,
                text=item["nama"],
                font=("Segoe UI", 10, "bold"),
                bg=WARNA["panel"],
                fg=WARNA["teks"],
                wraplength=175,
                justify="left",
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

            for top in item["topping"]:
                tk.Label(f, text="  + " + top["nama"], font=("Segoe UI", 8), bg=WARNA["panel"], fg=WARNA["abu"]).pack(anchor="w")

            baris_kontrol = tk.Frame(f, bg=WARNA["panel"])
            baris_kontrol.pack(fill="x", pady=(5, 2))
            tk.Button(
                baris_kontrol,
                text="−",
                command=lambda i=idx: self._ubah_qty_keranjang(i, -1),
                bg=WARNA["latar"],
                fg=WARNA["hijau_tua"],
                relief="flat",
                width=2,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2",
            ).pack(side="left")
            tk.Label(baris_kontrol, text=f"  {item['jumlah']}  ", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).pack(side="left")
            tk.Button(
                baris_kontrol,
                text="+",
                command=lambda i=idx: self._ubah_qty_keranjang(i, 1),
                bg=WARNA["latar"],
                fg=WARNA["hijau_tua"],
                relief="flat",
                width=2,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2",
            ).pack(side="left")
            tk.Button(
                baris_kontrol,
                text="Hapus",
                command=lambda i=idx: self._hapus_item_keranjang(i),
                bg=WARNA["merah_muda"],
                fg=WARNA["merah"],
                relief="flat",
                font=("Segoe UI", 8, "bold"),
                padx=7,
                pady=2,
                cursor="hand2",
            ).pack(side="right")

            ttk.Separator(self.area_keranjang).pack(fill="x", pady=(5, 2))

        self.label_total.config(text=rupiah(total))

    def _ubah_qty_keranjang(self, idx: int, delta: int):
        item = self.keranjang[idx]
        baru = item["jumlah"] + delta
        if baru < 1:
            self._hapus_item_keranjang(idx)
            return
        prod = self.db.koleksi_produk.get(item["kode"])
        if prod and baru > prod.stok:
            messagebox.showwarning("Stok Terbatas", f"Stok {prod.nama} hanya tersisa {prod.stok}.")
            return
        item["jumlah"] = baru
        item["subtotal"] = item["harga_satuan"] * baru
        self.render_keranjang()

    def _hapus_item_keranjang(self, i: int):
        self.keranjang.pop(i)
        self.render_keranjang()

    def _kosongkan_keranjang(self):
        self.keranjang.clear()
        self.render_keranjang()

    # --- DIALOG PEMBAYARAN ---
    def pembayaran(self):
        if not self.keranjang:
            messagebox.showwarning("Pesanan Kosong", "Tambahkan minimal 1 menu ke keranjang terlebih dahulu.")
            return
        total = sum(x["subtotal"] for x in self.keranjang)

        d = tk.Toplevel(self)
        d.title("Pembayaran Kasir")
        d.configure(bg=WARNA["panel"])
        d.transient(self)
        d.grab_set()
        d.minsize(460, 620)
        self._tengah_dialog(d, 490, 670)

        var_uang = tk.StringVar()

        def proses_bayar():
            try:
                teks_uang = bersihkan_angka_input(var_uang.get())
                if not teks_uang:
                    raise InputKosongError("Uang Diterima")
                try:
                    dibayar = int(teks_uang)
                except ValueError:
                    raise NilaiTidakValidError("Nominal uang bayar harus berupa angka!")
                hasil = self.db.simpan_transaksi(self.pengguna, self.keranjang, dibayar)
            except TitikKopiError as err:
                messagebox.showerror("Pembayaran Gagal", str(err), parent=d)
            else:
                salinan = [dict(x, topping=[dict(t) for t in x["topping"]]) for x in self.keranjang]
                self.keranjang = []
                d.destroy()
                self._tampilkan_nota(hasil, salinan)
                self.halaman_kasir()
            finally:
                self.var_status.set("Proses pembayaran telah dijalankan.")

        bawah = tk.Frame(d, bg=WARNA["panel"], padx=32, pady=14)
        bawah.pack(side="bottom", fill="x")
        lbl_kembali = tk.Label(bawah, text="Kembalian: Rp 0", font=("Segoe UI", 14, "bold"), bg=WARNA["panel"], fg=WARNA["hijau"])
        lbl_kembali.pack(pady=(0, 10))
        self._tombol(bawah, "KONFIRMASI PEMBAYARAN", proses_bayar, True, pady=12).pack(fill="x")

        hdr = tk.Frame(d, bg=WARNA["sidebar"], pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr, text="Pembayaran Tunai", font=("Segoe UI", 17, "bold"), bg=WARNA["sidebar"], fg="white").pack()
        tk.Label(hdr, text="Total yang harus dibayar", font=("Segoe UI", 9), bg=WARNA["sidebar"], fg="#CBE2D0").pack(pady=(1, 0))
        tk.Label(hdr, text=rupiah(total), font=("Segoe UI", 23, "bold"), bg=WARNA["sidebar"], fg="#B7E4C7").pack(pady=(1, 0))

        isi = tk.Frame(d, bg=WARNA["panel"], padx=32, pady=10)
        isi.pack(fill="both", expand=True)

        tk.Label(isi, text="Pilih Pecahan Uang Tunai:", font=("Segoe UI", 9, "bold"), bg=WARNA["panel"], fg=WARNA["teks"]).pack(pady=(2, 6))

        grid_uang = tk.Frame(isi, bg=WARNA["panel"])
        grid_uang.pack(fill="x")

        pecahan = [
            ("Rp 10.000", 10000, 0, 0),
            ("Rp 20.000", 20000, 0, 1),
            ("Rp 50.000", 50000, 1, 0),
            ("Rp 100.000", 100000, 1, 1),
        ]
        for label_p, nilai_p, r, c in pecahan:
            btn = tk.Button(
                grid_uang,
                text=label_p,
                command=lambda n=nilai_p: var_uang.set(str(n)),
                bg=WARNA["latar"],
                fg=WARNA["hijau_tua"],
                activebackground=WARNA["aksen2"],
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                cursor="hand2",
                pady=8,
            )
            btn.grid(row=r, column=c, sticky="nsew", padx=4, pady=4)

        btn_pas = tk.Button(
            grid_uang,
            text=f"Uang Pas ({rupiah(total)})",
            command=lambda: var_uang.set(str(total)),
            bg=WARNA["hijau_muda"],
            fg=WARNA["hijau"],
            activebackground="#C8E6C9",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            pady=8,
        )
        btn_pas.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=4, pady=4)
        grid_uang.grid_columnconfigure(0, weight=1)
        grid_uang.grid_columnconfigure(1, weight=1)

        tk.Label(isi, text="Atau ketik manual uang diterima (Rp):", bg=WARNA["panel"], fg=WARNA["abu"], font=("Segoe UI", 9)).pack(pady=(10, 4))
        ent_wrap = tk.Frame(isi, bg=WARNA["panel"], highlightbackground=WARNA["garis"], highlightthickness=1)
        ent_wrap.pack(fill="x")
        ent = tk.Entry(ent_wrap, textvariable=var_uang, font=("Segoe UI", 16), justify="center", relief="flat", bd=0, bg="#FAFBF9")
        ent.pack(ipady=5, fill="x", padx=4, pady=2)
        ent.focus()
        ent.bind("<Return>", lambda ev: proses_bayar())

        def hitung_kembali(*_):
            bersih = bersihkan_angka_input(var_uang.get())
            try:
                bayar = int(bersih) if bersih else 0
                kembali = bayar - total
            except ValueError:
                kembali = -total
            lbl_kembali.config(
                text="Kembalian: " + rupiah(max(0, kembali)),
                fg=WARNA["hijau"] if kembali >= 0 else WARNA["merah"],
            )

        var_uang.trace_add("write", hitung_kembali)

    def _tampilkan_nota(self, hasil: dict, items: list):
        garis = "-" * 40
        waktu_str = format_waktu_indo(hasil["waktu_obj"]).replace("  •  ", " ")
        baris = [
            "              TITIK KOPI",
            "        Terima kasih telah berkunjung",
            garis,
            "No. Nota : " + hasil["nomor"],
            "Waktu    : " + waktu_str,
            "Kasir    : " + self.pengguna["nama"],
            "Tempat   : " + self.pengguna["cabang"],
            garis,
        ]
        for x in items:
            baris.append(f"{x['nama']} x{x['jumlah']}")
            baris.append(f"  {rupiah(x['harga_satuan'])}   ->   {rupiah(x['subtotal'])}")
            for t in x["topping"]:
                baris.append(f"  + {t['nama']} x{x['jumlah'] * t['jumlah']}")
        baris += [
            garis,
            "TOTAL     : " + rupiah(hasil["total"]),
            "DIBAYAR   : " + rupiah(hasil["dibayar"]),
            "KEMBALIAN : " + rupiah(hasil["kembalian"]),
            garis,
            "         Pembayaran Lunas!",
        ]
        teks = "\n".join(baris)

        d = tk.Toplevel(self)
        d.title("Nota Pembayaran")
        d.configure(bg=WARNA["latar"])
        d.transient(self)
        d.minsize(460, 520)
        self._tengah_dialog(d, 500, 620)

        tk.Label(d, text="✓  Transaksi Berhasil Disimpan", font=("Segoe UI", 16, "bold"), bg=WARNA["latar"], fg=WARNA["hijau"]).pack(pady=12)

        bar = tk.Frame(d, bg=WARNA["latar"])
        bar.pack(side="bottom", fill="x", padx=18, pady=12)
        self._tombol(bar, "Simpan PDF", lambda: self._simpan_pdf(teks, hasil["nomor"])).pack(side="left", expand=True, fill="x", padx=4)
        self._tombol(bar, "Tutup", d.destroy, True).pack(side="left", expand=True, fill="x", padx=4)

        txt_wrap = tk.Frame(d, bg=WARNA["panel"], highlightbackground=WARNA["garis"], highlightthickness=1)
        txt_wrap.pack(padx=18, pady=4, fill="both", expand=True)
        sb = ttk.Scrollbar(txt_wrap, orient="vertical")
        area = tk.Text(txt_wrap, font=("Consolas", 10), bd=0, relief="flat", yscrollcommand=sb.set, padx=10, pady=8)
        sb.config(command=area.yview)
        sb.pack(side="right", fill="y")
        area.pack(side="left", fill="both", expand=True)
        area.insert("1.0", teks)
        area.config(state="disabled")

    def _simpan_pdf(self, teks: str, nomor: str):
        path = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile=nomor + ".pdf", filetypes=[("Dokumen PDF", "*.pdf")])
        if not path:
            return
        try:
            from reportlab.lib.pagesizes import A5
            from reportlab.pdfgen import canvas
            c = canvas.Canvas(path, pagesize=A5)
            _, h = A5
            y = h - 40
            c.setFont("Courier", 9)
            for line in teks.splitlines():
                c.drawString(35, y, line[:75])
                y -= 14
            c.save()
            messagebox.showinfo("Berhasil", "Nota PDF disimpan:\n" + path)
        except ImportError:
            messagebox.showerror("Modul Belum Terpasang", "Pasang reportlab dengan perintah: pip install reportlab")

    # --- 2. HALAMAN KELOLA MENU (KHUSUS ADMIN) ---
    def halaman_katalog(self):
        if self.pengguna["peran"] != "Admin":
            messagebox.showerror("Akses Ditolak", "Hanya Admin yang dapat mengatur menu!")
            return
        self._set_nav_aktif("katalog")
        self._ganti_konten()

        tk.Label(self.konten, text="Kelola Menu Titik Kopi", font=("Segoe UI", 20, "bold"), bg=WARNA["latar"], fg=WARNA["hijau_tua"]).pack(anchor="w", pady=(0, 10))

        form = tk.Frame(self.konten, bg=WARNA["panel"], highlightbackground=WARNA["garis"], highlightthickness=1, padx=16, pady=14)
        form.pack(fill="x", pady=(0, 10))

        v_kode = tk.StringVar()
        v_nama = tk.StringVar()
        v_kat = tk.StringVar(value="Coffee")
        v_harga = tk.StringVar()
        v_stok = tk.StringVar()
        v_rek = tk.StringVar()

        grid = tk.Frame(form, bg=WARNA["panel"])
        grid.pack(fill="x")

        tk.Label(grid, text="Kode Menu:", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=4)
        tk.Entry(grid, textvariable=v_kode).grid(row=0, column=1, padx=(6, 16), pady=4, sticky="ew")

        tk.Label(grid, text="Nama Menu:", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", pady=4)
        tk.Entry(grid, textvariable=v_nama).grid(row=0, column=3, padx=(6, 16), pady=4, sticky="ew")

        tk.Label(grid, text="Tag Topping:", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=0, column=4, sticky="w", pady=4)
        tk.Entry(grid, textvariable=v_rek).grid(row=0, column=5, padx=(6, 0), pady=4, sticky="ew")

        tk.Label(grid, text="Kategori:", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=4)
        ttk.Combobox(grid, textvariable=v_kat, values=["Coffee", "Non-Coffee"], state="readonly").grid(row=1, column=1, padx=(6, 16), pady=4, sticky="ew")

        tk.Label(grid, text="Harga (Rp):", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=1, column=2, sticky="w", pady=4)
        tk.Entry(grid, textvariable=v_harga).grid(row=1, column=3, padx=(6, 16), pady=4, sticky="ew")

        tk.Label(grid, text="Stok Cup:", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=1, column=4, sticky="w", pady=4)
        tk.Entry(grid, textvariable=v_stok).grid(row=1, column=5, padx=(6, 0), pady=4, sticky="ew")

        for col_idx in (1, 3, 5):
            grid.grid_columnconfigure(col_idx, weight=1)

        def bersihkan_form():
            v_kode.set(""); v_nama.set(""); v_kat.set("Coffee"); v_harga.set(""); v_stok.set(""); v_rek.set("")

        def rakit_objek() -> ProdukTitikKopi:
            if v_kat.get() == "Coffee":
                return MinumanCoffee(v_kode.get(), v_nama.get(), v_harga.get(), v_stok.get(), rekomendasi_topping=v_rek.get())
            return MinumanNonCoffee(v_kode.get(), v_nama.get(), v_harga.get(), v_stok.get(), rekomendasi_topping=v_rek.get())

        tabel_wrap = tk.Frame(self.konten, bg=WARNA["panel"], highlightbackground=WARNA["garis"], highlightthickness=1)
        kolom = ("kode", "nama", "kategori", "subclass", "harga", "rekomendasi", "stok")
        tree = ttk.Treeview(tabel_wrap, columns=kolom, show="headings")
        sb_v = ttk.Scrollbar(tabel_wrap, orient="vertical", command=tree.yview)
        sb_h = ttk.Scrollbar(tabel_wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=sb_v.set, xscrollcommand=sb_h.set)

        headers = [
            ("kode", "Kode", 75),
            ("nama", "Nama Menu", 165),
            ("kategori", "Kategori", 95),
            ("subclass", "Subclass OOP", 130),
            ("harga", "Harga Jual", 105),
            ("rekomendasi", "Tag Topping", 150),
            ("stok", "Stok", 60),
        ]
        for col, judul, w in headers:
            tree.heading(col, text=judul)
            tree.column(col, width=w, minwidth=55, anchor="center" if col in ("kode", "stok") else "w", stretch=True)

        def muat_tabel():
            for item in tree.get_children():
                tree.delete(item)
            for p in self.db.muat_produk_ke_memori():
                tree.insert("", "end", values=(
                    p.kode, p.nama, p.kategori_menu(), p.__class__.__name__,
                    rupiah(p.hitung_harga_akhir()), p.rekomendasi_topping or "-", p.stok
                ))

        def aksi_tambah():
            try:
                obj = rakit_objek()
                self.db.tambah_produk(self.pengguna, obj)
            except TitikKopiError as err:
                messagebox.showerror("Validasi Gagal", str(err))
            else:
                muat_tabel()
                bersihkan_form()
                messagebox.showinfo("Berhasil", f"Menu baru ditambahkan:\n{obj}")
            finally:
                self.var_status.set("Operasi tambah menu selesai.")

        def aksi_ubah():
            try:
                obj = rakit_objek()
                self.db.ubah_produk(self.pengguna, obj)
            except TitikKopiError as err:
                messagebox.showerror("Gagal Mengubah", str(err))
            else:
                muat_tabel()
                messagebox.showinfo("Berhasil", f"Data '{obj.nama}' berhasil diperbarui!")
            finally:
                self.var_status.set("Operasi ubah menu selesai.")

        def aksi_hapus():
            try:
                kode = v_kode.get()
                if not kode.strip():
                    raise InputKosongError("Kode Menu (pilih baris pada tabel)")
                if not messagebox.askyesno("Konfirmasi Hapus", f"Hapus menu '{kode.upper()}' dari daftar?"):
                    return
                self.db.hapus_produk(self.pengguna, kode)
            except TitikKopiError as err:
                messagebox.showerror("Gagal Menghapus", str(err))
            else:
                muat_tabel()
                bersihkan_form()
                messagebox.showinfo("Berhasil", f"Menu '{kode.upper()}' telah dihapus.")
            finally:
                self.var_status.set("Operasi hapus menu selesai.")

        bar_btn = tk.Frame(form, bg=WARNA["panel"])
        bar_btn.pack(fill="x", pady=(10, 0))
        tk.Label(bar_btn, text="Tips: Tag Topping opsional, mis. '+ Cream Cheese'", bg=WARNA["panel"], fg=WARNA["abu"], font=("Segoe UI", 8)).pack(side="left")
        btn_kanan = tk.Frame(bar_btn, bg=WARNA["panel"])
        btn_kanan.pack(side="right")
        self._tombol(btn_kanan, "Bersihkan", bersihkan_form, warna_bg="#DCE6DA", warna_hover="#C6D6C3", fg=WARNA["hijau_tua"], activeforeground=WARNA["hijau_tua"], pady=7).pack(side="left", padx=4)
        self._tombol(btn_kanan, "+ Tambah", aksi_tambah, warna_bg=WARNA["aksen"], warna_hover=WARNA["aksen_hover"], pady=7).pack(side="left", padx=4)
        self._tombol(btn_kanan, "✎ Ubah", aksi_ubah, warna_bg=WARNA["hijau_sedang"], warna_hover=WARNA["hijau_tua"], pady=7).pack(side="left", padx=4)
        self._tombol(btn_kanan, "🗑 Hapus", aksi_hapus, warna_bg=WARNA["merah"], warna_hover="#8E0000", pady=7).pack(side="left", padx=(4, 0))

        def pilih_baris(_event):
            sel = tree.selection()
            if not sel:
                return
            kode = tree.item(sel[0], "values")[0]
            p = self.db.koleksi_produk.get(kode)
            if p:
                v_kode.set(p.kode)
                v_nama.set(p.nama)
                v_kat.set(p.kategori_menu())
                v_harga.set(str(int(p.harga)))
                v_stok.set(str(p.stok))
                v_rek.set(p.rekomendasi_topping)

        tree.bind("<<TreeviewSelect>>", pilih_baris)
        sb_v.pack(side="right", fill="y")
        sb_h.pack(side="bottom", fill="x")
        tree.pack(side="left", fill="both", expand=True)
        tabel_wrap.pack(fill="both", expand=True)
        muat_tabel()

    # --- 3. HALAMAN LAPORAN ---
    def halaman_laporan(self):
        self._set_nav_aktif("laporan")
        self._ganti_konten()
        latar, tua = WARNA["latar"], WARNA["hijau_tua"]
        tk.Label(self.konten, text="Laporan & Riwayat Penjualan", font=("Segoe UI", 20, "bold"), bg=latar, fg=tua).pack(anchor="w", pady=(0, 10))

        bar = tk.Frame(self.konten, bg=latar)
        bar.pack(fill="x", pady=(0, 8))
        cari = tk.StringVar()
        cabang = tk.StringVar(value="Semua Tempat")
        tk.Label(bar, text="🔍 Nama akun:", bg=latar, fg=tua, font=("Segoe UI", 10, "bold")).pack(side="left")
        ent = tk.Entry(bar, textvariable=cari, font=("Segoe UI", 12), width=24)
        ent.pack(side="left", padx=(8, 16), ipady=4)
        ttk.Combobox(bar, textvariable=cabang, values=["Semua Tempat"] + DAFTAR_CABANG,
                     state="readonly", width=18).pack(side="left")
        ringkas = tk.Label(self.konten, bg=WARNA["panel"], fg=tua, font=("Segoe UI", 12, "bold"), anchor="w", padx=14, pady=12)
        ringkas.pack(fill="x", pady=(0, 8))

        wrap = tk.Frame(self.konten, bg=WARNA["panel"])
        wrap.pack(fill="both", expand=True)
        kolom = [("nota", "Nomor Nota", 190), ("waktu", "Waktu", 150), ("kasir", "Nama Akun", 150),
                 ("cabang", "Tempat", 120), ("total", "Total Bayar", 110)]
        tree = ttk.Treeview(wrap, columns=[k[0] for k in kolom], show="headings")
        sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        for col, judul, w in kolom:
            tree.heading(col, text=judul)
            tree.column(col, width=w, stretch=True)
        sb.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)

        def muat(*_):
            tempat = "" if cabang.get() == "Semua Tempat" else cabang.get()
            rows = self.db.riwayat(cari.get(), tempat)
            tree.delete(*tree.get_children())
            for r in rows:
                tree.insert("", "end", values=(r["nomor_nota"], r["waktu"], r["nama_kasir"], r["cabang"] or "-", rupiah(r["total"])))
            hari = datetime.now().strftime("%Y-%m-%d")
            ini = [r for r in rows if r["waktu"].startswith(hari)]
            ringkas.config(text=f"Hari ini: {len(ini)} nota, {rupiah(sum(r['total'] for r in ini))}     |     "
                                f"Semua riwayat: {len(rows)} nota, {rupiah(sum(r['total'] for r in rows))}")

        cari.trace_add("write", muat)
        cabang.trace_add("write", muat)
        muat()
        ent.focus()

    # --- 4. HALAMAN KELOLA AKUN (KHUSUS ADMIN) ---
    def halaman_akun(self):
        if self.pengguna["peran"] != "Admin":
            messagebox.showerror("Akses Ditolak", "Hanya Admin yang dapat mengelola akun!")
            return
        self._set_nav_aktif("akun")
        self._ganti_konten()
        tk.Label(self.konten, text="Manajemen Akun Kasir & Admin", font=("Segoe UI", 20, "bold"), bg=WARNA["latar"], fg=WARNA["hijau_tua"]).pack(anchor="w", pady=(0, 12))

        form = tk.Frame(self.konten, bg=WARNA["panel"], highlightbackground=WARNA["garis"], highlightthickness=1, padx=18, pady=14)
        form.pack(fill="x", pady=(0, 10))
        nama = tk.StringVar(); username = tk.StringVar(); pin = tk.StringVar(); peran = tk.StringVar(value="Kasir")

        grid = tk.Frame(form, bg=WARNA["panel"])
        grid.pack(fill="x")
        tk.Label(grid, text="Nama Lengkap:", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=4)
        tk.Entry(grid, textvariable=nama).grid(row=0, column=1, padx=(8, 18), pady=4, sticky="ew")

        tk.Label(grid, text="Username:", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", pady=4)
        tk.Entry(grid, textvariable=username).grid(row=0, column=3, padx=(8, 0), pady=4, sticky="ew")

        tk.Label(grid, text="Sandi / PIN:", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=4)
        tk.Entry(grid, textvariable=pin, show="●").grid(row=1, column=1, padx=(8, 18), pady=4, sticky="ew")

        tk.Label(grid, text="Peran:", bg=WARNA["panel"], fg=WARNA["teks"], font=("Segoe UI", 9, "bold")).grid(row=1, column=2, sticky="w", pady=4)
        ttk.Combobox(grid, textvariable=peran, values=["Kasir", "Admin"], state="readonly").grid(row=1, column=3, padx=(8, 0), pady=4, sticky="ew")

        grid.grid_columnconfigure(1, weight=1)
        grid.grid_columnconfigure(3, weight=1)

        def tambah():
            try:
                self.db.tambah_akun(self.pengguna, nama.get(), username.get(), pin.get(), peran.get())
            except TitikKopiError as ex:
                messagebox.showerror("Gagal Membuat Akun", str(ex))
            except Exception as ex:
                messagebox.showerror("Kesalahan", f"Username sudah digunakan:\n{ex}")
            else:
                messagebox.showinfo("Berhasil", "Akun baru berhasil dibuat.")
                self.halaman_akun()

        self._tombol(form, "+ Buat Akun", tambah, True, pady=8).pack(anchor="e", pady=(10, 0))

        tabel_wrap = tk.Frame(self.konten, bg=WARNA["panel"], highlightbackground=WARNA["garis"], highlightthickness=1)
        tree = ttk.Treeview(tabel_wrap, columns=("id", "nama", "username", "peran", "status"), show="headings")
        sb_v = ttk.Scrollbar(tabel_wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb_v.set)

        for col, judul, w in [("id", "ID", 60), ("nama", "Nama", 200), ("username", "Username", 160), ("peran", "Peran", 110), ("status", "Status", 110)]:
            tree.heading(col, text=judul)
            tree.column(col, width=w, anchor="center" if col in ("id", "peran", "status") else "w", stretch=True)
        sb_v.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        tabel_wrap.pack(fill="both", expand=True, pady=(0, 8))

        for u in self.db.daftar_akun():
            tree.insert("", "end", values=(
                u["id"], u["nama"], u["username"], u["peran"],
                "Aktif" if u["aktif"] else "Nonaktif"
            ))

        def toggle_status():
            try:
                pilih = tree.selection()
                if not pilih:
                    raise InputKosongError("Baris Akun pada Tabel")
                vals = tree.item(pilih[0], "values")
                uid = int(vals[0])
                status_baru = 0 if vals[4] == "Aktif" else 1
                self.db.ubah_status_akun(self.pengguna, uid, status_baru)
            except TitikKopiError as err:
                messagebox.showwarning("Aksi Ditolak", str(err))
            else:
                self.halaman_akun()

        def hapus_akun_terpilih():
            try:
                pilih = tree.selection()
                if not pilih:
                    raise InputKosongError("Baris Akun pada Tabel")
                vals = tree.item(pilih[0], "values")
                uid, nama_akun, peran_akun = int(vals[0]), vals[1], vals[3]
                if not messagebox.askyesno(
                    "Konfirmasi Hapus Akun",
                    f"Hapus permanen akun {peran_akun} '{nama_akun}'?"
                ):
                    return
                self.db.hapus_akun(self.pengguna, uid)
            except TitikKopiError as err:
                messagebox.showerror("Gagal Menghapus Akun", str(err))
            else:
                messagebox.showinfo("Berhasil", f"Akun '{nama_akun}' berhasil dihapus.")
                self.halaman_akun()

        bar_aksi = tk.Frame(self.konten, bg=WARNA["latar"])
        bar_aksi.pack(anchor="e", pady=(0, 6))
        self._tombol(
            bar_aksi, "🔄 Aktifkan / Nonaktifkan", toggle_status,
            warna_bg=WARNA["hijau_sedang"], warna_hover=WARNA["hijau_tua"], pady=8
        ).pack(side="left", padx=6)
        self._tombol(
            bar_aksi, "🗑 Hapus Akun Terpilih", hapus_akun_terpilih,
            warna_bg=WARNA["merah"], warna_hover="#8E0000", pady=8
        ).pack(side="left")

    def keluar(self):
        if messagebox.askyesno("Konfirmasi Keluar", "Apakah Anda yakin ingin keluar dari sesi ini?"):
            self.pengguna = None
            self.keranjang = []
            self.tampilkan_login()


if __name__ == "__main__":
    app = AplikasiTitikKopi()
    app.mainloop()
