"""Sosmed Scanner — aplikasi Android (Kivy).

Antarmuka berbahasa Indonesia: ketik username, ketuk "Pindai", lalu
hasil dari 25 platform muncul satu per satu. Pemindaian berjalan di
thread latar supaya UI tidak pernah membeku; baris hijau yang ditemukan
bisa diketuk untuk membuka profilnya di browser. Setelah pemindaian
selesai, tombol "Salin Hasil" menyalin ringkasan teksnya.

v0.1.1 (tampilan): warna merek + baris hasil berkode warna, tanpa
simbol ✓/✗ — font bawaan HP kelas bawah tidak punya glyph itu dan
menampilkannya sebagai kotak kosong (terlihat di screenshot A02s,
6 Des 2026). Semua teks UI juga bebas emoji untuk alasan yang sama.

v0.1.2 (perbaikan crash): JANGAN PERNAH mengisi background_down
dengan tuple warna — properti itu StringProperty (jalur gambar),
jadi v0.1.1 mati total saat dibuka di HP ("ValueError:
Button.background_down accept only str", terbukti lewat uji asap
headless Kivy 2.3.2, 7 Des 2026). background_down diisi "" saja;
warna keadaan ditekan tidak dipakai.

v0.1.6: tombol filter "Hanya Ditemukan" — menyembunyikan baris
tidak ditemukan/tidak bisa dicek supaya profil yang ketemu gampang
dilihat; ketuk lagi untuk menampilkan semua. Filter juga berlaku
untuk baris yang masuk selama pemindaian berjalan.

v0.1.5: platform 20 -> 25 (Vimeo, Kaggle, itch.io, Spotify, Patreon —
hanya yang lolos uji live 200 untuk username ada / 404 untuk username
acak) + tombol "Salin Hasil" yang menyalin ringkasan teks hasil scan
ke clipboard. Sebelum scan selesai tombol itu menolak dengan pesan
jelas, tidak menyalin teks kosong.

v0.1.4 (ikon baru): ikon aplikasi diperbarui.

v0.1.3 (perbaikan koneksi): mesin sekarang memakai bundel CA dari
certifi — tanpa itu semua HTTPS gagal verifikasi sertifikat di
Android dan semua platform tampil "Tidak ditemukan" (bug sejak
v0.1.0). Baris hasil kini tiga keadaan: ditemukan / tidak ditemukan /
tidak bisa dicek, supaya kegagalan jaringan tidak lagi menyamar
sebagai "tidak ditemukan".
"""

import threading
import webbrowser

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from scanner import (
    NOT_FOUND,
    UNKNOWN,
    InvalidUsernameError,
    PLATFORMS,
    ScanResult,
    scan_username,
)

# --- Palet warna (angka 0-1, format Kivy) ------------------------------
TEAL = (0.0, 0.55, 0.50, 1)        # tombol Pindai
SLATE = (0.25, 0.27, 0.30, 1)      # tombol Salin Hasil
GREEN = (0.13, 0.47, 0.24, 1)      # baris "Ditemukan"
ROW_GREY = (0.17, 0.17, 0.19, 1)   # baris "Tidak ditemukan"
ROW_WARN = (0.48, 0.34, 0.10, 1)   # baris "Tidak bisa dicek"
TEXT_WHITE = (1, 1, 1, 1)
TEXT_DIM = (0.72, 0.72, 0.76, 1)


class ResultRow(Button):
    """Satu baris hasil; bisa diketuk kalau profilnya ditemukan."""

    def __init__(self, result: ScanResult, **kwargs):
        super().__init__(**kwargs)
        self.result = result
        # background_normal="" mematikan tekstur abu bawaan Kivy
        # supaya warna background_color tampil murni. background_down
        # juga "" — properti itu hanya menerima str (lihat catatan
        # v0.1.2 di docstring atas); JANGAN diisi tuple warna.
        self.background_normal = ""
        self.background_down = ""
        if result.status == UNKNOWN:
            # JANGAN menyamar sebagai "Tidak ditemukan": pemeriksaannya
            # yang gagal (jaringan/sertifikat/server), profilnya bisa
            # saja ada. v0.1.0-v0.1.2 menelan status ini jadi "Tidak
            # ditemukan" sehingga bug sertifikat tak terlihat.
            self.text = f"{result.platform} — Tidak bisa dicek"
            self.background_color = ROW_WARN
            self.color = TEXT_WHITE
        elif result.found:
            self.text = f"{result.platform} — DITEMUKAN, ketuk untuk buka"
            self.background_color = GREEN
            self.color = TEXT_WHITE
        else:
            self.text = f"{result.platform} — Tidak ditemukan"
            self.background_color = ROW_GREY
            self.color = TEXT_DIM
        self.font_size = "16sp"
        self.size_hint_y = None
        self.height = "52dp"
        self.halign = "left"
        self.valign = "middle"
        # Beri ruang teks dari tepi kiri tombol.
        self.text_size = (self.width, None)
        self.bind(width=self._update_text_size)
        if result.found:
            self.bind(on_release=self._open_profile)

    def _update_text_size(self, _instance, width):
        self.text_size = (width - 24, None)

    def _open_profile(self, _instance):
        webbrowser.open(self.result.url)


