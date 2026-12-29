from pathlib import Path
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docx import Document as DocxDocument

import press
from models.document import Document, Paragraph, TextRun
from reconstruction.docx_reconstructor import reconstruct_docx
from reconstruction.epub_reconstructor import reconstruct_epub


def make_source(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml",
                   '<?xml version="1.0"?><container version="1.0" '
                   'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                   '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>'
                   '</rootfiles></container>')
        z.writestr("OEBPS/content.opf",
                   '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
                   'unique-identifier="bookid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   '<dc:title>Novel</dc:title><dc:identifier id="bookid">urn:uuid:sumber-asli</dc:identifier>'
                   '</metadata><manifest>'
                   '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
                   '<item id="a" href="Text/a.xhtml" media-type="application/xhtml+xml"/></manifest>'
                   '<spine><itemref idref="a"/></spine></package>')
        z.writestr("OEBPS/nav.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><nav epub:type="toc" '
                   'xmlns:epub="http://www.idpf.org/2007/ops"><ol><li><a href="Text/a.xhtml">A</a></li></ol>'
                   '</nav></body></html>')
        z.writestr("OEBPS/Text/a.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>A</h1><p>isi</p></body></html>')


def identifier_of(path):
    with zipfile.ZipFile(path) as z:
        opf = [n for n in z.namelist() if n.endswith(".opf")][0]
        text = z.read(opf).decode("utf-8", "ignore")
    return re.search(r"<dc:identifier[^>]*>([^<]+)</dc:identifier>", text).group(1)


def test_press_epub_identifier_differs_each_run(tmp_path):
    source = tmp_path / "novel.epub"
    make_source(source)
    first = tmp_path / "a.epub"
    second = tmp_path / "b.epub"
    press.build(source, tmp_path / "proj", first, None, tmp_path / "ex")
    press.build(source, tmp_path / "proj", second, None, tmp_path / "ex")
    id_a, id_b = identifier_of(first), identifier_of(second)
    assert id_a != id_b
    assert id_a != "urn:uuid:sumber-asli"


def test_forge_fallback_epub_identifier_differs_each_run(tmp_path):
    document = Document(title="N", author="", paragraphs=[
        Paragraph(id="p1", runs=[TextRun("isi")], style={}),
    ], metadata={})
    first = tmp_path / "a.epub"
    second = tmp_path / "b.epub"
    reconstruct_epub(document, first)
    reconstruct_epub(document, second)
    assert identifier_of(first) != identifier_of(second)


def test_docx_identifier_differs_each_run(tmp_path):
    document = Document(title="N", author="", paragraphs=[
        Paragraph(id="p1", runs=[TextRun("isi")], style={}),
    ], metadata={})
    first = tmp_path / "a.docx"
    second = tmp_path / "b.docx"
    reconstruct_docx(document, first)
    reconstruct_docx(document, second)
    id_a = DocxDocument(first).core_properties.identifier
    id_b = DocxDocument(second).core_properties.identifier
    assert id_a and id_b and id_a != id_b
