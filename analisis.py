"""Inti pengolahan citra: hitung persentase kerusakan daun.

Dipisah dari tampilan (GUI) supaya bisa diuji tanpa PyQt5.

Cara kerja singkat:
  1. Haluskan gambar (Gaussian) lalu ubah ke HSV.
  2. Cari jaringan daun SEHAT = piksel hijau (hue, saturasi, dan kecerahan cukup).
  3. Tentukan WILAYAH DAUN = bentuk luar daun hijau yang ditutup dan diisi penuh,
     sehingga lubang dan bercak di dalam daun ikut terhitung sebagai bagian daun.
  4. KERUSAKAN = wilayah daun yang bukan hijau sehat. Dibagi dua:
       - lubang : latar terlihat tembus (putih/terang tanpa warna, atau gelap/hitam)
       - bercak : jaringan daun yang berubah warna (coklat, kuning, abu-abu)
  5. Persentase kerusakan = (lubang + bercak) / luas wilayah daun x 100.
"""

from dataclasses import dataclass

import cv2
import numpy as np

# Batas warna (skala OpenCV: H 0-179, S 0-255, V 0-255)
HIJAU_H = (32, 95)
HIJAU_S_MIN = 50
HIJAU_V_MIN = 45
# Piksel kerusakan dianggap "lubang" (latar tembus) jika sangat gelap atau putih tanpa warna
LUBANG_V_GELAP = 45
LUBANG_S_PUTIH, LUBANG_V_PUTIH = 40, 170


@dataclass
class Hasil:
    luas_daun: int          # piksel wilayah daun (termasuk bagian yang rusak)
    luas_lubang: int
    luas_bercak: int
    persen_lubang: float
    persen_bercak: float
    persen_kerusakan: float
    jumlah_lubang: int
    jumlah_bercak: int
    gambar_hasil: np.ndarray   # BGR, kontur kerusakan digambar di atas gambar ASLI
    mask_daun: np.ndarray
    mask_lubang: np.ndarray
    mask_bercak: np.ndarray

    @property
    def luas_rusak(self):
        return self.luas_lubang + self.luas_bercak


def baca_gambar(path):
    """Baca gambar; aman untuk path berisi spasi/huruf non-ASCII (cv2.imread sering gagal di Windows)."""
    data = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if img is None:
        raise ValueError("File bukan gambar yang valid atau tidak bisa dibaca.")
    return img


def _kernel(ukuran):
    ukuran = max(3, int(ukuran) | 1)  # harus ganjil
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ukuran, ukuran))


def _buang_komponen_kecil(mask, luas_min):
    n, label, stat, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    keluar = np.zeros_like(mask)
    for i in range(1, n):
        if stat[i, cv2.CC_STAT_AREA] >= luas_min:
            keluar[label == i] = 255
    return keluar


