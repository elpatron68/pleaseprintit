"""Lädt optionale Konfiguration aus einer injizierten dotenv-Datei."""

import os
import re


def _parse_line(line, number):
    line = line.strip()
    if not line or line.startswith("#"):
        return None

    match = re.fullmatch(r"(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)", line)
    if not match:
        raise ValueError(f"Env-Datei: ungültige Zeile {number}")

    # Werte wörtlich nehmen (Passwörter, JSON, Leerzeichen): nur umschließende Anführungszeichen entfernen
    name, raw = match.group(1), line[match.start(2):]
    if raw[:1] in ("'", '"'):
        quoted = re.fullmatch(r"""(["'])(.*?)\1(?:\s+#.*)?""", raw)
        if not quoted:
            raise ValueError(f"Env-Datei: ungültige Zeile {number}")
        return name, quoted.group(2)
    before = line[:match.start(2)]
    spaced = before[len(before.rstrip()):] + raw   # „KEY= # Hinweis“ ist leer, „KEY=#abc“ nicht
    return name, re.split(r"\s+#", spaced)[0].strip()


def load_env_file():
    """Lädt Werte aus PLEASEPRINTIT_ENV_FILE, ohne vorhandene Werte zu überschreiben."""
    path = os.environ.get("PLEASEPRINTIT_ENV_FILE")
    if not path:
        return

    try:
        with open(path, encoding="utf-8-sig") as env_file:
            values = [_parse_line(line, number) for number, line in enumerate(env_file, 1)]
    except OSError as exc:
        raise RuntimeError(f"PLEASEPRINTIT_ENV_FILE kann nicht gelesen werden: {path}") from exc

    for value in values:
        if value is not None:
            name, content = value
            if not os.environ.get(name):   # leer zählt als nicht gesetzt (Compose ${X:-})
                os.environ[name] = content
