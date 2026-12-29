import re

BLOCK_CLOSE = re.compile(r"</(?:p|h[1-6])\s*>", re.I)
IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
BODY_OPEN = re.compile(r"<body\b[^>]*>", re.I)
SRC_RE = re.compile(r'\bsrc="([^"]+)"', re.I)
ALT_RE = re.compile(r'\balt="([^"]*)"', re.I)
TAG_RE = re.compile(r"<[^>]+>")


def _visible(text):
    return len("".join(TAG_RE.sub("", text).split()))


def restore_images(translated, source):
    """Masukkan kembali <img> dari XHTML asli ke terjemahan, tanpa membaca ulang dokumen.

    Posisi gambar = jumlah blok paragraf/judul yang sudah selesai sebelum gambar di sumber.
    Kalau hasil membuat teks terlihat berkurang, terjemahan dikembalikan apa adanya.
    """
    if not translated or not source or "<img" not in source.lower():
        return translated

    source_closers = [m.end() for m in BLOCK_CLOSE.finditer(source)]
    slots = []
    for match in IMG_RE.finditer(source):
        src = SRC_RE.search(match.group(0))
        if not src:
            continue
        position = sum(1 for end in source_closers if end <= match.start())
        alt = ALT_RE.search(match.group(0))
        slots.append((position, src.group(1), alt.group(1) if alt else ""))
    if not slots:
        return translated

    existing = set(SRC_RE.findall(translated))
    closers = [m.end() for m in BLOCK_CLOSE.finditer(translated)]
    body = BODY_OPEN.search(translated)
    body_start = body.end() if body else 0

    inserts = []
    for position, src, alt in slots:
        if src in existing:
            continue
        existing.add(src)
        holder = f'<p class="img"><img src="{src}" alt="{alt}"/></p>'
        if position == 0 or not closers:
            at = body_start
        else:
            at = closers[min(position, len(closers)) - 1]
        inserts.append((at, holder))
    if not inserts:
        return translated

    result = translated
    for at, holder in sorted(inserts, key=lambda item: item[0], reverse=True):
        result = result[:at] + holder + result[at:]

    if _visible(result) < _visible(translated):
        return translated
    return result
