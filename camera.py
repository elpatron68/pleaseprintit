"""Standbild der Werkstatt-Kamera. go2rtc liefert ein JPEG, die App holt es selbst.

Die Adresse setzt nur die Werkstatt und zeigt oft auf einen Rechner im LAN. Deshalb
keine SSRF-Sperre wie in preview.py, analog zu ntfy.py. Weiterleitungen werden verworfen,
damit der Abruf an der eingetragenen Adresse bleibt.
"""
import urllib.error
import urllib.request
from urllib.parse import urlsplit, urlunsplit

from preview import MAX_IMAGE, image_ext

TIMEOUT = 5


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_open = urllib.request.build_opener(_NoRedirect).open


def frame_url(url):
    """http(s)-Adresse ohne Zugang und ohne Fragment, sonst leer."""
    try:
        part = urlsplit((url or "").strip())
        part.port
    except ValueError:
        return ""
    if part.scheme not in ("http", "https") or not part.hostname or part.username or part.password or part.fragment:
        return ""
    return urlunsplit((part.scheme, part.netloc, part.path or "/", part.query, ""))


def leaf(name):
    """Letztes Pfadstück, so wie Moonraker den Dateinamen liefert."""
    return (name or "").replace("\\", "/").rsplit("/", 1)[-1]


def fetch(url):
    """Bildbytes oder None, wenn die Adresse fehlt, umleitet oder kein Bild liefert."""
    clean = frame_url(url)
    if not clean:
        return None
    try:
        with _open(clean, timeout=TIMEOUT) as res:
            if getattr(res, "status", 200) != 200:
                return None
            data = res.read(MAX_IMAGE + 1)
    except (OSError, urllib.error.HTTPError, urllib.error.URLError):
        return None
    if not data or len(data) > MAX_IMAGE or not image_ext(data):
        return None
    return data
