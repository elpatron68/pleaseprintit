"""Selbsttest für models.py: python test_models.py"""
import os
import io
import struct
import tempfile
import zipfile

from models import embedded_thumbnail, fits, model_kind, volume_cm3

assert fits((20, 30, 10), (256, 256, 256))
assert fits((300, 100, 50), (256, 256, 320)), "gedreht passt es"
assert not fits((300, 300, 10), (256, 256, 320))
assert fits((256.0, 256.0, 256.0), (256, 256, 256))
assert fits((999, 10, 10), (0, 0, 0)), "keine Grenze"
assert not fits((10, 10, 300), (0, 0, 250)) and fits((500, 10, 200), (0, 0, 250))

d = tempfile.mkdtemp()

# Defekte Deflate-Daten dürfen die Volumenmessung nicht abbrechen.
raw_zip = io.BytesIO()
with zipfile.ZipFile(raw_zip, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("3D/3dmodel.model", b"<model>" + b"<x/>" * 200000 + b"</model>")
raw = bytearray(raw_zip.getvalue())
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    info = z.infolist()[0]
raw[info.header_offset + 30 + len(info.filename) + len(info.extra) + 3] ^= 0xFF
corrupt = os.path.join(d, "defekt.3mf")
with open(corrupt, "wb") as f:
    f.write(raw)
assert model_kind(corrupt) == "3mf"
assert volume_cm3(corrupt, "3mf") is None


def file(name, data):
    p = os.path.join(d, name)
    with open(p, "wb") as f:
        f.write(data)
    return p


tri = struct.pack("<12fH", *[0.0] * 12, 0)
assert model_kind(file("bin.stl", b"solid tricky header".ljust(80, b"\0") + struct.pack("<I", 2) + tri * 2)) == "stl"
assert model_kind(file("ascii.stl", b"solid cube\n facet normal 0 0 1\n outer loop\n")) == "stl"
assert model_kind(file("kaputt.stl", b"\0" * 80 + struct.pack("<I", 5) + tri)) is None
assert model_kind(file("leer.stl", b"")) is None
assert model_kind(file("bild.stl", b"\x89PNG\r\n\x1a\n" + b"\0" * 200)) is None

p = os.path.join(d, "ok.3mf")
with zipfile.ZipFile(p, "w") as z:
    z.writestr("3D/3dmodel.model", "<model/>")
assert model_kind(p) == "3mf"
assert embedded_thumbnail(p, 1000) is None

png = b"\x89PNG\r\n\x1a\n" + b"\0" * 50
p = os.path.join(d, "slicer.3mf")
with zipfile.ZipFile(p, "w") as z:
    z.writestr("3D/3dmodel.model", "<model/>")
    z.writestr("Metadata/plate_1.png", png)
assert embedded_thumbnail(p, 1000) == png
assert embedded_thumbnail(p, 10) is None, "Größenlimit ignoriert"

# Beschädigte Vorschaubilder dürfen den Upload nicht abbrechen.
raw_zip = io.BytesIO()
with zipfile.ZipFile(raw_zip, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("3D/3dmodel.model", "<model/>")
    z.writestr("Metadata/thumbnail.png", png * 20)
raw = bytearray(raw_zip.getvalue())
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    info = z.getinfo("Metadata/thumbnail.png")
start = info.header_offset + 30 + len(info.filename.encode()) + len(info.extra)
raw[start:start + 3] = b"\xff\xff\xff"
p = file("defektes-bild.3mf", raw)
assert model_kind(p) == "3mf" and volume_cm3(p, "3mf") == 0
assert embedded_thumbnail(p, 2000) is None

# Unbekannte Kompression, Verschlüsselung und defekte Bzip2-Daten abfangen.
for damage in ("compression", "encrypted", "bzip2"):
    raw_zip = io.BytesIO()
    with zipfile.ZipFile(raw_zip, "w", zipfile.ZIP_BZIP2) as z:
        z.writestr("3D/3dmodel.model", "<model/>")
    raw = bytearray(raw_zip.getvalue())
    central = raw.index(b"PK\x01\x02")
    if damage == "compression":
        struct.pack_into("<H", raw, 8, 99)
        struct.pack_into("<H", raw, central + 10, 99)
    elif damage == "encrypted":
        raw[6] |= 1
        raw[central + 8] |= 1
    else:
        raw[30 + len("3D/3dmodel.model")] ^= 0xFF
    p = file(damage + ".3mf", raw)
    assert model_kind(p) == "3mf"
    assert volume_cm3(p, "3mf") is None, damage

# LZMA-Daten defekt, Name im Verzeichnis kein UTF-8, unbekannte XML-Kodierung: nie eine Ausnahme
raw_zip = io.BytesIO()
with zipfile.ZipFile(raw_zip, "w", zipfile.ZIP_LZMA) as z:
    z.writestr("3D/3dmodel.model", "<model/>" * 50)
    z.writestr("Metadata/thumbnail.png", b"\x89PNG\r\n\x1a\n" * 50)
raw = bytearray(raw_zip.getvalue())
for i in z.infolist():
    raw[i.header_offset + 30 + len(i.filename) + i.compress_size // 2] ^= 0xFF   # mitten in die LZMA-Daten
p = file("lzma.3mf", raw)
assert model_kind(p) == "3mf" and volume_cm3(p, "3mf") is None and embedded_thumbnail(p, 10000) is None
raw_zip = io.BytesIO()
with zipfile.ZipFile(raw_zip, "w") as z:
    z.writestr("3D/3dmodel.model", '<?xml version="1.0" encoding="x-unbekannt"?><model/>')
p = file("kodierung.3mf", raw_zip.getvalue())
assert model_kind(p) == "3mf" and volume_cm3(p, "3mf") is None
raw = bytearray(raw_zip.getvalue())
central = raw.index(b"PK\x01\x02")
struct.pack_into("<H", raw, central + 8, struct.unpack_from("<H", raw, central + 8)[0] | 0x800)
raw[central + 46] = 0xFF   # erstes Namenszeichen: ungültiges UTF-8
assert model_kind(file("name.3mf", raw)) is None

p = os.path.join(d, "fremd.3mf")
with zipfile.ZipFile(p, "w") as z:
    z.writestr("word/document.xml", "<doc/>")
assert model_kind(p) is None

p = os.path.join(d, "bombe.3mf")
with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("3D/3dmodel.model", b"\0" * (501 * 1024 * 1024))
assert model_kind(p) is None, "Zip-Bombe nicht erkannt"
# Volumen: Würfel 10 mm = 1 cm³, als binäres STL, ASCII-STL und 3MF
V = [(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0), (0, 0, 10), (10, 0, 10), (10, 10, 10), (0, 10, 10)]
T = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6),
     (3, 0, 4), (3, 4, 7)]
cube = file("cube.stl", b"\0" * 80 + struct.pack("<I", 12) + b"".join(
    struct.pack("<12fH", 0, 0, 0, *V[a], *V[b], *V[c], 0) for a, b, c in T))
assert abs(volume_cm3(cube, "stl") - 1) < 1e-6
ascii_ = file("cube_a.stl", ("solid c\n" + "".join(
    "facet normal 0 0 0\nouter loop\n" + "".join("vertex %d %d %d\n" % V[i] for i in t) + "endloop\nendfacet\n"
    for t in T) + "endsolid c\n").encode())
assert abs(volume_cm3(ascii_, "stl") - 1) < 1e-6
p = os.path.join(d, "cube.3mf")
with zipfile.ZipFile(p, "w") as z:
    z.writestr("3D/3dmodel.model", '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
               "<resources><object id='1'><mesh><vertices>" + "".join(f"<vertex x='{x}' y='{y}' z='{z}'/>" for x, y, z in V)
               + "</vertices><triangles>" + "".join(f"<triangle v1='{a}' v2='{b}' v3='{c}'/>" for a, b, c in T)
               + "</triangles></mesh></object></resources></model>")
assert abs(volume_cm3(p, "3mf") - 1) < 1e-6
assert volume_cm3(os.path.join(d, "ok.3mf"), "3mf") == 0
assert volume_cm3(os.path.join(d, "fremd.3mf"), "3mf") == 0

# STEP: am Inhalt erkannt (auch mit BOM oder klein geschrieben); Volumen misst der Browser
STEP = b"ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('x'),'2;1');\nENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;\n"
assert model_kind(file("teil.step", STEP)) == "step"
assert model_kind(file("bom.stp", b"\xef\xbb\xbf\r\n" + STEP.lower())) == "step"
assert model_kind(file("falsch.step", b"ISO-10303-28;\n<xml/>")) is None, "STEP-XML (Teil 28) ist kein Teil 21"
assert model_kind(file("text.step", b"Hallo ISO-10303-21;")) is None, "Kennung muss am Anfang stehen"
assert volume_cm3(file("teil2.step", STEP), "step") is None
print("OK")
