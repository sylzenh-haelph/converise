"""Mode Press: ekspor bagian EPUB asli yang dipilih.
Bab yang sudah diterjemahkan memakai hasil terjemahannya, bagian lain (termasuk halaman gambar)
memakai teks asli. Bagian ditentukan dari daftar isi (TOC) EPUB."""
import html
import json
import posixpath
import re
import sys
import uuid
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

MEDIA_TYPES = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif",
    ".svg": "image/svg+xml", ".webp": "image/webp", ".css": "text/css",
    ".ttf": "font/ttf", ".otf": "font/otf", ".woff": "font/woff", ".woff2": "font/woff2",
}


def _norm(text):
    return re.sub(r"[^0-9a-z]+", "", (text or "").lower())


def _clean(text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text or "")).split())


def _read_package(archive):
    container = archive.read("META-INF/container.xml").decode("utf-8", "ignore")
    opf_path = re.search(r'full-path="([^"]+)"', container).group(1)
    base = posixpath.dirname(opf_path)
    opf = archive.read(opf_path).decode("utf-8", "ignore")
    manifest = {}
    for match in re.finditer(r"<item\b([^>]*?)/?>", opf):
        attrs = dict(re.findall(r'([\w:-]+)="([^"]*)"', match.group(1)))
        if "id" in attrs and "href" in attrs:
            manifest[attrs["id"]] = attrs
    spine = []
    for idref in re.findall(r'<itemref\b[^>]*?idref="([^"]+)"', opf):
        item = manifest.get(idref)
        if item:
            spine.append((idref, item["href"]))
    toc = _read_toc(archive, base, manifest)
    return {"opf_path": opf_path, "base": base, "opf": opf, "spine": spine, "toc": toc}


def _read_toc(archive, base, manifest):
    entries = []
    nav_items = [a for a in manifest.values() if "nav" in (a.get("properties") or "").split()]
    if nav_items:
        text = archive.read(posixpath.join(base, nav_items[0]["href"])).decode("utf-8", "ignore")
        for href, label in re.findall(r'<a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', text, re.S):
            entries.append((href, _clean(label)))
    if not entries:
        for item in manifest.values():
            if item.get("media-type") == "application/x-dtbncx+xml":
                text = archive.read(posixpath.join(base, item["href"])).decode("utf-8", "ignore")
                for label, src in re.findall(
                    r'<navLabel>\s*<text>(.*?)</text>\s*</navLabel>\s*<content\s+src="([^"]+)"', text, re.S
                ):
                    entries.append((src, _clean(label)))
                break
    return entries


def _doc_title(archive, base, href):
    text = archive.read(posixpath.join(base, href)).decode("utf-8", "ignore")
    heading = re.search(r"<h[1-3]\b[^>]*>(.*?)</h[1-3]>", text, re.S)
    if heading:
        return _clean(heading.group(1))
    return _clean(text)[:60] or href


def sections_of(archive):
    package = _read_package(archive)
    base, spine, toc = package["base"], package["spine"], package["toc"]
    labels = {}
    for href, label in toc:
        labels.setdefault(href.split("#")[0], label)
    sections = []
    if not labels:
        for _, href in spine:
            sections.append({"title": _doc_title(archive, base, href), "docs": [href]})
        return sections, package
    current = None
    for _, href in spine:
        if href in labels:
            current = {"title": labels[href], "docs": [href]}
            sections.append(current)
        elif current is None:
            current = {"title": _doc_title(archive, base, href), "docs": [href]}
            sections.append(current)
        else:
            current["docs"].append(href)
    return sections, package


def _chapter_list(project):
    path = Path(project) / "chapters.json"
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return []


def _cover_href(opf):
    meta = re.search(r'<meta[^>]*name="cover"[^>]*content="([^"]+)"', opf) or re.search(r'<meta[^>]*content="([^"]+)"[^>]*name="cover"', opf)
    items = {}
    for match in re.finditer(r"<item\b([^>]*?)/?>", opf):
        attrs = dict(re.findall(r'([\w:-]+)="([^"]*)"', match.group(1)))
        if "id" in attrs and "href" in attrs:
            items[attrs["id"]] = attrs
    if meta and meta.group(1) in items:
        return items[meta.group(1)]["href"]
    for attrs in items.values():
        if "cover-image" in (attrs.get("properties") or "").split():
            return attrs["href"]
    return None


