#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Open UBN Checker with an ADIF log and a UBN report already loaded.

Usage (from the ubn_checker directory):
    python test_files.py                      # uses sample_adif.adi and sample_ubn.txt
    python test_files.py LOG.adi REPORT.txt   # uses your own files
"""

import os
import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from app.controllers.main_window import MainWindow


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if len(sys.argv) >= 3:
        adif_file, ubn_file = sys.argv[1], sys.argv[2]
    else:
        adif_file = os.path.join(script_dir, "sample_adif.adi")
        ubn_file = os.path.join(script_dir, "sample_ubn.txt")

    for path in (adif_file, ubn_file):
        if not os.path.exists(path):
            print(f"File not found: {path}")
            sys.exit(1)

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()

    def load():
        window.load_adif_file(adif_file)
        window.load_ubn_file(ubn_file)

    QTimer.singleShot(300, load)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
