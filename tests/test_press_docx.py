from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docx import Document as DocxDocument

import press
from reconstruction.epub_reconstructor import _dedupe_title


def make_epub(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml",
                   '<?xml version="1.0"?><container version="1.0" '
                   'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                   '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>'
                   '</rootfiles></container>')
        z.writestr("OEBPS/content.opf",
                   '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0">'
                   '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Novel</dc:title></metadata>'
                   '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
                   '<item id="a" href="Text/a.xhtml" media-type="application/xhtml+xml"/>'
                   '<item id="b" href="Text/b.xhtml" media-type="application/xhtml+xml"/></manifest>'
                   '<spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
        z.writestr("OEBPS/nav.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><nav epub:type="toc" '
                   'xmlns:epub="http://www.idpf.org/2007/ops"><ol>'
                   '<li><a href="Text/a.xhtml">Bab A</a></li><li><a href="Text/b.xhtml">Bab B</a></li>'
                   '</ol></nav></body></html>')
        z.writestr("OEBPS/Text/a.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><head><style>p{color:red}</style></head>'
                   '<body><h1>Bab A</h1><p>isi <b>a</b> &amp; lanjut</p></body></html>')
        z.writestr("OEBPS/Text/b.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Bab B</h1><p>isi b</p></body></html>')


def test_press_docx_has_text_not_epub_code(tmp_path):
    source = tmp_path / "novel.epub"
    make_epub(source)
    out = tmp_path / "out.docx"
    press.build(source, tmp_path / "proj", out, None, tmp_path / "exports")
    texts = [p.text for p in DocxDocument(out).paragraphs]
    assert "Bab A" in texts
    assert "isi a & lanjut" in texts
    assert not any("xmlns" in t or "color:red" in t for t in texts)


def test_duplicated_title_is_collapsed():
    assert _dedupe_title("Chapter 71: Water (Air)Chapter 71: Water (Air)") == "Chapter 71: Water (Air)"
    assert _dedupe_title("Chapter 71: Water (Air)") == "Chapter 71: Water (Air)"
