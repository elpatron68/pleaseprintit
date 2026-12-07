"""Selbsttest für die Sicherungsprüfung: python test_backup.py"""
import os
import sqlite3
import tarfile
import tempfile

import backup


def archive(video):
    hold = tempfile.TemporaryDirectory()
    db = os.path.join(hold.name, "app.db")
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE links (image TEXT, file TEXT, video TEXT)")
    con.execute("INSERT INTO links VALUES (NULL, NULL, ?)", (video,))
    con.commit()
    con.close()
    path = os.path.join(hold.name, "sicherung.tar")
    with tarfile.open(path, "w") as tar:
        tar.add(db, "app.db")
    return hold, path


hold, path = archive("1-zeitraffer-abcd.mp4")
try:
    try:
        backup.check(path)
        raise SystemExit("fehlendes Video muss auffallen")
    except AssertionError as err:
        assert "images/1-zeitraffer-abcd.mp4" in str(err)
finally:
    hold.cleanup()
print("OK")
