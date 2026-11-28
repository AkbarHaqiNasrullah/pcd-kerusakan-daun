# Identifikasi Kerusakan Daun (Pengolahan Citra Digital)

Tugas mata kuliah **Pengolahan Citra Digital**. Aplikasi desktop (Python, OpenCV, PyQt5) yang menghitung
**persentase kerusakan daun** dari sebuah foto: luas lubang dan bercak dibandingkan dengan luas daun.

![Hasil pada foto contoh](docs/hasil-contoh.jpg)

Garis **merah** = lubang (latar terlihat tembus), **oranye** = bercak / perubahan warna (coklat, kuning, abu-abu),
**biru muda** = batas daun yang dihitung.

## Cara kerja
1. Gambar dihaluskan (Gaussian), lalu diubah ke ruang warna **HSV**.
2. **Daun sehat** = piksel hijau (hue, saturasi, dan kecerahan cukup).
3. **Wilayah daun** = bentuk luar daun hijau yang ditutup (*closing*) dan diisi penuh, sehingga lubang dan bercak di dalam daun ikut terhitung.
4. **Kerusakan** = wilayah daun yang bukan hijau sehat, dibagi menjadi *lubang* (gelap/hitam atau putih tanpa warna) dan *bercak*.
5. `Persentase kerusakan = (luas lubang + luas bercak) / luas wilayah daun x 100`.

Perhitungan ada di `analisis.py` (tanpa GUI, bisa dites); `app.py` hanya tampilannya.

## Perbaikan dari versi awal (`PAS-PCD.py`)
- Gambar asli tidak lagi diubah menjadi "hanya hijau" saat dibuka; hasil digambar di atas **gambar asli**.
- Bercak coklat/kuning kini terhitung, dan lubang kecil tidak lagi hilang oleh blur/median 5x5.
- Latar tanah atau latar gelap tidak lagi dianggap daun (batas hijau lebih ketat, hanya objek daun terbesar yang diambil).
- Luas daun dan persentase dihitung dari wilayah daun yang utuh, bukan dari kontur hijau saja.
- Gambar tidak lagi tertarik/terdistorsi (rasio dipertahankan) dan tidak error pada lebar gambar tertentu (`bytesPerLine`).
- File gambar dengan path spasi/non-ASCII bisa dibuka; file bukan gambar atau foto tanpa daun menampilkan pesan, bukan crash.
- Tombol **Simpan Hasil** dan mode baris perintah (`cli.py`).

## Cara menjalankan
Syarat: Python 3.9+.

```bash
python -m venv venv
venv\Scripts\activate            # Windows
source venv/bin/activate         # macOS / Linux
pip install -r requirements.txt

python app.py                    # aplikasi dengan tampilan
python cli.py contoh/daun3.jpg   # tanpa tampilan (cetak hasil di terminal)
```

Folder `venv`/`FlaskEnv` tidak ikut di-upload (lihat `.gitignore`); buat ulang dari `requirements.txt`.

## Hasil pada foto contoh (`contoh/`)
| Foto | Lubang | Bercak | Total |
|---|---|---|---|
| `daun3.jpg` | 0.49% (11) | 1.86% (6) | **2.36%** |
| `daun4.jpg` | 0.13% (1) | 8.23% (6) | **8.36%** |
| `daun5.jpg` | 1.37% (9) | 7.15% (9) | **8.52%** |
| `daun.jpg` | 0.01% (1) | 0.07% (1) | **0.08%** |
| `daun1.jpg` | 7.51% (12) | 0.12% (2) | **7.63%** |

(angka dalam kurung = jumlah area terdeteksi)

## Tes
```bash
python -m unittest discover -s tests -t .
```
Tes memakai gambar sintetis (daun elips dengan lubang/bercak yang luasnya diketahui pasti) dan memeriksa galat < 1 poin persen,
latar terang/gelap, gambar tidak valid, dan gambar asli tidak berubah.

## Keterbatasan
- Foto harus berisi daun **hijau** yang jelas; daun yang sudah menguning seluruhnya tidak terdeteksi.
- Bagian daun yang **hilang di tepi** (digigit ulat sampai ke pinggir) tidak terhitung, karena bentuk daun utuhnya tidak diketahui.
- Batas warna (`analisis.py`, bagian atas) disetel untuk foto contoh; pencahayaan yang sangat berbeda mungkin perlu penyesuaian.
- Memisahkan "lubang" dan "bercak" memakai warna, jadi bercak yang sangat gelap bisa terhitung sebagai lubang. Persentase **total** tidak terpengaruh.
- Hasil belum dibandingkan dengan pengukuran manual pada foto asli (belum ada data acuan); tes hanya pada gambar sintetis.
