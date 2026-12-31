"""Penanda format inline: ⟦n⟧…⟦/n⟧ membungkus teks dari node n.

Dipakai untuk mengirim format ke model dan membacanya kembali. Teks tanpa penanda tetap valid."""
import re

TOKEN = re.compile(r"⟦(/?)(\d+)⟧")


def wrap(segments):
    out = []
    for text, key in segments:
        if key is None or not text:
            out.append(text)
        else:
            out.append(f"⟦{key}⟧{text}⟦/{key}⟧")
    return "".join(out)


def strip(text):
    return TOKEN.sub("", text or "")


def parse(text):
    # Mengembalikan daftar (teks, key) atau None kalau penanda tidak seimbang / bertumpuk / salah pasangan.
    segments = []
    current = None
    pos = 0
    for match in TOKEN.finditer(text or ""):
        piece = text[pos:match.start()]
        if piece:
            segments.append((piece, current))
        closing = match.group(1) == "/"
        key = int(match.group(2))
        if closing:
            if current != key:
                return None
            current = None
        else:
            if current is not None:
                return None
            current = key
        pos = match.end()
    if current is not None:
        return None
    tail = (text or "")[pos:]
    if tail:
        segments.append((tail, None))
    return segments


def validate(text, expected_keys):
    # Penanda valid dan urutan node yang muncul sama persis dengan yang diharapkan.
    segments = parse(text)
    if segments is None:
        return False
    present = [key for _, key in segments if key is not None]
    return present == list(expected_keys)


FORMAT_RULE = (
    "FORMAT MARKERS: teks sumber memuat penanda seperti ⟦1⟧...⟦/1⟧ yang menandai bagian dengan format "
    "(miring, tebal, dll.). Pertahankan penanda itu persis, dengan nomor yang sama, di sekitar bagian "
    "terjemahan yang sesuai. Jangan menerjemahkan, mengubah, atau menghapus penanda."
)


def enabled():
    import os

    return os.environ.get("WN_FORMAT_MARKERS") == "1"
