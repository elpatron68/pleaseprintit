"""Push-Nachrichten an Freunde über Apprise (Telegram, Discord, Slack, Pushover, Pushbullet).
Der Freund trägt seine Apprise-Adresse selbst ein. Damit er den Server nicht auf Geräte im Heimnetz richten kann,
sind nur Dienste mit festem Zielserver erlaubt, und eine Adresse mit „?“ (Zusatzoptionen) wird abgelehnt."""
import logging
import re
import threading

import apprise

log = logging.getLogger("push")
URL_RE = re.compile(r"(tgram|discord|slack|pover|pbul)://[^\s?]{3,300}")
_asset = apprise.AppriseAsset(storage_mode="memory")   # read-only-Container: nichts auf die Platte schreiben


def valid(url):
    return bool(URL_RE.fullmatch(url)) and apprise.Apprise(asset=_asset).add(url)


def send_now(url, title, body):
    """Sofort verschicken; None oder eine kurze Fehlermeldung (ohne die Adresse, sie enthält den Zugang)."""
    ap = apprise.Apprise(asset=_asset)
    if not (URL_RE.fullmatch(url) and ap.add(url)):
        return "invalid url"
    try:
        ok = ap.notify(title=title, body=body)
    except Exception as e:   # noqa: BLE001 – ein Dienst darf die App nie stören
        log.warning("Apprise-Nachricht fehlgeschlagen: %s", type(e).__name__)
        return type(e).__name__
    if not ok:
        log.warning("Apprise-Nachricht über %s fehlgeschlagen", url.split(":", 1)[0])
    return None if ok else "send failed"


def send(url, title, body):
    """Im Hintergrund, damit die Seite nicht wartet."""
    if url:
        threading.Thread(target=send_now, args=(url, title, body), daemon=True).start()
