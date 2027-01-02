from pathlib import Path
import base64
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docx import Document as DocxDocument

from reconstruction.docx_images import add_image

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)


def test_supported_png_is_added(tmp_path):
    doc = DocxDocument()
    para = doc.add_paragraph()
    assert add_image(para, PNG) is True
    assert len(doc.inline_shapes) == 1


def test_unsupported_bytes_are_marked_not_crashed(tmp_path):
    doc = DocxDocument()
    para = doc.add_paragraph()
    assert add_image(para, b"<svg></svg>") is False
    assert "[gambar tidak didukung DOCX]" in para.text
