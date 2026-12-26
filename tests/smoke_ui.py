"""Uji asap headless Sosmed Scanner.

Jalankan dari folder aplikasi:
    xvfb-run -a <venv>/bin/python tests/smoke_ui.py

Membangun UI penuh (menangkap error tipe properti Kivy yang tidak
tertangkap py_compile — pelajaran crash v0.1.1), membuat baris
ditemukan/tidak ditemukan/tidak bisa dicek, dan menekan tombol
Salin Hasil dalam tiga keadaan: belum scan, scan berjalan, dan
scan selesai (clipboard harus berisi ringkasan yang benar).
"""
import os
import sys
import traceback

sys.path.insert(0, os.getcwd())
from kivy.config import Config

Config.set("graphics", "headless", "1")

try:
    import main as m
    from kivy.core.clipboard import Clipboard
    from scanner import (
        APP_VERSION,
        FOUND,
        NOT_FOUND,
        PLATFORMS,
        UNKNOWN,
        ScanResult,
    )

    # Versi + jumlah platform v0.1.6.
    assert APP_VERSION == "0.1.6", APP_VERSION
    assert len(PLATFORMS) == 25, len(PLATFORMS)
    for name in ("Vimeo", "Kaggle", "itch.io", "Spotify", "Patreon"):
        assert name in PLATFORMS, name
    print("PLATFORMS OK:", len(PLATFORMS))

    app = m.SosmedScannerApp()
    root = app.build()
    print("BUILD OK")

    # Baris hasil tiga keadaan.
    r1 = ScanResult(
        platform="GitHub", url="https://github.com/nuzuli",
        found=True, status=FOUND,
    )
    r2 = ScanResult(
        platform="GitLab", url="https://gitlab.com/nuzuli",
        found=False, status=NOT_FOUND,
    )
    r3 = ScanResult(
        platform="DEV", url="https://dev.to/nuzuli",
        found=False, status=UNKNOWN, detail="SSL error",
    )
    row1, row2, row3 = m.ResultRow(r1), m.ResultRow(r2), m.ResultRow(r3)
    assert "Tidak bisa dicek" in row3.text, row3.text
    print("ROWS OK:", row1.text, "|", row2.text, "|", row3.text)

    # Tombol Salin Hasil ada, gaya background benar (bukan tuple warna).
    assert app.copy_button.text == "Salin Hasil"
    assert app.copy_button.background_normal == ""
    assert app.copy_button.background_down == ""

    # 1) Belum scan: menolak jelas, clipboard tidak berubah.
    Clipboard.copy("penanda-awal")
    app.copy_button.dispatch("on_release")
    assert "Belum ada hasil" in app.status_label.text, app.status_label.text
    assert Clipboard.paste() == "penanda-awal", Clipboard.paste()
    print("COPY-BEFORE-SCAN OK:", app.status_label.text)

    # 2) Scan berjalan: menolak dengan pesan tunggu.
    app.last_username = "nuzuli"
    app.scan_running = True
    app.scan_finished = False
    app.copy_button.dispatch("on_release")
    assert "Tunggu pemindaian selesai" in app.status_label.text, (
        app.status_label.text
    )
    assert Clipboard.paste() == "penanda-awal", Clipboard.paste()
    print("COPY-WHILE-SCANNING OK:", app.status_label.text)

    # 3) Scan selesai: ringkasan tersalin persis.
    r4 = ScanResult(
        platform="itch.io", url="https://nuzuli.itch.io",
        found=True, status=FOUND,
    )
    for result in (r1, r2, r3, r4):
        app._add_result(result)
    app._finish_scan(checked=4, found=2, unknown=1)
    app.copy_button.dispatch("on_release")
    pasted = Clipboard.paste()
    assert "Hasil tersalin" in app.status_label.text, app.status_label.text
    assert "Username: nuzuli" in pasted, pasted
    assert "Ditemukan: 2 dari 4 platform" in pasted, pasted
    assert "- GitHub: https://github.com/nuzuli" in pasted, pasted
    assert "- itch.io: https://nuzuli.itch.io" in pasted, pasted
    assert "GitLab" not in pasted, pasted
    print("COPY-AFTER-SCAN OK:\n" + pasted)

    # Filter Hanya Ditemukan v0.1.6.
    assert len(app.results_layout.children) == 4
    app.filter_button.dispatch("on_release")
    assert app.only_found is True
    assert app.filter_button.text == "Filter: Hanya Ditemukan"
    assert len(app.results_layout.children) == 2, len(app.results_layout.children)
    app.filter_button.dispatch("on_release")
    assert app.only_found is False
    assert len(app.results_layout.children) == 4
    print("FILTER OK")

    print("SMOKE PASS")
except Exception:
    traceback.print_exc()
    print("SMOKE FAIL")
    sys.exit(1)