def analisis(img_bgr):
    if img_bgr is None or img_bgr.ndim != 3 or img_bgr.shape[2] != 3:
        raise ValueError("Gambar tidak valid.")
    tinggi, lebar = img_bgr.shape[:2]
    sisi = min(tinggi, lebar)

    halus = cv2.GaussianBlur(img_bgr, (0, 0), max(0.8, sisi / 800))
    hsv = cv2.cvtColor(halus, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    v_asli = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)[:, :, 2]   # kecerahan tanpa blur: lubang kecil tidak 'terhapus'
    sangat_gelap = v_asli < LUBANG_V_GELAP

    # 2. jaringan hijau sehat
    sehat = ((h >= HIJAU_H[0]) & (h <= HIJAU_H[1]) & (s >= HIJAU_S_MIN) & (v >= HIJAU_V_MIN) & ~sangat_gelap).astype(np.uint8) * 255
    sehat = cv2.morphologyEx(sehat, cv2.MORPH_OPEN, _kernel(sisi * 0.006))

    # 3. wilayah daun: tutup celah, isi penuh bentuk luar, ambil hanya objek besar (daun, bukan noda lain)
    tutup = cv2.morphologyEx(sehat, cv2.MORPH_CLOSE, _kernel(sisi * 0.015))
    kontur, _ = cv2.findContours(tutup, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    daun = np.zeros_like(sehat)
    terbesar = max((cv2.contourArea(c) for c in kontur), default=0)
    luas_min = max(tinggi * lebar * 0.02, terbesar * 0.25)   # abaikan noda/latar hijau kecil
    for c in kontur:
        if cv2.contourArea(c) >= luas_min:
            cv2.drawContours(daun, [c], -1, 255, cv2.FILLED)
    luas_daun = int(cv2.countNonZero(daun))
    if luas_daun == 0:
        raise ValueError("Daun hijau tidak ditemukan pada gambar. Gunakan foto dengan daun yang jelas.")

    # 4. kerusakan = wilayah daun yang bukan hijau sehat
    mentah = cv2.bitwise_and(daun, cv2.bitwise_not(sehat))
    dalam = cv2.erode(daun, _kernel(sisi * 0.008))          # jauhi tepi daun (piksel tepi sering bergradasi)

    # lubang gelap/hitam: boleh sangat kecil, jadi TIDAK dibuka morfologi; dibuang hanya yang < beberapa piksel
    gelap = (sangat_gelap & (mentah > 0) & (dalam > 0)).astype(np.uint8) * 255
    gelap = _buang_komponen_kecil(gelap, max(4, luas_daun * 0.00005))
    # lubang putih/terang tanpa warna (latar tembus): dibuka tipis agar garis tepi tidak ikut
    putih = ((s < LUBANG_S_PUTIH) & (v > LUBANG_V_PUTIH) & (mentah > 0)).astype(np.uint8) * 255
    putih = cv2.morphologyEx(putih, cv2.MORPH_OPEN, _kernel(sisi * 0.006))
    putih = _buang_komponen_kecil(putih, max(6, luas_daun * 0.0001))
    lubang = cv2.bitwise_or(gelap, putih)
    lubang = cv2.morphologyEx(lubang, cv2.MORPH_CLOSE, _kernel(sisi * 0.01))
    lubang = cv2.bitwise_and(lubang, mentah)

    # bercak: sisa area bukan-hijau di dalam daun (coklat, kuning, abu-abu)
    rusak = cv2.morphologyEx(mentah, cv2.MORPH_OPEN, _kernel(sisi * 0.006))   # buang garis tipis (tepi, tulang daun)
    bercak = cv2.bitwise_and(rusak, cv2.bitwise_not(lubang))
    bercak = _buang_komponen_kecil(bercak, max(8, luas_daun * 0.0003))

    luas_lubang = int(cv2.countNonZero(lubang))
    luas_bercak = int(cv2.countNonZero(bercak))
    pct = lambda x: x / luas_daun * 100

    # gambar hasil di atas gambar ASLI (gambar asli tidak dirusak)
    hasil = img_bgr.copy()
    tebal = max(1, int(sisi / 300))
    kl, _ = cv2.findContours(lubang, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    kb, _ = cv2.findContours(bercak, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    kd, _ = cv2.findContours(daun, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(hasil, kd, -1, (255, 160, 0), tebal)      # biru muda: batas daun
    cv2.drawContours(hasil, kb, -1, (0, 165, 255), tebal)      # oranye: bercak
    cv2.drawContours(hasil, kl, -1, (0, 0, 255), tebal)        # merah: lubang

    return Hasil(
        luas_daun=luas_daun, luas_lubang=luas_lubang, luas_bercak=luas_bercak,
        persen_lubang=pct(luas_lubang), persen_bercak=pct(luas_bercak),
        persen_kerusakan=min(100.0, pct(luas_lubang + luas_bercak)),
        jumlah_lubang=len(kl), jumlah_bercak=len(kb),
        gambar_hasil=hasil, mask_daun=daun, mask_lubang=lubang, mask_bercak=bercak,
    )


def ringkasan(r):
    return (f"Luas daun (perkiraan): {r.luas_daun:,} piksel\n"
            f"Lubang: {r.jumlah_lubang} area, {r.luas_lubang:,} piksel ({r.persen_lubang:.2f}%)\n"
            f"Bercak/perubahan warna: {r.jumlah_bercak} area, {r.luas_bercak:,} piksel ({r.persen_bercak:.2f}%)\n"
            f"Persentase kerusakan total: {r.persen_kerusakan:.2f}%")
