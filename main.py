"""Sosmed Scanner — aplikasi Android (Kivy).

Antarmuka sederhana berbahasa Indonesia: ketik username, ketuk "Pindai",
lalu hasil dari 20 platform muncul satu per satu. Pemindaian berjalan di
thread latar supaya UI tidak pernah membeku; baris hasil yang ditemukan
bisa diketuk untuk membuka profilnya di browser.
"""

import threading
import webbrowser

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from scanner import InvalidUsernameError, PLATFORMS, ScanResult, scan_username


class ResultRow(Button):
    """Satu baris hasil; bisa diketuk kalau profilnya ditemukan."""

    def __init__(self, result: ScanResult, **kwargs):
        super().__init__(**kwargs)
        self.result = result
        if result.found:
            self.text = f"✓  {result.platform} — Ditemukan"
        else:
            self.text = f"✗  {result.platform} — Tidak ditemukan"
        self.size_hint_y = None
        self.height = "48dp"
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


class SosmedScannerApp(App):
    title = "Sosmed Scanner"

    def build(self):
        root = BoxLayout(orientation="vertical", padding=16, spacing=10)

        root.add_widget(
            Label(
                text="Sosmed Scanner",
                font_size="24sp",
                bold=True,
                size_hint_y=None,
                height="40dp",
            )
        )
        root.add_widget(
            Label(
                text=f"Cek username di {len(PLATFORMS)} platform",
                size_hint_y=None,
                height="24dp",
            )
        )

        self.username_input = TextInput(
            hint_text="Masukkan username",
            multiline=False,
            size_hint_y=None,
            height="48dp",
        )
        root.add_widget(self.username_input)

        self.scan_button = Button(
            text="Pindai",
            size_hint_y=None,
            height="52dp",
        )
        self.scan_button.bind(on_release=self._start_scan)
        root.add_widget(self.scan_button)

        self.status_label = Label(
            text="",
            size_hint_y=None,
            height="28dp",
        )
        root.add_widget(self.status_label)

        # Daftar hasil yang bisa digulir.
        self.results_layout = BoxLayout(
            orientation="vertical",
            spacing=6,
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
            self.status_label.text = "Isi dulu usernamenya ya 🙂"
            return
        self.results_layout.clear_widgets()
        self.scan_button.disabled = True
        self.status_label.text = "Memindai…"
        # Jaringan berjalan di thread latar — UI tetap responsif.
        thread = threading.Thread(
            target=self._scan_worker, args=(username,), daemon=True
        )
        thread.start()

    def _scan_worker(self, username: str):
        checked = 0
        found = 0
        try:
            for result in scan_username(username):
                checked += 1
                if result.found:
                    found += 1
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
            lambda _dt, c=checked, f=found: self._finish_scan(c, f), 0
        )

    # --- Pembaruan UI (selalu di thread utama) --------------------------

    def _add_result(self, result: ScanResult):
        self.results_layout.add_widget(ResultRow(result))

    def _update_progress(self, checked: int, found: int):
        self.status_label.text = (
            f"Memindai… {checked}/{len(PLATFORMS)} platform, "
            f"{found} ditemukan"
        )

    def _finish_scan(self, checked: int, found: int):
        self.status_label.text = (
            f"Selesai: {found} dari {checked} platform ditemukan."
        )
        self.scan_button.disabled = False

    def _show_invalid_username(self):
        self.status_label.text = (
            "Username tidak valid — pakai huruf, angka, titik, "
            "garis bawah, atau tanda hubung."
        )
        self.scan_button.disabled = False

    def _show_scan_error(self):
        self.status_label.text = (
            "Ups, pemindaian gagal. Cek koneksi internet lalu coba lagi."
        )
        self.scan_button.disabled = False


if __name__ == "__main__":
    SosmedScannerApp().run()