def _translated_export(section, chapters, export_dir):
    # Dicocokkan lewat dokumen sumber, bukan judul: judul TOC dan judul bab bisa berbeda.
    docs = list(section.get("docs", [])) if isinstance(section, dict) else []
    if not docs:
        return None
    first = docs[0]
    candidates = [c for c in chapters if first in c.get("docs", [])]
    if not candidates:
        candidates = [c for c in chapters if set(docs) & set(c.get("docs", []))]
    for chapter in candidates:
        number = int(chapter["id"].split("_")[1])
        path = Path(export_dir) / f"chapter-{number:02d}.epub"
        if path.exists():
            return path
    return None


def _rebase_links(body, source_doc, new_doc_path):
    def fix(match):
        value = match.group(2)
        if not value or ":" in value or value.startswith("#"):
            return match.group(0)
        path, sep, fragment = value.partition("#")
        absolute = posixpath.normpath(posixpath.join(posixpath.dirname(source_doc), path))
        relative = posixpath.relpath(absolute, posixpath.dirname(new_doc_path))
        return match.group(1) + relative + (sep + fragment if sep else "") + match.group(3)

    return re.sub(r'(\s(?:src|href)=")([^"]+)(")', fix, body)


def _translated_doc(export_path, new_doc_path):
    # Semua file dalam ekspor bab digabung, bukan hanya file pertama.
    parts = []
    with ZipFile(export_path) as archive:
        package = _read_package(archive)
        if not package["spine"]:
            return None
        for _, href in package["spine"]:
            source_doc = posixpath.join(package["base"], href)
            text = archive.read(source_doc).decode("utf-8", "ignore")
            match = re.search(r"<body[^>]*>(.*)</body>", text, re.S | re.I)
            body = match.group(1) if match else text
            parts.append(_rebase_links(body, source_doc, new_doc_path))
    return ("<html><body>" + "".join(parts) + "</body></html>").encode("utf-8")


def _combined_body(archive, base, hrefs):
    # Gabungkan isi <body> semua file bagian (termasuk file lanjutan) agar gambar di file lanjutan ikut dipulihkan.
    parts = []
    for href in hrefs:
        text = archive.read(posixpath.join(base, href)).decode("utf-8", "ignore")
        match = re.search(r"<body[^>]*>(.*)</body>", text, re.S | re.I)
        parts.append(match.group(1) if match else text)
    return ("<html><body>" + "".join(parts) + "</body></html>").encode("utf-8")


def _restore_images(translated, source):
    # Gambar asli dipulihkan dengan penyisipan string; teks terjemahan tidak dibaca ulang.
    if translated is None or source is None:
        return translated
    from reconstruction.image_restore import restore_images

    result = restore_images(translated.decode("utf-8", "ignore"), source.decode("utf-8", "ignore"))
    return result.encode("utf-8")


def _chapters_with_docs(source, project):
    # Daftar chapter ditambah dokumen sumbernya (hasil pemisahan bab yang sama dengan Forge).
    items = _chapter_list(project)
    by_id = {}
    try:
        from main import DocumentChapterSplitter, parse_document

        document = parse_document(Path(source))
        meta = document.metadata.get("epub", {})
        spine_map = meta.get("paragraph_spine_map", {})
        manifest = meta.get("manifest", {})
        for chapter in DocumentChapterSplitter().split(document):
            idrefs = {spine_map.get(p.id) for p in chapter.paragraphs} - {None}
            by_id[chapter.chapter_id] = sorted(
                manifest[i]["href"] for i in idrefs if i in manifest and manifest[i].get("href")
            )
    except Exception:
        by_id = {}
    for item in items:
        item["docs"] = by_id.get(item["id"], [])
    return items