def format_summary(username, results):
    """Ringkasan teks hasil scan untuk disalin/dibagikan."""
    found = [r for r in results if r.found]
    lines = [
        "Hasil Sosmed Scanner",
        f"Username: {username}",
        f"Ditemukan: {len(found)} dari {len(results)} platform",
    ]
    if found:
        lines.extend(f"- {r.platform}: {r.url}" for r in found)
    else:
        lines.append("Tidak ada profil yang ditemukan.")
    return "\n".join(lines)


class SosmedScannerApp(App):
    title = "Sosmed Scanner"

    def build(self):
        # Keadaan hasil scan terakhir untuk tombol Salin Hasil.
        # Nama atribut sengaja bukan x/y/pos/size (milik Kivy).
        self.last_username = ""
        self.last_results = []
        self.scan_running = False
        self.scan_finished = False
        self.only_found = False
        root = BoxLayout(orientation="vertical", padding=16, spacing=10)

        root.add_widget(
            Label(
                text="Sosmed Scanner",
                font_size="26sp",
                bold=True,
                color=TEXT_WHITE,
                size_hint_y=None,
                height="42dp",
            )
        )
        root.add_widget(
            Label(
                text=f"Cek username di {len(PLATFORMS)} platform",
                font_size="15sp",
                color=TEXT_DIM,
                size_hint_y=None,
                height="24dp",
            )
        )

        self.username_input = TextInput(
            hint_text="Masukkan username",
            multiline=False,
            font_size="18sp",
            size_hint_y=None,
            height="52dp",
        )
        root.add_widget(self.username_input)

        button_row = BoxLayout(
            orientation="horizontal",
            spacing=10,
            size_hint_y=None,
            height="56dp",
        )
        self.scan_button = Button(
            text="Pindai",
            font_size="19sp",
            bold=True,
            color=TEXT_WHITE,
            background_normal="",
            background_color=TEAL,
            background_down="",
        )
        self.scan_button.bind(on_release=self._start_scan)
        button_row.add_widget(self.scan_button)

        self.copy_button = Button(
            text="Salin Hasil",
            font_size="17sp",
            bold=True,
            color=TEXT_WHITE,
            background_normal="",
            background_color=SLATE,
            background_down="",
        )
        self.copy_button.bind(on_release=self._copy_results)
        button_row.add_widget(self.copy_button)
        root.add_widget(button_row)

        self.filter_button = Button(
            text="Filter: Semua",
            font_size="16sp",
            bold=True,
            color=TEXT_WHITE,
            background_normal="",
            background_color=SLATE,
            background_down="",
        )
        self.filter_button.bind(on_release=self._toggle_filter)
        self.filter_button.size_hint_y = None
        self.filter_button.height = "48dp"
        root.add_widget(self.filter_button)

        self.status_label = Label(
            text="",
            font_size="15sp",
            color=TEXT_WHITE,
            halign="center",
            valign="middle",
            size_hint_y=None,
            height="38dp",
        )
        # Bungkus teks status mengikuti lebar layar — pesan panjang
        # (mis. ada platform tidak bisa dicek) tidak terpotong tepi.
        self.status_label.bind(
            width=lambda _i, w: setattr(
                self.status_label, "text_size", (w - 8, None)
            )
        )
        root.add_widget(self.status_label)

        root.add_widget(
            Label(
                text="Baris hijau = profil ketemu, ketuk untuk membukanya.",
                font_size="13sp",
                color=TEXT_DIM,
                size_hint_y=None,
                height="20dp",
            )
        )

        # Daftar hasil yang bisa digulir.
        self.results_layout = BoxLayout(
            orientation="vertical",
            spacing=8,
            size_hint_y=None,
        )
        self.results_layout.bind(
            minimum_height=self.results_layout.setter("height")
        )
        scroll = ScrollView()
        scroll.add_widget(self.results_layout)
        root.add_widget(scroll)

        return root

    # --- Pemindaian -----------------------------------------------------

    def _start_scan(self, _instance):
        username = self.username_input.text.strip()
        if not username:
            self.status_label.text = "Isi dulu usernamenya ya"
            return
        self.results_layout.clear_widgets()
        self.last_username = username
        self.last_results = []
        self.scan_running = True
        self.scan_finished = False
        self.scan_button.disabled = True
        self.status_label.text = "Memindai..."
        # Jaringan berjalan di thread latar — UI tetap responsif.
        thread = threading.Thread(
            target=self._scan_worker, args=(username,), daemon=True
        )
        thread.start()

    def _scan_worker(self, username: str):
        checked = 0
        found = 0
        unknown = 0
        try:
            for result in scan_username(username):
                checked += 1
                if result.found:
                    found += 1
                elif result.status == UNKNOWN:
                    unknown += 1
                # Semua pembaruan UI dijadwalkan ke thread utama Kivy.
                Clock.schedule_once(
                    lambda _dt, r=result: self._add_result(r), 0
                )
                Clock.schedule_once(
                    lambda _dt, c=checked, f=found: self._update_progress(c, f),
                    0,
                )
        except InvalidUsernameError:
            Clock.schedule_once(
                lambda _dt: self._show_invalid_username(), 0
            )
            return
        except Exception:  # noqa: BLE001 — tampilkan pesan ramah apa pun errornya
            Clock.schedule_once(lambda _dt: self._show_scan_error(), 0)
            return
        Clock.schedule_once(
            lambda _dt, c=checked, f=found, u=unknown: self._finish_scan(c, f, u),
            0,
        )

    # --- Pembaruan UI (selalu di thread utama) --------------------------

    def _add_result(self, result: ScanResult):
        self.last_results.append(result)
        if not self.only_found or result.found:
            self.results_layout.add_widget(ResultRow(result))

    def _toggle_filter(self, _instance):
        self.only_found = not self.only_found
        self.filter_button.text = (
            "Filter: Hanya Ditemukan" if self.only_found
            else "Filter: Semua"
        )
        self.results_layout.clear_widgets()
        for result in self.last_results:
            if not self.only_found or result.found:
                self.results_layout.add_widget(ResultRow(result))
        if self.only_found and self.last_results:
            found = sum(1 for r in self.last_results if r.found)
            self.status_label.text = (
                f"Menampilkan {found} profil yang ditemukan."
            )

    def _copy_results(self, _instance):
        if self.scan_running:
            self.status_label.text = (
                "Tunggu pemindaian selesai dulu ya, "
                "baru salin hasilnya."
            )
            return
        if not self.scan_finished or not self.last_results:
            self.status_label.text = (
                "Belum ada hasil untuk disalin — pindai dulu ya."
            )
            return
        try:
            Clipboard.copy(
                format_summary(self.last_username, self.last_results)
            )
        except Exception:  # noqa: BLE001 — clipboard bisa gagal di sebagian HP
            self.status_label.text = (
                "Ups, gagal menyalin. Coba ketuk Salin Hasil lagi ya."
            )
            return
        self.status_label.text = "Hasil tersalin. Tempel di mana saja ya."

    def _update_progress(self, checked: int, found: int):
        self.status_label.text = (
            f"Memindai... {checked}/{len(PLATFORMS)} platform, "
            f"{found} ditemukan"
        )

    def _finish_scan(self, checked: int, found: int, unknown: int = 0):
        self.scan_running = False
        self.scan_finished = True
        if unknown:
            self.status_label.text = (
                f"Selesai: {found} ditemukan, {unknown} tidak bisa "
                "dicek — coba lagi ya."
            )
        else:
            self.status_label.text = (
                f"Selesai: {found} dari {checked} platform ditemukan."
            )
        self.scan_button.disabled = False

    def _show_invalid_username(self):
        self.scan_running = False
        self.scan_finished = False
        self.status_label.text = (
            "Username tidak valid — pakai huruf, angka, titik, "
            "garis bawah, atau tanda hubung."
        )
        self.scan_button.disabled = False

    def _show_scan_error(self):
        self.scan_running = False
        self.scan_finished = False
        self.status_label.text = (
            "Ups, pemindaian gagal. Cek koneksi internet lalu coba lagi."
        )
        self.scan_button.disabled = False


if __name__ == "__main__":
    SosmedScannerApp().run()
