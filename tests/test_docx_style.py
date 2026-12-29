from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docx import Document as DocxDocument

from models.document import Document, Paragraph, TextRun
from reconstruction.docx_reconstructor import reconstruct_docx


def test_css_leftover_is_dropped_and_entities_cleaned(tmp_path):
    document = Document(title="N", author="", paragraphs=[
        Paragraph(id="p1", runs=[TextRun("ol { list-style-type: none; }")], style={}),
        Paragraph(id="p2", runs=[TextRun("Halo &amp; dunia <b>x</b>")], style={}),
    ], metadata={})
    out = tmp_path / "o.docx"
    reconstruct_docx(document, out)
    texts = [p.text for p in DocxDocument(out).paragraphs]
    assert not any("list-style" in t for t in texts)
    assert "Halo & dunia x" in texts


def test_symbol_only_line_is_centered(tmp_path):
    document = Document(title="N", author="", paragraphs=[
        Paragraph(id="p1", runs=[TextRun("△ ▼ △ ▼")], style={}),
    ], metadata={})
    out = tmp_path / "o.docx"
    reconstruct_docx(document, out)
    separator = [p for p in DocxDocument(out).paragraphs if "△" in p.text][0]
    assert separator.alignment == 1


def test_heading_uses_heading_style(tmp_path):
    document = Document(title="N", author="", paragraphs=[
        Paragraph(id="p1", runs=[TextRun("Bab 1")], style={"heading_level": 1}),
    ], metadata={})
    out = tmp_path / "o.docx"
    reconstruct_docx(document, out)
    heading = [p for p in DocxDocument(out).paragraphs if p.text == "Bab 1"][0]
    assert heading.style.name == "Heading 1"
