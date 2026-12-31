"""Selbsttest für die Konfiguration aus einer injizierten Env-Datei."""

import os
import tempfile
from unittest.mock import patch

from config import load_env_file


def env_file(text):
    handle = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False)
    try:
        handle.write(text)
        return handle.name
    finally:
        handle.close()


path = env_file('''
# Kommentar
SECRET_FROM_FILE=secret
QUOTED="hello world"
SINGLE='single value'
export EXPORTED=value
EMPTY=
HASH="value # with comment text"
PW=abc#def
BACKSLASH=ab\\cd
SPACES=PleasePrintit <print@example.org>
JSON={"admin":["a b"]}
APOSTROPHE=pa'ss
NOTE=value   # Hinweis
ONLYNOTE= # Hinweis
QUOTEDNOTE="a b" # Hinweis
''')
try:
    with patch.dict(os.environ, PLEASEPRINTIT_ENV_FILE=path, EXPLICIT="from-process", clear=False):
        load_env_file()
        assert os.environ["SECRET_FROM_FILE"] == "secret"
        assert os.environ["QUOTED"] == "hello world"
        assert os.environ["SINGLE"] == "single value"
        assert os.environ["EXPORTED"] == "value"
        assert os.environ["EMPTY"] == ""
        assert os.environ["HASH"] == "value # with comment text"
        for name, value in {"PW": "abc#def", "BACKSLASH": "ab\\cd", "SPACES": "PleasePrintit <print@example.org>",
                            "JSON": '{"admin":["a b"]}', "APOSTROPHE": "pa'ss", "NOTE": "value",
                            "ONLYNOTE": "", "QUOTEDNOTE": "a b"}.items():
            assert os.environ[name] == value, (name, os.environ[name])
finally:
    for name in ("SECRET_FROM_FILE", "QUOTED", "SINGLE", "EXPORTED", "EMPTY", "HASH",
                 "PW", "BACKSLASH", "SPACES", "JSON", "APOSTROPHE", "NOTE", "ONLYNOTE", "QUOTEDNOTE"):
        os.environ.pop(name, None)
    os.unlink(path)


# Leere Variable aus Compose verdrängt die Datei nicht; BOM am Dateianfang stört nicht
empty = env_file("\ufeffBLANK=from-file\n")
try:
    with patch.dict(os.environ, PLEASEPRINTIT_ENV_FILE=empty, BLANK=""):
        load_env_file()
        assert os.environ["BLANK"] == "from-file"
finally:
    os.unlink(empty)


precedence = env_file("EXPLICIT=from-file\n")
try:
    with patch.dict(os.environ, PLEASEPRINTIT_ENV_FILE=precedence, EXPLICIT="from-process", clear=False):
        load_env_file()
        assert os.environ["EXPLICIT"] == "from-process"
finally:
    os.unlink(precedence)


missing = "/tmp/pleaseprintit-env-file-that-does-not-exist"
with patch.dict(os.environ, PLEASEPRINTIT_ENV_FILE=missing, clear=False):
    try:
        load_env_file()
    except RuntimeError as exc:
        assert "PLEASEPRINTIT_ENV_FILE" in str(exc)
    else:
        raise AssertionError("Eine fehlende Env-Datei muss den Start abbrechen")


bad = env_file("NOT VALID\n")
try:
    with patch.dict(os.environ, PLEASEPRINTIT_ENV_FILE=bad, clear=False):
        try:
            load_env_file()
        except ValueError as exc:
            assert "Zeile 1" in str(exc)
        else:
            raise AssertionError("Eine ungültige Env-Datei muss den Start abbrechen")
finally:
    os.unlink(bad)

print("OK")
