from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import press


def make_export(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml",
                   '<?xml version="1.0"?><container version="1.0" '
                   'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                   '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>'
                   '</rootfiles></container>')
        z.writestr("OEBPS/content.opf",
                   '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0">'
                   '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>X</dc:title></metadata>'
                   '<manifest><item id="a" href="Text/a.xhtml" media-type="application/xhtml+xml"/>'
                   '<item id="b" href="Text/b.xhtml" media-type="application/xhtml+xml"/></manifest>'
                   '<spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
        z.writestr("OEBPS/Text/a.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><p>bagian satu</p>'
                   '<p><img src="../Images/i.jpg" alt=""/></p></body></html>')
        z.writestr("OEBPS/Text/b.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><p>bagian empat</p></body></html>')


def test_translated_export_keeps_text_from_every_file(tmp_path):
    export = tmp_path / "chapter.epub"
    make_export(export)
    body = press._translated_doc(export, "OEBPS/Text/new.xhtml").decode("utf-8")
    assert "bagian satu" in body
    assert "bagian empat" in body
    assert "Images/i.jpg" in body or "../Images/i.jpg" in body
