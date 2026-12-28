import sqlite3
import hashlib
from datetime import datetime
from typing import Dict, List
from models import ProdukTitikKopi, MinumanCoffee, MinumanNonCoffee
from exceptions import NilaiTidakValidError, StokTidakCukupError, AksesDitolakError


def hash_pin(pin: str) -> str:
    return hashlib.sha256(pin.encode("utf-8")).hexdigest()


class BasisDataTitikKopi:
    """Mengelola database SQLite dan Collections of Objects (Dictionary of Objects)."""

    MENU_AWAL = [
        ("COF01", "Butterscotch", "Coffee", 18000, 50, 10.0, "#C68642", "#FFF3D6", "+ Seasalt & Crumble"),
        ("COF02", "Salted Caramel", "Coffee", 15000, 50, 10.0, "#B87333", "#FBE8C8", ""),
        ("COF03", "Brown Sugar", "Coffee", 14000, 50, 10.0, "#6F4E37", "#F5E6D3", ""),
        ("COF04", "Americano", "Coffee", 10000, 50, 10.0, "#2C1810", "#4A2C1D", ""),
        ("COF05", "Tropical Americano", "Coffee", 15000, 50, 10.0, "#9E472A", "#F4A261", ""),
        ("COF06", "Pandan", "Coffee", 15000, 50, 10.0, "#5B9A36", "#E8F5E9", ""),
        ("COF07", "Tiramisu", "Coffee", 18000, 50, 10.0, "#8D5B4C", "#FFF8E7", "+ Cream Cheese"),
        ("COF08", "Berry Americano", "Coffee", 15000, 50, 10.0, "#8E244D", "#F8BBD0", ""),
        ("NON01", "Choco Hazelnut", "Non-Coffee", 18000, 50, 0.0, "#4E2A1E", "#D7CCC8", "+ Cream Cheese"),
        ("NON02", "Matcha Latte", "Non-Coffee", 15000, 50, 0.0, "#558B2F", "#F1F8E9", "+ Cream Cheese"),
        ("NON03", "Matcha Cloud", "Non-Coffee", 15000, 50, 0.0, "#689F38", "#FFFFFF", "+ Cream Cheese"),
    ]

    REKOMENDASI_DEFAULT = {item[0]: item[8] for item in MENU_AWAL}

    TOPPING_AWAL = [
        ("TOP01", "Cream Cheese", 4000, 50),
        ("TOP02", "Crumble", 3000, 50),
        ("TOP03", "Extra Shot", 3000, 50),
    ]

    def __init__(self, nama_db: str = "titik_kopi_pos.db"):
        self.nama_db = nama_db
        # Collection of Objects: Dictionary memetakan kode -> objek ProdukTitikKopi
        self.koleksi_produk: Dict[str, ProdukTitikKopi] = {}
        self.buat_tabel()
        self.isi_data_awal()
        self.muat_produk_ke_memori()

    def koneksi(self):
        conn = sqlite3.connect(self.nama_db)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def buat_tabel(self):
        with self.koneksi() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                pin_hash TEXT NOT NULL,
                peran TEXT NOT NULL CHECK(peran IN ('Admin','Kasir')),
                aktif INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS products(
                kode TEXT PRIMARY KEY,
                nama TEXT NOT NULL,
                kategori TEXT NOT NULL,
                harga REAL NOT NULL,
                stok INTEGER NOT NULL DEFAULT 0,
                nilai_khusus REAL NOT NULL DEFAULT 0,
                warna_utama TEXT NOT NULL DEFAULT '#2D6A4F',
                warna_aksen TEXT NOT NULL DEFAULT '#E8F5E9',
                rekomendasi_topping TEXT NOT NULL DEFAULT '',
                aktif INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS toppings(
                kode TEXT PRIMARY KEY,
                nama TEXT NOT NULL,
                harga INTEGER NOT NULL,
                stok INTEGER NOT NULL DEFAULT 0,
                aktif INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS transactions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nomor_nota TEXT UNIQUE NOT NULL,
                waktu TEXT NOT NULL,
                user_id INTEGER,
                nama_kasir TEXT NOT NULL DEFAULT 'Kasir',
                total INTEGER NOT NULL,
                dibayar INTEGER NOT NULL,
                kembalian INTEGER NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
            );
            CREATE TABLE IF NOT EXISTS transaction_details(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id INTEGER NOT NULL,
                product_code TEXT NOT NULL,
                nama_produk TEXT NOT NULL,
                harga_satuan INTEGER NOT NULL,
                jumlah INTEGER NOT NULL,
                subtotal INTEGER NOT NULL,
                FOREIGN KEY(transaction_id) REFERENCES transactions(id)
            );
            CREATE TABLE IF NOT EXISTS transaction_toppings(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                detail_id INTEGER NOT NULL,
                topping_code TEXT NOT NULL,
                nama_topping TEXT NOT NULL,
                harga INTEGER NOT NULL,
                jumlah INTEGER NOT NULL,
                FOREIGN KEY(detail_id) REFERENCES transaction_details(id)
            );
            """)
            if "cabang" not in {r["name"] for r in c.execute("PRAGMA table_info(transactions)")}:
                c.execute("ALTER TABLE transactions ADD COLUMN cabang TEXT NOT NULL DEFAULT ''")
            kolom_produk = {r["name"] for r in c.execute("PRAGMA table_info(products)").fetchall()}
            if "rekomendasi_topping" not in kolom_produk:
                c.execute("ALTER TABLE products ADD COLUMN rekomendasi_topping TEXT NOT NULL DEFAULT ''")

    def isi_data_awal(self):
        with self.koneksi() as c:
            if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
                c.execute(
                    "INSERT INTO users(nama,username,pin_hash,peran) VALUES(?,?,?,?)",
                    ("Administrator", "admin", hash_pin("titikkopi2024"), "Admin")
                )
            for item in self.MENU_AWAL:
                c.execute(
                    """INSERT OR IGNORE INTO products
                       (kode,nama,kategori,harga,stok,nilai_khusus,warna_utama,warna_aksen,rekomendasi_topping)
                       VALUES(?,?,?,?,?,?,?,?,?)""",
                    item
                )
            for kode, rek in self.REKOMENDASI_DEFAULT.items():
                if rek:
                    c.execute(
                        "UPDATE products SET rekomendasi_topping=? WHERE kode=? AND (rekomendasi_topping IS NULL OR rekomendasi_topping='')",
                        (rek, kode)
                    )
            for kode, nama, harga, stok in self.TOPPING_AWAL:
                c.execute(
                    "INSERT OR IGNORE INTO toppings(kode,nama,harga,stok) VALUES(?,?,?,?)",
                    (kode, nama, harga, stok)
                )

    def _instansiasi_produk(self, row: sqlite3.Row) -> ProdukTitikKopi:
        rek = row["rekomendasi_topping"] if "rekomendasi_topping" in row.keys() else ""
        if row["kategori"] == "Coffee":
            return MinumanCoffee(
                row["kode"], row["nama"], row["harga"], row["stok"],
                row["nilai_khusus"], row["warna_utama"], row["warna_aksen"], rek
            )
        return MinumanNonCoffee(
            row["kode"], row["nama"], row["harga"], row["stok"],
            row["nilai_khusus"], row["warna_utama"], row["warna_aksen"], rek
        )

    def muat_produk_ke_memori(self) -> List[ProdukTitikKopi]:
        """Memuat seluruh menu aktif dari SQLite ke Dictionary of Objects."""
        self.koleksi_produk.clear()
        with self.koneksi() as c:
            rows = c.execute("SELECT * FROM products WHERE aktif=1 ORDER BY kode").fetchall()
            for row in rows:
                obj = self._instansiasi_produk(row)
                self.koleksi_produk[obj.kode] = obj
        return list(self.koleksi_produk.values())

    def filter_produk(self, kategori: str = "Semua", kata_kunci: str = "") -> List[ProdukTitikKopi]:
        hasil = []
        kw = kata_kunci.strip().lower()
        for prod in self.koleksi_produk.values():
            cocok_kat = (kategori == "Semua") or (prod.kategori_menu() == kategori)
            cocok_kw = (not kw) or (kw in prod.nama.lower()) or (kw in prod.kode.lower())
            if cocok_kat and cocok_kw:
                hasil.append(prod)
        return hasil

    # --- CRUD MENU KHUSUS ADMIN ---
    def _cek_admin(self, pengguna: dict):
        if not pengguna or pengguna.get("peran") != "Admin":
            raise AksesDitolakError()

    def tambah_produk(self, pengguna: dict, produk: ProdukTitikKopi):
        self._cek_admin(pengguna)
        if produk.kode in self.koleksi_produk:
            raise NilaiTidakValidError(f"Kode menu '{produk.kode}' sudah terdaftar!")
        nilai_khusus = (
            produk.pajak_inklusi if isinstance(produk, MinumanCoffee) else produk.diskon_persen
        )
        with self.koneksi() as c:
            c.execute(
                """INSERT INTO products
                   (kode,nama,kategori,harga,stok,nilai_khusus,warna_utama,warna_aksen,rekomendasi_topping,aktif)
                   VALUES(?,?,?,?,?,?,?,?,?,1)""",
                (
                    produk.kode, produk.nama, produk.kategori_menu(),
                    produk.harga, produk.stok, nilai_khusus,
                    produk.warna_utama, produk.warna_aksen, produk.rekomendasi_topping
                )
            )
        self.koleksi_produk[produk.kode] = produk

    def ubah_produk(self, pengguna: dict, produk: ProdukTitikKopi):
        self._cek_admin(pengguna)
        if produk.kode not in self.koleksi_produk:
            raise NilaiTidakValidError(f"Menu '{produk.kode}' tidak ditemukan!")
        nilai_khusus = (
            produk.pajak_inklusi if isinstance(produk, MinumanCoffee) else produk.diskon_persen
        )
        with self.koneksi() as c:
            c.execute(
                """UPDATE products
                   SET nama=?, kategori=?, harga=?, stok=?, nilai_khusus=?, rekomendasi_topping=?
                   WHERE kode=?""",
                (
                    produk.nama, produk.kategori_menu(), produk.harga,
                    produk.stok, nilai_khusus, produk.rekomendasi_topping, produk.kode
                )
            )
        self.koleksi_produk[produk.kode] = produk

    def hapus_produk(self, pengguna: dict, kode: str):
        self._cek_admin(pengguna)
        kode_up = kode.strip().upper()
        if kode_up not in self.koleksi_produk:
            raise NilaiTidakValidError(f"Menu '{kode_up}' tidak ditemukan untuk dihapus!")
        with self.koneksi() as c:
            c.execute("DELETE FROM products WHERE kode=?", (kode_up,))
        del self.koleksi_produk[kode_up]

    # --- OPERASI KASIR & TRANSAKSI ---
    def masuk(self, pin: str):
        with self.koneksi() as c:
            for row in c.execute("SELECT * FROM users WHERE aktif=1").fetchall():
                if row["pin_hash"] == hash_pin(pin):
                    return dict(row)
        return None

    def daftar_topping(self):
        with self.koneksi() as c:
            return c.execute("SELECT * FROM toppings WHERE aktif=1 ORDER BY nama").fetchall()

    def simpan_transaksi(self, pengguna: dict, keranjang: list, dibayar: int) -> dict:
        total = sum(item["subtotal"] for item in keranjang)
        if dibayar < total:
            raise NilaiTidakValidError("Uang pembayaran masih kurang dari total pesanan!")
        waktu = datetime.now()
        nomor = "TK-" + waktu.strftime("%Y%m%d-%H%M%S-%f")[:19]

        with self.koneksi() as c:
            kebutuhan_top = {}
            nama_top = {}
            for item in keranjang:
                row_p = c.execute("SELECT stok FROM products WHERE kode=?", (item["kode"],)).fetchone()
                if not row_p or row_p["stok"] < item["jumlah"]:
                    raise StokTidakCukupError(item["nama"], row_p["stok"] if row_p else 0)
                for top in item["topping"]:
                    kebutuhan_top[top["kode"]] = kebutuhan_top.get(top["kode"], 0) + (item["jumlah"] * top["jumlah"])
                    nama_top[top["kode"]] = top["nama"]

            for kode_t, jml_t in kebutuhan_top.items():
                row_t = c.execute("SELECT stok FROM toppings WHERE kode=?", (kode_t,)).fetchone()
                if not row_t or row_t["stok"] < jml_t:
                    raise StokTidakCukupError(f"Topping {nama_top[kode_t]}", row_t["stok"] if row_t else 0)

            cur = c.execute(
                """INSERT INTO transactions(nomor_nota,waktu,user_id,nama_kasir,total,dibayar,kembalian,cabang)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (nomor, waktu.strftime("%Y-%m-%d %H:%M:%S"), pengguna["id"], pengguna["nama"], total, dibayar, dibayar - total, pengguna.get("cabang", ""))
            )
            trx_id = cur.lastrowid

            for item in keranjang:
                curd = c.execute(
                    """INSERT INTO transaction_details
                       (transaction_id,product_code,nama_produk,harga_satuan,jumlah,subtotal)
                       VALUES(?,?,?,?,?,?)""",
                    (trx_id, item["kode"], item["nama"], item["harga_satuan"], item["jumlah"], item["subtotal"])
                )
                det_id = curd.lastrowid
                c.execute("UPDATE products SET stok=stok-? WHERE kode=?", (item["jumlah"], item["kode"]))
                for top in item["topping"]:
                    jml_t = item["jumlah"] * top["jumlah"]
                    c.execute(
                        """INSERT INTO transaction_toppings(detail_id,topping_code,nama_topping,harga,jumlah)
                           VALUES(?,?,?,?,?)""",
                        (det_id, top["kode"], top["nama"], top["harga"], jml_t)
                    )
                    c.execute("UPDATE toppings SET stok=stok-? WHERE kode=?", (jml_t, top["kode"]))

        self.muat_produk_ke_memori()
        return {
            "nomor": nomor,
            "waktu_obj": waktu,
            "total": total,
            "dibayar": dibayar,
            "kembalian": dibayar - total
        }

    # --- MANAJEMEN AKUN KHUSUS ADMIN ---
    def tambah_akun(self, pengguna: dict, nama: str, username: str, pin: str, peran: str):
        self._cek_admin(pengguna)
        if not nama.strip() or not username.strip():
            raise NilaiTidakValidError("Nama lengkap dan username wajib diisi!")
        if len(pin.strip()) < 6:
            raise NilaiTidakValidError("Sandi / PIN minimal harus terdiri dari 6 karakter!")
        with self.koneksi() as c:
            c.execute(
                "INSERT INTO users(nama,username,pin_hash,peran) VALUES(?,?,?,?)",
                (nama.strip(), username.strip(), hash_pin(pin.strip()), peran)
            )

    def daftar_akun(self):
        with self.koneksi() as c:
            return c.execute("SELECT id,nama,username,peran,aktif FROM users ORDER BY id").fetchall()

    def ubah_status_akun(self, pengguna: dict, user_id: int, aktif: int):
        self._cek_admin(pengguna)
        if user_id == pengguna["id"]:
            raise NilaiTidakValidError("Akun yang sedang dipakai login tidak dapat dinonaktifkan!")
        with self.koneksi() as c:
            c.execute("UPDATE users SET aktif=? WHERE id=?", (aktif, user_id))

    def hapus_akun(self, pengguna: dict, user_id: int):
        """Menghapus akun Kasir maupun Admin lain secara permanen."""
        self._cek_admin(pengguna)
        if user_id == pengguna["id"]:
            raise NilaiTidakValidError("Akun yang sedang Anda gunakan login tidak dapat dihapus!")
        with self.koneksi() as c:
            target = c.execute("SELECT nama FROM users WHERE id=?", (user_id,)).fetchone()
            if not target:
                raise NilaiTidakValidError("Akun tidak ditemukan di database!")
            # Karena ON DELETE SET NULL pada transactions, riwayat nota tetap aman meski akun dihapus
            c.execute("DELETE FROM users WHERE id=?", (user_id,))

    def riwayat(self, nama: str = "", cabang: str = ""):
        """Riwayat transaksi, dicari berdasarkan nama/username akun dan tempat."""
        kata = nama.strip()
        with self.koneksi() as c:
            return c.execute(
                """SELECT t.nomor_nota, t.waktu, t.nama_kasir, t.cabang, t.total
                   FROM transactions t LEFT JOIN users u ON u.id = t.user_id
                   WHERE (instr(lower(t.nama_kasir), lower(?)) > 0
                          OR instr(lower(COALESCE(u.username,'')), lower(?)) > 0 OR ? = '')
                     AND (? = '' OR t.cabang = ?)
                   ORDER BY t.id DESC""",
                (kata, kata, kata, cabang, cabang)
            ).fetchall()

    def laporan_hari_ini(self):
        hari = datetime.now().strftime("%Y-%m-%d")
        with self.koneksi() as c:
            return c.execute(
                """SELECT COUNT(*) jumlah, COALESCE(SUM(total),0) omzet
                   FROM transactions WHERE substr(waktu,1,10)=?""",
                (hari,)
            ).fetchone()
