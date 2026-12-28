[app]

# Nama aplikasi yang tampil di HP
title = Sosmed Scanner

# Nama paket (unik, huruf kecil, tanpa spasi)
package.name = sosmedscanner

# Domain paket (kebalikan nama pemilik)
package.domain = org.nuzuli

# Folder sumber kode (folder ini sendiri)
source.dir = .

# Ekstensi file yang ikut dibundel
source.include_exts = py,png,jpg,kv,atlas

# File yang dikecualikan dari bundel
source.exclude_dirs = tests, .git, .github, venv, .venv

# Versi aplikasi (0.1.6 = filter Hanya Ditemukan; 0.1.5 = 25 platform + tombol Salin Hasil;
# 0.1.2 = perbaikan crash v0.1.1: background_down diisi tuple warna
# padahal hanya menerima str — lihat main.py)
version = 0.1.7

# Ikon aplikasi (baru di v0.1.1: kaca pembesar + siluet pengguna,
# latar teal gelap — menggantikan ikon bawaan Kivy)
icon.filename = icon.png

# Kebutuhan Python — mesin pemindai hanya memakai pustaka standar,
# jadi cukup python3 + kivy.
requirements = python3,kivy,certifi

# Orientasi layar: tegak (portrait)
orientation = portrait

# Mode layar penuh: tidak
fullscreen = 0

# --- Pengaturan Android ---
# PENTING: semua token android.* WAJIB di seksi [app] ini.
# Buildozer hanya membaca token dari seksi 'app' (terverifikasi dari
# kode sumber buildozer 1.6.0: getdefault('app', 'android.xxx')).
# Di seksi terpisah [app:android] token-token ini DIABAIKAN total:
# accept_sdk_license jadi False (sdkmanager berhenti di prompt lisensi
# saat build di GitHub Actions — penyebab run #2 gagal, 6 Des 2026) dan
# izin INTERNET tidak terbaca.

# Izin Android yang diminta aplikasi
android.permissions = INTERNET,ACCESS_NETWORK_STATE

# API level
android.api = 36
android.minapi = 26
android.ndk_api = 26
android.ndk = 29

# Terima lisensi SDK secara otomatis (perlu untuk build di GitHub Actions)
android.accept_sdk_license = True

# Jangan perbarui SDK saat build. Buildozer 1.6.0 selalu mengejar
# build-tools versi TERBARU dari daftar sdkmanager — saat ini
# 38.0.0rc1, versi uji coba yang tidak bisa dipasang dari kanal
# stabil, jadi build mati di "Aidl not found" (run #6, issue #1).
# SDK disiapkan duluan oleh workflow dengan build-tools stabil,
# token ini mencegah Buildozer menimpanya dengan versi uji coba.
android.skip_update = True

# python-for-android cabang develop: syarat Play Store / 16 KB
# (butuh Python 3.14 di workflow) + NDK 29 di atas (r28+ alignment
# 16 KB bawaan). Dulu v2024.01.21 menghasilkan library 4 KB.
p4a.branch = develop

# Resep lokal (libthorvg tanpa loader png, lihat p4a-recipes/)
p4a.local_recipes = ./p4a-recipes

# Arsitektur target: DUA-DUANYA. Pelajaran dari uji install
# 2026-12-06: Galaxy A02s ber-SoC 64-bit tetapi firmware Android-nya
# 32-bit, jadi APK arm64-v8a murni ditolak ("aplikasi tidak
# kompatibel"). armeabi-v7a wajib ada untuk HP kelas ini, arm64-v8a
# untuk HP 64-bit murni (mis. Pixel 7+).
android.archs = arm64-v8a, armeabi-v7a

[buildozer]

# Tingkat log: 2 = detail (membantu saat build bermasalah)
log_level = 2

warn_on_root = 1
