"""Lädt optionale Konfiguration aus einer injizierten dotenv-Datei."""

import os
import re
import shlex


def _parse_line(line, number):
    line = line.strip()
    if not line or line.startswith("#"):
        return None

    match = re.fullmatch(r"(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)", line)
    if not match:
        raise ValueError(f"Env-Datei: ungültige Zeile {number}")

    name, raw = match.groups()
    try:
        values = shlex.split(raw, comments=True, posix=True)
    except ValueError as exc:
        raise ValueError(f"Env-Datei: ungültige Zeile {number}") from exc
    if len(values) > 1:
        raise ValueError(f"Env-Datei: ungültige Zeile {number}")
    return name, values[0] if values else ""


def load_env_file():
    """Lädt Werte aus PLEASEPRINTIT_ENV_FILE, ohne vorhandene Werte zu überschreiben."""
    path = os.environ.get("PLEASEPRINTIT_ENV_FILE")
    if not path:
        return

    try:
        with open(path, encoding="utf-8") as env_file:
            values = [_parse_line(line, number) for number, line in enumerate(env_file, 1)]
    except OSError as exc:
        raise RuntimeError(f"PLEASEPRINTIT_ENV_FILE kann nicht gelesen werden: {path}") from exc

    for value in values:
        if value is not None:
            name, content = value
            if name not in os.environ:
                os.environ[name] = content