def press_rows(source, project, export_dir):
    source = Path(source)
    if source.suffix.lower() != ".epub" or not source.exists():
        return []
    with ZipFile(source) as archive:
        sections, _ = sections_of(archive)
    chapters = _chapters_with_docs(source, project)
    rows = []
    for index, section in enumerate(sections, 1):
        translated = _translated_export(section, chapters, export_dir) is not None
        rows.append({
            "id": f"sec_{index:03d}",
            "title": section["title"],
            "status": "completed" if translated else "not_started",
            "done": 0,
            "total": 0,
        })
    return rows


def build(source, project, output, selected, export_dir, cover=False):
    if Path(output).suffix.lower() == ".docx":
        return build_docx(source, project, output, selected, export_dir)
    source = Path(source)
    output = Path(output)
    with ZipFile(source) as archive:
        sections, package = sections_of(archive)
        if not sections:
            raise ValueError("EPUB tidak punya daftar isi yang bisa dibaca")
        chosen = sorted(selected) if selected else list(range(1, len(sections) + 1))
        invalid = [i for i in chosen if i < 1 or i > len(sections)]
        if invalid:
            raise ValueError(f"bagian tidak ada: {invalid}")
        chapters = _chapters_with_docs(source, project)
        base = package["base"]
        docs = []
        nav = []
        for index in chosen:
            section = sections[index - 1]
            first = section["docs"][0]
            new_first = posixpath.join(base, first)
            export = _translated_export(section, chapters, export_dir)
            data = _restore_images(_translated_doc(export, new_first), _combined_body(archive, base, section["docs"])) if export is not None else None
            if data is not None:
                docs.append((first, data))
            else:
                for href in section["docs"]:
                    docs.append((href, archive.read(posixpath.join(base, href))))
            nav.append((section["title"], first))

        media = []
        for name in archive.namelist():
            if base and not name.startswith(base + "/"):
                continue
            rel = name[len(base) + 1:] if base else name
            ext = posixpath.splitext(name)[1].lower()
            if ext in MEDIA_TYPES:
                media.append((rel, name, MEDIA_TYPES[ext]))

        used = set()
        for href, data in docs:
            text = data.decode("utf-8", "ignore")
            refs = re.findall(r'(?:src|href)="([^"]+)"', text) + re.findall(r"url\(['\"]?([^'\")]+)", text)
            for ref in refs:
                if ":" in ref or ref.startswith("#"):
                    continue
                used.add(posixpath.normpath(posixpath.join(posixpath.dirname(href), ref.partition("#")[0])))
        for name in list(used):
            if name.lower().endswith(".css"):
                full = posixpath.join(base, name) if base else name
                try:
                    css = archive.read(full).decode("utf-8", "ignore")
                except KeyError:
                    continue
                for ref in re.findall(r"url\(['\"]?([^'\")]+)", css):
                    if ":" not in ref:
                        used.add(posixpath.normpath(posixpath.join(posixpath.dirname(name), ref.partition("#")[0])))
        cover_item = _cover_href(package["opf"]) if cover else None
        if cover_item:
            used.add(cover_item)
        media = [m for m in media if m[0] in used]

        manifest_lines = []
        spine_lines = []
        counter = [0]

        def add(href, media_type, properties=""):
            counter[0] += 1
            item_id = f"item{counter[0]}"
            extra = f' properties="{properties}"' if properties else ""
            manifest_lines.append(
                f'<item id="{item_id}" href="{html.escape(href, quote=True)}" media-type="{media_type}"{extra}/>'
            )
            return item_id

        add("nav.xhtml", "application/xhtml+xml", "nav")
        for href, _ in docs:
            spine_lines.append(f'<itemref idref="{add(href, "application/xhtml+xml")}"/>')
        cover_id = None
        for rel, _, media_type in media:
            item_id = add(rel, media_type, "cover-image" if rel == cover_item else "")
            if rel == cover_item:
                cover_id = item_id

        uid = re.search(r'unique-identifier="([^"]+)"', package["opf"])
        meta = re.search(r"<metadata\b.*?</metadata>", package["opf"], re.S)
        identifier = uid.group(1) if uid else "uid"
        metadata = meta.group(0) if meta else '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Novel</dc:title></metadata>'
        metadata = re.sub(
            r"(<dc:title\b[^>]*>)([^<]*)(</dc:title>)",
            lambda m: m.group(1) + "(ID) " + m.group(2) + m.group(3),
            metadata,
            count=1,
        )
        if cover_id:
            metadata = metadata.replace("</metadata>", f'<meta name="cover" content="{cover_id}"/></metadata>')
        new_id = f"urn:uuid:{uuid.uuid4()}"
        if re.search(r"<dc:identifier\b", metadata):
            metadata = re.sub(
                r"<dc:identifier\b[^>]*>[^<]*</dc:identifier>",
                lambda m: re.sub(r">[^<]*</dc:identifier>$", f">{new_id}</dc:identifier>", m.group(0)),
                metadata,
                count=1,
            )
        else:
            metadata = metadata.replace("</metadata>", f'<dc:identifier id="bookid">{new_id}</dc:identifier></metadata>')
        opf = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/" '
            f'version="3.0" unique-identifier="{identifier}">\n'
            f"{metadata}\n<manifest>\n" + "\n".join(manifest_lines)
            + "\n</manifest>\n<spine>\n" + "\n".join(spine_lines) + "\n</spine>\n</package>\n"
        )
        nav_html = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
            '<head><title>Daftar Isi</title></head><body><nav epub:type="toc" id="toc"><ol>'
            + "".join(
                f'<li><a href="{html.escape(href, quote=True)}">{html.escape(title)}</a></li>'
                for title, href in nav
            )
            + "</ol></nav></body></html>"
        )

        output.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(output, "w") as out:
            out.writestr("mimetype", "application/epub+zip", compress_type=ZIP_STORED)
            out.writestr("META-INF/container.xml", archive.read("META-INF/container.xml"))
            out.writestr(package["opf_path"], opf)
            out.writestr(posixpath.join(base, "nav.xhtml") if base else "nav.xhtml", nav_html)
            for href, data in docs:
                out.writestr(posixpath.join(base, href) if base else href, data)
            for _, name, _ in media:
                out.writestr(name, archive.read(name))
    return output


