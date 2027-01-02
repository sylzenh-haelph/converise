from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import press
import ui.server as server
from parsers.epub_parser import _extract_paragraphs
from reconstruction.xhtml_text_injector import inject_xhtml_text


def test_list_item_is_a_paragraph():
    items = _extract_paragraphs("<ol><li>satu</li><li><p>dua</p></li></ol>")
    texts = ["".join(run.text for run in runs) for runs, _ in items]
    assert texts == ["satu", "dua"]


def test_injector_translates_list_item():
    out = inject_xhtml_text("<ol><li>satu</li></ol>", ["p0"], {"p0": "dua"})
    assert "<li>dua</li>" in out


def test_stop_confirmation_is_removed():
    assert "function askStop" not in server.SCRIPT


def make_source(path):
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
                   '<item id="b" href="Text/b.xhtml" media-type="application/xhtml+xml"/>'
                   '<item id="i1" href="Images/img1.jpg" media-type="image/jpeg"/>'
                   '<item id="i2" href="Images/img2.jpg" media-type="image/jpeg"/></manifest>'
                   '<spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
        z.writestr("OEBPS/nav.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><nav epub:type="toc" '
                   'xmlns:epub="http://www.idpf.org/2007/ops"><ol>'
                   '<li><a href="Text/a.xhtml">A</a></li><li><a href="Text/b.xhtml">B</a></li>'
                   '</ol></nav></body></html>')
        z.writestr("OEBPS/Text/a.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>A</h1>'
                   '<p><img src="../Images/img1.jpg" alt=""/></p></body></html>')
        z.writestr("OEBPS/Text/b.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>B</h1>'
                   '<p><img src="../Images/img2.jpg" alt=""/></p></body></html>')
        z.writestr("OEBPS/Images/img1.jpg", b"one")
        z.writestr("OEBPS/Images/img2.jpg", b"two")


def test_press_keeps_only_images_of_selected_sections(tmp_path):
    source = tmp_path / "novel.epub"
    make_source(source)
    out = tmp_path / "out.epub"
    press.build(source, tmp_path / "proj", out, {1}, tmp_path / "ex")
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        opf = z.read("OEBPS/content.opf").decode("utf-8")
    assert "OEBPS/Images/img1.jpg" in names
    assert "OEBPS/Images/img2.jpg" not in names
    assert "(ID) Novel" in opf
