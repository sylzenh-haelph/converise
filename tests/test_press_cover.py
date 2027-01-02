from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import press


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
                   '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Novel</dc:title>'
                   '<meta name="cover" content="cov"/></metadata>'
                   '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
                   '<item id="a" href="Text/a.xhtml" media-type="application/xhtml+xml"/>'
                   '<item id="cov" href="Images/cover.jpg" media-type="image/jpeg"/></manifest>'
                   '<spine><itemref idref="a"/></spine></package>')
        z.writestr("OEBPS/nav.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><nav epub:type="toc" '
                   'xmlns:epub="http://www.idpf.org/2007/ops"><ol><li><a href="Text/a.xhtml">A</a></li></ol>'
                   '</nav></body></html>')
        z.writestr("OEBPS/Text/a.xhtml",
                   '<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>A</h1><p>isi</p></body></html>')
        z.writestr("OEBPS/Images/cover.jpg", b"cover")


def build_out(tmp_path, cover):
    src = tmp_path / "n.epub"
    make_source(src)
    out = tmp_path / f"o_{cover}.epub"
    press.build(src, tmp_path / "p", out, None, tmp_path / "e", cover=cover)
    with zipfile.ZipFile(out) as z:
        return set(z.namelist()), z.read("OEBPS/content.opf").decode("utf-8")


def test_cover_included_when_requested(tmp_path):
    names, opf = build_out(tmp_path, True)
    assert "OEBPS/Images/cover.jpg" in names
    assert 'properties="cover-image"' in opf
    assert '<meta name="cover"' in opf


def test_cover_excluded_by_default(tmp_path):
    names, _ = build_out(tmp_path, False)
    assert "OEBPS/Images/cover.jpg" not in names


def test_title_prefix_is_id(tmp_path):
    _, opf = build_out(tmp_path, False)
    assert "(ID) Novel" in opf
