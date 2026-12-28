# TITIK KOPI 
"Installer Windows (.exe) tersedia pada tab Releases di sebelah kanan"
Aplikasi kasir desktop Windows berbasis Python, Tkinter, dan SQLite. Seluruh antarmuka menggunakan Bahasa Indonesia.

## Cara menjalankan
1. Pastikan Python 3.10 atau lebih baru sudah terpasang.
2. Ekstrak folder proyek.
3. Buka Command Prompt pada folder proyek.
4. Jalankan: `python main.py`

## Fitur awal
- Login menggunakan sandi atau PIN rahasia (kredensial admin tidak ditampilkan di layar masuk).
- Akun Admin dikelola secara tertutup; hubungi pengelola untuk akses awal.
- Admin dapat membuat akun Admin/Kasir.
- Menu Coffee, Non-Coffee, dan topping sesuai daftar harga.
- Keranjang, jumlah pesanan, total, pembayaran tunai, dan kembalian.
- Nota dapat ditampilkan, disimpan sebagai PDF, dan dikirim ke printer bawaan Windows.
- Stok produk dan topping berkurang setelah pembayaran berhasil.
- Kelola stok dan ringkasan penjualan harian.
- Database dibuat otomatis pada penggunaan pertama: `titik_kopi_pos.db`.

## Membuat PDF
Untuk menyimpan nota sebagai PDF, pasang dependensi:
`pip install reportlab`

## Membuat installer Windows
1. Pastikan Python 3.10 atau lebih baru dan Inno Setup terpasang.
2. Buat dan aktifkan virtual environment di PowerShell:
   `python -m venv .venv-build`
   `.\.venv-build\Scripts\Activate.ps1`
3. Pasang dependensi build: `python -m pip install -r requirements-build.txt`
4. Jalankan: `.\build_windows.ps1`
5. Installer siap dipasang akan dibuat di `dist\TitikKopiPOS-Setup.exe`.

Database aplikasi terpasang disimpan terpisah di `%LOCALAPPDATA%\TitikKopiPOS`, sehingga tetap aman saat aplikasi diperbarui atau dipasang ulang. Folder database itu perlu dicadangkan secara terpisah.

## Catatan penting
- Stok awal setiap menu dan topping diisi 50 sebagai nilai awal sementara. Admin dapat mengubahnya melalui menu Kelola Stok.
- PIN awal admin wajib diganti sebelum aplikasi dipakai operasional.
- Fitur cetak menggunakan printer default Windows. Untuk printer thermal, atur ukuran kertas dan printer default dari Windows terlebih dahulu.
- Ini merupakan versi fondasi yang siap diuji dan dikembangkan. Lakukan uji coba sebelum digunakan untuk transaksi nyata.
# TUBES_UAS_PBO
NAMA : AHMAD SIDDIQ ALABSRI
NIM : 202512045
TEKNIK INFORMATIKA
