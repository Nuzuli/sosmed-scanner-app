"""Mesin pemindai Sosmed Scanner — versi aplikasi Android.

Logika diadaptasi setia dari repo sosmed-scanner (paket sosmed_scanner):
pola validasi username dan cara mendeteksi ditemukan/tidak (HTTP 200 =
ditemukan, 404 = tidak ditemukan) sama persis. Hanya memakai pustaka
standar (urllib) supaya build mobile tetap ringan.

v0.1.6: tanpa perubahan mesin (fitur filter ada di UI main.py).
v0.1.5: daftar platform 20 -> 25. Lima tambahan (Vimeo, Kaggle,
itch.io, Spotify, Patreon) diuji live 17 Des 2026: username yang
pasti ada memberi 200 dan username acak memberi 404. Kandidat lain
ditolak karena tidak bersih: Twitch/Bluesky/Pinterest memberi 200
untuk username acak juga, Behance/CodePen/LeetCode/npm memberi 403
(perlindungan bot), Replit tidak bisa diverifikasi dari lingkungan
uji (koneksi ditolak proxy 403).
"""

import re
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable, Iterator, List, Optional

APP_VERSION = "0.1.6"
USER_AGENT = (
    f"sosmed-scanner-app/{APP_VERSION} "
    "(+https://github.com/Nuzuli/sosmed-scanner)"
)
DEFAULT_TIMEOUT = 8.0

# Daftar platform — 20 pertama sama dengan repo sosmed-scanner,
# 5 terakhir tambahan v0.1.5 yang lolos uji live 200/404.
PLATFORMS = {
    "GitHub": "https://github.com/{username}",
    "GitLab": "https://gitlab.com/{username}",
    "Reddit": "https://www.reddit.com/user/{username}",
    "Medium": "https://medium.com/@{username}",
    "DEV": "https://dev.to/{username}",
    "PyPI": "https://pypi.org/user/{username}/",
    "YouTube": "https://www.youtube.com/@{username}",
    "Mastodon": "https://mastodon.social/@{username}",
    "Tumblr": "https://{username}.tumblr.com",
    "Flickr": "https://www.flickr.com/photos/{username}",
    "SoundCloud": "https://soundcloud.com/{username}",
    "Dribbble": "https://dribbble.com/{username}",
    "Linktree": "https://linktr.ee/{username}",
    "Gravatar": "https://gravatar.com/{username}",
    "Codeberg": "https://codeberg.org/{username}",
    "SourceHut": "https://sr.ht/~{username}",
    "Keybase": "https://keybase.io/{username}",
    "Chess.com": "https://www.chess.com/member/{username}",
    "Docker Hub": "https://hub.docker.com/u/{username}",
    "Hugging Face": "https://huggingface.co/{username}",
    "Vimeo": "https://vimeo.com/{username}",
    "Kaggle": "https://www.kaggle.com/{username}",
    "itch.io": "https://{username}.itch.io",
    "Spotify": "https://open.spotify.com/user/{username}",
    "Patreon": "https://www.patreon.com/{username}",
}

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,39}$")

FOUND = "found"
NOT_FOUND = "not_found"
UNKNOWN = "unknown"


class InvalidUsernameError(ValueError):
    """Username mengandung karakter yang tidak didukung."""


@dataclass(frozen=True)
class ScanResult:
    """Hasil pemeriksaan satu platform, siap dikonsumsi UI."""

    platform: str
    url: str
    found: bool
    status: str  # FOUND, NOT_FOUND, atau UNKNOWN
    detail: Optional[str] = None


def validate_username(username: str) -> str:
    """Kembalikan username yang sudah dibersihkan, atau raise error."""
    cleaned = username.strip()
    if not USERNAME_PATTERN.match(cleaned):
        raise InvalidUsernameError(
            "Username harus 1-39 karakter: huruf, angka, '.', '_' atau '-'."
        )
    return cleaned


def _fetch_status(url: str, timeout: float = DEFAULT_TIMEOUT) -> "tuple[Optional[int], Optional[str]]":
    """Minta satu URL publik dan kembalikan (kode status, pesan error).

    Masalah jaringan tidak pernah raise — dilaporkan lewat nilai error.
    """
    def _attempt(context):
        # Request dibuat segar di setiap percobaan: objek Request yang
        # sudah dipakai urlopen tidak bisa dipakai ulang untuk retry.
        request = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT}
        )
        with urllib.request.urlopen(
            request, timeout=timeout, context=context
        ) as response:
            return response.status, None

    try:
        return _attempt(_SSL_CONTEXT)
    except urllib.error.HTTPError as error:
        return error.code, None
    except OSError as error:
        # URLError dan TimeoutError adalah subclass OSError.
        message = str(error)
        if _SSL_CONTEXT is not None and (
            "CERTIFICATE" in message or "SSL" in message
        ):
            # Jaringan dengan sertifikat perantara sendiri (VPN/proxy
            # perusahaan): bundel certifi menolaknya, tapi konteks
            # bawaan sistem mungkin menerimanya. Coba sekali lagi.
            try:
                return _attempt(None)
            except urllib.error.HTTPError as retry_error:
                return retry_error.code, None
            except OSError as retry_error:
                return None, str(retry_error)
        return None, message


def _build_ssl_context() -> Optional[ssl.SSLContext]:
    """Konteks SSL dengan bundel CA dari certifi, kalau tersedia.

    Di Android (python-for-android), Python tidak menemukan berkas CA
    bawaan sistem, jadi SEMUA permintaan HTTPS gagal verifikasi
    sertifikat — gejalanya: setiap platform dilaporkan "tidak
    ditemukan" padahal profilnya ada (bug v0.1.0–v0.1.2, ketahuan
    7 Des 2026 saat scan "nuzuli" menghasilkan 0 padahal GitHub-nya
    ada). certifi membawa bundel CA sendiri dan menambal lubang itu.
    Di desktop certifi mungkin tidak terpasang; konteks bawaan sistem
    sudah benar di sana, jadi kegagalan impor diabaikan saja.
    """
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:  # noqa: BLE001 — fallback ke konteks bawaan
        return None


_SSL_CONTEXT = _build_ssl_context()


def _classify(status: Optional[int]) -> str:
    """Petakan kode HTTP ke found / not_found / unknown."""
    if status == 200:
        return FOUND
    if status == 404:
        return NOT_FOUND
    return UNKNOWN


def scan_username(
    username: str,
    on_result: Optional[Callable[[ScanResult], None]] = None,
) -> Iterator[ScanResult]:
    """Periksa username di semua platform, satu per satu.

    Generator: setiap hasil di-yield begitu selesai diperiksa, jadi UI
    bisa menampilkan progres per platform. Kalau `on_result` diberikan,
    callback itu juga dipanggil untuk setiap hasil.
    """
    cleaned = validate_username(username)
    for name, template in PLATFORMS.items():
        url = template.format(username=cleaned)
        status_code, error = _fetch_status(url)
        status = _classify(status_code)
        detail = error
        if detail is None and status_code not in (200, 404):
            detail = f"HTTP {status_code}"
        result = ScanResult(
            platform=name,
            url=url,
            found=(status == FOUND),
            status=status,
            detail=detail,
        )
        if on_result is not None:
            on_result(result)
        yield result


def scan_all(username: str) -> List[ScanResult]:
    """Jalankan pemindaian penuh dan kembalikan semua hasil sekaligus."""
    return list(scan_username(username))