def _opf_title(opf):
    match = re.search(r"<dc:title[^>]*>([^<]+)</dc:title>", opf)
    return html.unescape(match.group(1)).strip() if match else ""


def _runs(tag):
    from bs4 import Comment, NavigableString, Tag
    from reconstruction.docx_reconstructor import _clean

    out = []
    for node in tag.descendants:
        if not isinstance(node, NavigableString) or isinstance(node, Comment):
            continue
        text = _clean(str(node))
        if not text:
            continue
        names = {p.name for p in node.parents if isinstance(p, Tag)}
        out.append((text, {
            "bold": bool(names & {"strong", "b"}),
            "italic": bool(names & {"em", "i"}),
            "underline": "u" in names,
        }))
    return out


def _read_image(archive, doc_path, src):
    from urllib.parse import unquote

    if not src or src.startswith(("data:", "http:", "https:")):
        return None
    path = posixpath.normpath(posixpath.join(posixpath.dirname(doc_path), unquote(src)))
    try:
        return archive.read(path)
    except KeyError:
        return None


def _doc_blocks(archive, doc_path):
    from bs4 import BeautifulSoup

    text = archive.read(doc_path).decode("utf-8", "ignore")
    soup = BeautifulSoup(text, "html.parser")
    for tag in soup(["style", "script", "svg", "head", "title"]):
        tag.decompose()
    body = soup.body or soup
    blocks = []
    for tag in body.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "img"]):
        if tag.name == "img":
            if tag.find_parent(["p", "h1", "h2", "h3", "h4", "h5", "h6"]) is None:
                data = _read_image(archive, doc_path, tag.get("src", ""))
                if data:
                    blocks.append(("image", data))
            continue
        runs = _runs(tag)
        if tag.name.startswith("h"):
            blocks.append(("heading", int(tag.name[1]), runs))
        else:
            blocks.append(("para", runs))
        for img in tag.find_all("img"):
            data = _read_image(archive, doc_path, img.get("src", ""))
            if data:
                blocks.append(("image", data))
    return blocks


