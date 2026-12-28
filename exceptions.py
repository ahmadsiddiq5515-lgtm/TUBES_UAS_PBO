class TitikKopiError(Exception):
    """Base Custom Exception untuk seluruh aturan bisnis Titik Kopi."""
    pass


class InputKosongError(TitikKopiError):
    """Dilempar apabila kolom input wajib dibiarkan kosong."""
    def __init__(self, nama_field: str):
        super().__init__(f"Kolom '{nama_field}' wajib diisi dan tidak boleh kosong!")


class NilaiTidakValidError(TitikKopiError):
    """Dilempar apabila harga, stok, PIN, atau uang pembayaran tidak valid."""
    def __init__(self, pesan: str):
        super().__init__(pesan)


class StokTidakCukupError(TitikKopiError):
    """Dilempar apabila stok menu atau topping tidak mencukupi."""
    def __init__(self, nama_item: str, sisa_stok: int):
        super().__init__(
            f"Stok '{nama_item}' tidak mencukupi! Sisa stok tersedia: {sisa_stok}."
        )


class AksesDitolakError(TitikKopiError):
    """Dilempar apabila akun Kasir mencoba mengakses fitur khusus Admin."""
    def __init__(self, pesan: str = "Akses ditolak! Fitur ini hanya dapat digunakan oleh Admin."):
        super().__init__(pesan)
