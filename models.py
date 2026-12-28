from abc import ABC, abstractmethod
from exceptions import InputKosongError, NilaiTidakValidError, StokTidakCukupError


class ProdukTitikKopi(ABC):
    """Abstract Base Class (ABC) sebagai induk seluruh varian menu Titik Kopi."""

    def __init__(
        self,
        kode: str,
        nama: str,
        harga: float,
        stok: int,
        warna_utama: str = "#2D6A4F",
        warna_aksen: str = "#E8F5E9",
        rekomendasi_topping: str = "",
    ):
        self.kode = kode
        self.nama = nama
        self.harga = harga
        self.stok = stok
        self.warna_utama = warna_utama
        self.warna_aksen = warna_aksen
        self.rekomendasi_topping = (rekomendasi_topping or "").strip()

    # --- ENCAPSULATION (Atribut Protected + Getter & Setter) ---
    @property
    def kode(self) -> str:
        return self._kode

    @kode.setter
    def kode(self, value: str):
        if not value or not value.strip():
            raise InputKosongError("Kode Menu")
        self._kode = value.strip().upper()

    @property
    def nama(self) -> str:
        return self._nama

    @nama.setter
    def nama(self, value: str):
        if not value or not value.strip():
            raise InputKosongError("Nama Menu")
        self._nama = value.strip()

    @property
    def harga(self) -> float:
        return self._harga

    @harga.setter
    def harga(self, value: float):
        try:
            nilai = float(value)
        except (TypeError, ValueError):
            raise NilaiTidakValidError("Harga menu harus berupa angka yang valid!")
        if nilai <= 0:
            raise NilaiTidakValidError("Harga menu harus lebih dari Rp 0!")
        self._harga = nilai

    @property
    def stok(self) -> int:
        return self._stok

    @stok.setter
    def stok(self, value: int):
        try:
            nilai = int(value)
        except (TypeError, ValueError):
            raise NilaiTidakValidError("Stok harus berupa bilangan bulat!")
        if nilai < 0:
            raise NilaiTidakValidError("Stok menu tidak boleh bernilai negatif!")
        self._stok = nilai

    def validasi_pembelian(self, jumlah: int):
        if jumlah < 1:
            raise NilaiTidakValidError("Jumlah pesanan minimal 1 cup!")
        if jumlah > self._stok:
            raise StokTidakCukupError(self._nama, self._stok)

    # --- ABSTRACTION ---
    @abstractmethod
    def hitung_harga_akhir(self) -> float:
        """Menghitung harga jual final sesuai aturan varian menu."""
        pass

    @abstractmethod
    def kategori_menu(self) -> str:
        """Mengembalikan kategori menu ('Coffee' atau 'Non-Coffee')."""
        pass

    @abstractmethod
    def keterangan_varian(self) -> str:
        """Menjelaskan karakteristik varian menu."""
        pass

    # --- DUNDER METHODS ---
    def __str__(self) -> str:
        return (
            f"[{self.kode}] {self.nama} ({self.kategori_menu()}) - "
            f"Rp {self.hitung_harga_akhir():,.0f} | Stok: {self.stok}"
        )

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(kode='{self.kode}', nama='{self.nama}', "
            f"harga={self.harga}, stok={self.stok})"
        )


class MinumanCoffee(ProdukTitikKopi):
    """Subclass 1: Varian Espresso & Coffee Base Titik Kopi."""

    def __init__(
        self,
        kode: str,
        nama: str,
        harga: float,
        stok: int,
        pajak_inklusi: float = 10.0,
        warna_utama: str = "#2D6A4F",
        warna_aksen: str = "#E8F5E9",
        rekomendasi_topping: str = "",
    ):
        super().__init__(kode, nama, harga, stok, warna_utama, warna_aksen, rekomendasi_topping)
        self.pajak_inklusi = pajak_inklusi

    @property
    def pajak_inklusi(self) -> float:
        return self._pajak_inklusi

    @pajak_inklusi.setter
    def pajak_inklusi(self, value: float):
        try:
            nilai = float(value)
        except (TypeError, ValueError):
            raise NilaiTidakValidError("Persentase pajak harus berupa angka!")
        if nilai < 0 or nilai > 50:
            raise NilaiTidakValidError("Persentase pajak harus di antara 0% - 50%!")
        self._pajak_inklusi = nilai

    # --- POLYMORPHISM (Method Overriding) ---
    def hitung_harga_akhir(self) -> float:
        return round(self.harga)

    def kategori_menu(self) -> str:
        return "Coffee"

    def keterangan_varian(self) -> str:
        return f"Espresso Base • Inklusi PB1 {self._pajak_inklusi:.0f}%"


class MinumanNonCoffee(ProdukTitikKopi):
    """Subclass 2: Varian Non-Coffee (Matcha & Chocolate Series) Titik Kopi."""

    def __init__(
        self,
        kode: str,
        nama: str,
        harga: float,
        stok: int,
        diskon_persen: float = 0.0,
        warna_utama: str = "#40916C",
        warna_aksen: str = "#E8F5E9",
        rekomendasi_topping: str = "",
    ):
        super().__init__(kode, nama, harga, stok, warna_utama, warna_aksen, rekomendasi_topping)
        self.diskon_persen = diskon_persen

    @property
    def diskon_persen(self) -> float:
        return self._diskon_persen

    @diskon_persen.setter
    def diskon_persen(self, value: float):
        try:
            nilai = float(value)
        except (TypeError, ValueError):
            raise NilaiTidakValidError("Persentase diskon harus berupa angka!")
        if nilai < 0 or nilai > 90:
            raise NilaiTidakValidError("Diskon harus di antara 0% - 90%!")
        self._diskon_persen = nilai

    # --- POLYMORPHISM (Method Overriding) ---
    def hitung_harga_akhir(self) -> float:
        potongan = self.harga * (self._diskon_persen / 100.0)
        return round(self.harga - potongan)

    def kategori_menu(self) -> str:
        return "Non-Coffee"

    def keterangan_varian(self) -> str:
        if self._diskon_persen > 0:
            return f"Non-Coffee • Diskon {self._diskon_persen:.0f}%"
        return "Non-Coffee • Bebas Kafein"