def _add_runs(para, runs, heading=False, color=None):
    from reconstruction.docx_reconstructor import BODY_FONT, HEADING_FONT

    pieces = list(runs)
    if pieces:
        pieces[0] = (pieces[0][0].lstrip(), pieces[0][1])
        pieces[-1] = (pieces[-1][0].rstrip(), pieces[-1][1])
    for text, fmt in pieces:
        if not text:
            continue
        run = para.add_run(text)
        run.bold = fmt.get("bold") or None
        run.italic = fmt.get("italic") or None
        run.underline = fmt.get("underline") or None
        run.font.name = HEADING_FONT if heading else BODY_FONT
        if color is not None:
            run.font.color.rgb = color


def build_docx(source, project, output, selected, export_dir):
    from io import BytesIO
    from docx import Document as DocxDocument
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor
    from reconstruction.docx_images import add_image
    from reconstruction.docx_reconstructor import _is_css, _is_separator, _setup_styles

    source = Path(source)
    output = Path(output)
    with ZipFile(source) as archive:
        sections, package = sections_of(archive)
        if not sections:
            raise ValueError("EPUB tidak punya daftar isi yang bisa dibaca")
        chosen = sorted(selected) if selected else list(range(1, len(sections) + 1))
        invalid = [i for i in chosen if i < 1 or i > len(sections)]
        if invalid:
            raise ValueError(f"bagian tidak ada: {invalid}")
        chapters = _chapters_with_docs(source, project)
        base = package["base"]
        doc = DocxDocument()
        _setup_styles(doc)
        doc.core_properties.identifier = f"urn:uuid:{uuid.uuid4()}"
        book = _opf_title(package["opf"])
        if book:
            heading_para = doc.add_paragraph(style="Title")
            heading_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            heading_para.add_run(book)

        wrote_any = False
        gap = False
        for index in chosen:
            section = sections[index - 1]
            export = _translated_export(section, chapters, export_dir)
            blocks = []
            if export is not None:
                with ZipFile(export) as ex:
                    pkg = _read_package(ex)
                    for _, href in pkg["spine"]:
                        blocks.extend(_doc_blocks(ex, posixpath.join(pkg["base"], href)))
            else:
                for href in section["docs"]:
                    blocks.extend(_doc_blocks(archive, posixpath.join(base, href)))

            needs_break = wrote_any
            for block in blocks:
                kind = block[0]
                para = None
                if kind == "para":
                    runs = block[1]
                    text = "".join(t for t, _ in runs).strip()
                    if not text:
                        gap = True
                        continue
                    if _is_css(text):
                        continue
                    para = doc.add_paragraph()
                    if _is_separator(text):
                        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        para.paragraph_format.space_before = Pt(10)
                        para.paragraph_format.space_after = Pt(10)
                        _add_runs(para, runs, color=RGBColor(0x8A, 0x8A, 0x8A))
                    else:
                        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                        fmt = para.paragraph_format
                        fmt.first_line_indent = Inches(0.3)
                        fmt.space_after = Pt(6)
                        fmt.line_spacing = 1.5
                        _add_runs(para, runs)
                elif kind == "heading":
                    level, runs = block[1], block[2]
                    if not "".join(t for t, _ in runs).strip():
                        gap = True
                        continue
                    para = doc.add_paragraph(style=f"Heading {min(level, 3)}")
                    _add_runs(para, runs, heading=True)
                elif kind == "image":
                    para = doc.add_paragraph()
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    add_image(para, block[1])

                if para is None:
                    continue
                if needs_break:
                    para.paragraph_format.page_break_before = True
                    needs_break = False
                if gap:
                    para.paragraph_format.space_before = Pt(12)
                    gap = False
                wrote_any = True

        doc.save(output)
    return output


def main(argv):
    import argparse

    parser = argparse.ArgumentParser(prog="press")
    parser.add_argument("source")
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument("--sections", default="")
    parser.add_argument("--cover", action="store_true")
    parser.add_argument("--export-dir", default=None)
    args = parser.parse_args(argv)
    selected = {int(x) for x in args.sections.split(",") if x.strip()} or None
    export_dir = Path(args.export_dir) if args.export_dir else Path("temp") / "exports" / Path(args.source).stem
    build(args.source, args.project_dir, args.output, selected, export_dir, cover=args.cover)
    print("Press selesai:", args.output, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
