"""Jalankan analisis tanpa GUI:  python cli.py contoh/daun3.jpg -o hasil.png"""
import argparse

import cv2

from analisis import analisis, baca_gambar, ringkasan


def main():
    p = argparse.ArgumentParser(description="Hitung persentase kerusakan daun dari sebuah foto.")
    p.add_argument("gambar", nargs="+", help="path foto daun (boleh lebih dari satu)")
    p.add_argument("-o", "--output", help="simpan gambar hasil (hanya untuk satu gambar)")
    a = p.parse_args()
    for path in a.gambar:
        try:
            r = analisis(baca_gambar(path))
        except ValueError as e:
            print(f"{path}: GAGAL - {e}")
            continue
        print(f"== {path}\n{ringkasan(r)}\n")
        if a.output and len(a.gambar) == 1:
            ok, buf = cv2.imencode(".png", r.gambar_hasil)
            if ok:
                buf.tofile(a.output)
                print(f"Gambar hasil disimpan: {a.output}")


if __name__ == "__main__":
    main()
