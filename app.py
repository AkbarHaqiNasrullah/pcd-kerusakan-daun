"""Aplikasi desktop (PyQt5): identifikasi kerusakan daun.

Jalankan:  python app.py
Logika perhitungan ada di analisis.py (bisa dites tanpa GUI).
"""
import sys

import cv2
import numpy as np
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel, QMessageBox,
                             QPushButton, QVBoxLayout, QWidget)

from analisis import analisis, baca_gambar, ringkasan

TAMPIL_MAKS = (800, 520)  # lebar, tinggi maksimum gambar di jendela


class LeafDiseaseIdentifier(QWidget):
    def __init__(self):
        super().__init__()
        self.gambar_asli = None
        self.hasil = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle("Identifikasi Kerusakan Daun")

        self.imageLabel = QLabel("Belum ada gambar. Klik 'Buka Gambar'.")
        self.imageLabel.setAlignment(Qt.AlignCenter)
        self.imageLabel.setMinimumSize(*TAMPIL_MAKS)
        self.resultLabel = QLabel()
        self.resultLabel.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.legendLabel = QLabel("Garis merah = lubang | oranye = bercak/perubahan warna | biru muda = batas daun")

        self.loadButton = QPushButton("Buka Gambar")
        self.loadButton.clicked.connect(self.loadImage)
        self.analyzeButton = QPushButton("Analisis Citra Gambar")
        self.analyzeButton.clicked.connect(self.analyzeImage)
        self.analyzeButton.setEnabled(False)
        self.saveButton = QPushButton("Simpan Hasil")
        self.saveButton.clicked.connect(self.saveResult)
        self.saveButton.setEnabled(False)

        layout = QVBoxLayout()
        layout.addWidget(self.imageLabel)
        layout.addWidget(self.legendLabel)
        layout.addWidget(self.resultLabel)
        tombol = QHBoxLayout()
        for b in (self.loadButton, self.analyzeButton, self.saveButton):
            tombol.addWidget(b)
        layout.addLayout(tombol)
        self.setLayout(layout)

    def loadImage(self):
        nama, _ = QFileDialog.getOpenFileName(self, "Buka Gambar Daun", "", "Gambar (*.png *.jpg *.jpeg *.bmp);;Semua File (*)")
        if not nama:
            return
        try:
            self.gambar_asli = baca_gambar(nama)
        except ValueError as e:
            QMessageBox.warning(self, "Gagal membuka gambar", str(e))
            return
        self.hasil = None
        self.resultLabel.setText("")
        self.displayImage(self.gambar_asli)
        self.analyzeButton.setEnabled(True)
        self.saveButton.setEnabled(False)

    def displayImage(self, bgr):
        rgb = np.ascontiguousarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        h, w = rgb.shape[:2]
        qimg = QImage(rgb.data, w, h, 3 * w, QImage.Format_RGB888).copy()   # bytesPerLine benar; salinan aman
        pix = QPixmap.fromImage(qimg).scaled(*TAMPIL_MAKS, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.imageLabel.setPixmap(pix)

    def analyzeImage(self):
        if self.gambar_asli is None:
            return
        try:
            self.hasil = analisis(self.gambar_asli)
        except ValueError as e:
            QMessageBox.warning(self, "Analisis gagal", str(e))
            return
        self.resultLabel.setText(ringkasan(self.hasil))
        self.displayImage(self.hasil.gambar_hasil)
        self.saveButton.setEnabled(True)

    def saveResult(self):
        if self.hasil is None:
            return
        nama, _ = QFileDialog.getSaveFileName(self, "Simpan Hasil", "hasil.png", "PNG (*.png)")
        if nama:
            ok, buf = cv2.imencode(".png", self.hasil.gambar_hasil)
            if ok:
                buf.tofile(nama)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ex = LeafDiseaseIdentifier()
    ex.show()
    sys.exit(app.exec_())
