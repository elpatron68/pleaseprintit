"""Sicherung von Datenbank, Vorschaubildern und 3D-Dateien als .tar.gz.

  python backup.py            täglich sichern (läuft dauerhaft, für den backup-Container)
  python backup.py --once     jetzt einmal sichern
  python backup.py --check X  Sicherung X probeweise auspacken und prüfen (Wiederherstellungstest)
"""
import glob
import os
import sqlite3
import sys
import tarfile
import tempfile
import time
from datetime import datetime

DATA, OUT = "/data", "/backups"   # Volumes aus compose.server.yaml
KEEP = 14                        # so viele Sicherungen bleiben liegen


def copy_db(source, target):
    """In sich stimmige Kopie, auch während die App schreibt."""
    src, dst = sqlite3.connect(source), sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


def write_archive(fileobj, data, folders):
    with tempfile.TemporaryDirectory() as tmp:
        snap = os.path.join(tmp, "app.db")
        copy_db(os.path.join(data, "app.db"), snap)
        with tarfile.open(fileobj=fileobj, mode="w:gz") as tar:
            tar.add(snap, "app.db")
            for folder in folders:
                if os.path.isdir(os.path.join(data, folder)):
                    tar.add(os.path.join(data, folder), folder)


def backup():
    target = os.path.join(OUT, f"pleaseprintit-{datetime.now():%Y-%m-%d_%H%M}.tar.gz")
    with open(target + ".part", "wb") as f:
        write_archive(f, DATA, ("images", "models"))
    os.replace(target + ".part", target)
    for old in sorted(glob.glob(os.path.join(OUT, "pleaseprintit-*.tar.gz")))[:-KEEP]:
        os.remove(old)
    return target


def check(archive):
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(archive) as tar:
            tar.extractall(tmp, filter="data")
        con = sqlite3.connect(os.path.join(tmp, "app.db"))
        try:
            assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "Datenbank beschädigt"
            rows = con.execute("SELECT image, file FROM links").fetchall()
            missing = [n for img, f in rows for n in (f"images/{img}" if img else None, f"models/{f}" if f else None)
                       if n and not os.path.isfile(os.path.join(tmp, n))]
            cols = {r[1] for r in con.execute("PRAGMA table_info(links)")}
            if "video" in cols:
                missing += [f"images/{name}" for (name,) in con.execute("SELECT video FROM links")
                            if name and f"images/{name}" not in missing
                            and not os.path.isfile(os.path.join(tmp, "images", name))]
            if con.execute("SELECT 1 FROM sqlite_master WHERE name = 'parts'").fetchone():
                missing += [f"models/{f}" for (f,) in con.execute("SELECT file FROM parts")
                            if f"models/{f}" not in missing and not os.path.isfile(os.path.join(tmp, "models", f))]
            assert not missing, f"fehlende Dateien: {missing}"
            users = con.execute("SELECT COUNT(*) FROM users").fetchone()[0] if con.execute(
                "SELECT 1 FROM sqlite_master WHERE name = 'users'").fetchone() else 0
            return f"OK: {len(rows)} Aufträge, {users} Freunde, alle Dateien vorhanden"
        finally:
            con.close()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        print(check(sys.argv[2]))
    elif sys.argv[1:2] == ["--once"]:
        print(backup())
    else:
        while True:
            try:
                if not os.path.exists(os.path.join(DATA, "app.db")):
                    print("Noch keine Datenbank (frische Installation), nichts zu sichern.", flush=True)
                else:
                    print("Sicherung:", backup(), flush=True)
            except Exception as e:  # nicht abstürzen; morgen erneut versuchen
                print("Sicherung fehlgeschlagen:", e, flush=True)
            time.sleep(24 * 3600)
