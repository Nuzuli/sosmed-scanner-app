# Sosmed Scanner — Aplikasi Android

Versi aplikasi Android dari **Sosmed Scanner** (v0.1.5): ketik satu
username, lalu aplikasi memeriksa apakah username itu dipakai di
**25 platform** (GitHub, GitLab, Reddit, Medium, DEV, PyPI, YouTube,
Mastodon, Tumblr, Flickr, SoundCloud, Dribbble, Linktree, Gravatar,
Codeberg, SourceHut, Keybase, Chess.com, Docker Hub, Hugging Face,
Vimeo, Kaggle, itch.io, Spotify, dan Patreon).

Hasil yang ditemukan bisa diketuk untuk membuka halaman profilnya di
browser, dan tombol **Salin Hasil** menyalin ringkasan teks hasil scan
(username, jumlah ditemukan, daftar platform + URL) setelah pemindaian
selesai. Mesin pemindainya sama dengan versi terminal
([sosmed-scanner](https://github.com/Nuzuli/sosmed-scanner)) dan hanya
memakai pustaka standar Python, jadi aplikasinya ringan.

## Isi proyek

| File | Isi |
| --- | --- |
| `main.py` | Antarmuka aplikasi (Kivy, bahasa Indonesia). Pemindaian berjalan di thread latar supaya layar tidak membeku. |
| `scanner.py` | Mesin pemindai: daftar 25 platform + logika cek username (HTTP 200 = ditemukan, 404 = tidak ditemukan). |
| `buildozer.spec` | Pengaturan Buildozer untuk membungkus aplikasi jadi APK (nama paket `org.nuzuli.sosmedscanner`, versi 0.1.5, izin Internet). |
| `.github/workflows/build-apk.yml` | Workflow GitHub Actions yang membangun APK secara otomatis dan menyediakannya sebagai artifact. |

## Langkah selanjutnya

1. **Buat repo GitHub baru** bernama `sosmed-scanner-app` (di akun
   [Nuzuli](https://github.com/Nuzuli)).
2. **Upload semua file proyek ini** ke repo itu, termasuk folder
   `.github/workflows/` — pertahankan struktur foldernya persis seperti
   di sini.
3. **Jalankan workflow-nya:** buka repo → tab **Actions** → pilih
   **Build APK** → tombol **Run workflow**. (Workflow juga jalan otomatis
   setiap ada push ke branch `main`.) Proses build pertama bisa memakan
   waktu cukup lama karena Android SDK/NDK diunduh dulu.
4. **Unduh APK-nya:** setelah workflow selesai hijau, buka run tersebut →
   di bagian **Artifacts** unduh `sosmed-scanner-apk` → di dalamnya ada
   file `.apk`.
5. **Pasang di HP:** pindahkan file APK ke HP, buka file-nya, lalu
   pasang. Kalau Play Protect memblokir, ketuk **Detail selengkapnya** →
   **Tetap install** (pola yang sama seperti saat memasang Termux).

Catatan: APK hasil workflow adalah build *debug* — cocok untuk dipakai
sendiri dan dibagikan sebagai file. Untuk rilis resmi ke Play Store perlu
build *release* yang ditandatangani, itu langkah terpisah.
