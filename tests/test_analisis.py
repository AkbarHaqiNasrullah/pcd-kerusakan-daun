"""Tes dengan gambar sintetis yang luas kerusakannya diketahui pasti."""
import unittest

import cv2
import numpy as np

from analisis import analisis

HIJAU = (50, 150, 40)    # BGR hijau daun
COKLAT = (40, 70, 120)   # BGR coklat bercak


def buat(latar=(235, 235, 235), lubang=(), bercak=(), ukuran=(500, 800)):
    """Daun elips + lubang (warna latar) + bercak (coklat). Mengembalikan gambar dan % kerusakan sebenarnya."""
    h, w = ukuran
    img = np.zeros((h, w, 3), np.uint8); img[:] = latar
    daun = np.zeros((h, w), np.uint8)
    cv2.ellipse(daun, (w // 2, h // 2), (w // 2 - 40, h // 2 - 40), 0, 0, 360, 255, -1)
    img[daun > 0] = HIJAU
    rusak = np.zeros((h, w), np.uint8)
    for (x, y, r) in bercak:
        cv2.circle(img, (x, y), r, COKLAT, -1); cv2.circle(rusak, (x, y), r, 255, -1)
    for (x, y, r) in lubang:
        cv2.circle(img, (x, y), r, latar, -1); cv2.circle(rusak, (x, y), r, 255, -1)
    benar = cv2.countNonZero(cv2.bitwise_and(rusak, daun)) / cv2.countNonZero(daun) * 100
    return img, benar


class TesAnalisis(unittest.TestCase):
    def cek(self, img, benar, toleransi=1.0):
        r = analisis(img)
        self.assertAlmostEqual(r.persen_kerusakan, benar, delta=toleransi,
                               msg=f"hasil {r.persen_kerusakan:.2f}% vs sebenarnya {benar:.2f}%")
        return r

    def test_daun_sehat_nol_persen(self):
        img, benar = buat()
        r = self.cek(img, benar)
        self.assertLess(r.persen_kerusakan, 0.2)

    def test_lubang_latar_putih(self):
        img, benar = buat(lubang=[(300, 250, 30), (500, 200, 20), (450, 330, 25)])
        r = self.cek(img, benar)
        self.assertEqual(r.jumlah_lubang, 3)
        self.assertGreater(r.persen_lubang, r.persen_bercak)

    def test_bercak_coklat(self):
        img, benar = buat(bercak=[(300, 250, 35), (520, 300, 28)])
        r = self.cek(img, benar)
        self.assertEqual(r.jumlah_bercak, 2)
        self.assertGreater(r.persen_bercak, r.persen_lubang)

    def test_lubang_dan_bercak_campur(self):
        img, benar = buat(lubang=[(280, 220, 25)], bercak=[(480, 280, 35), (380, 330, 20)])
        self.cek(img, benar)

    def test_latar_gelap(self):
        img, benar = buat(latar=(15, 15, 15), lubang=[(300, 250, 30), (500, 250, 22)])
        self.cek(img, benar)

    def test_hasil_tidak_merusak_gambar_asli(self):
        img, _ = buat(lubang=[(300, 250, 30)])
        salin = img.copy()
        analisis(img)
        self.assertTrue(np.array_equal(img, salin))

    def test_luas_daun_masuk_akal(self):
        img, _ = buat()
        r = analisis(img)
        asli = np.pi * (400 - 40) * (250 - 40)
        self.assertAlmostEqual(r.luas_daun, asli, delta=asli * 0.03)

    def test_tanpa_daun_menolak(self):
        img = np.full((300, 300, 3), 230, np.uint8)
        with self.assertRaises(ValueError):
            analisis(img)

    def test_gambar_tidak_valid(self):
        with self.assertRaises(ValueError):
            analisis(None)
        with self.assertRaises(ValueError):
            analisis(np.zeros((10, 10), np.uint8))

    def test_ukuran_bebas(self):
        img, benar = buat(lubang=[(150, 120, 18)], ukuran=(250, 401))   # lebar ganjil
        self.cek(img, benar, toleransi=1.5)


if __name__ == "__main__":
    unittest.main()
