from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bs4 import BeautifulSoup

from models.document import Paragraph, TextRun
from reconstruction.xhtml_text_injector import inject_xhtml_text
from translation.chapter_reconstructor import ChapterReconstructor


def source_paragraph():
    return Paragraph(id="p1", runs=[
        TextRun(text="Halo ", formatting={}, node_index=0),
        TextRun(text="dunia", formatting={"italic": True}, node_index=1),
    ], style={})


def test_valid_markers_keep_italic_on_the_right_word():
    result = ChapterReconstructor().reconstruct(
        chapter_id="c", title="T",
        source_paragraphs=[source_paragraph()],
        translated_paragraphs=["⟦0⟧Hai ⟦/0⟧⟦1⟧bumi⟦/1⟧"],
    ).paragraphs[0]
    assert "".join(run.text for run in result.runs) == "Hai bumi"
    italic = [run for run in result.runs if run.formatting.get("italic")]
    assert [run.text for run in italic] == ["bumi"]


def test_plain_translation_falls_back_without_markers():
    result = ChapterReconstructor().reconstruct(
        chapter_id="c", title="T",
        source_paragraphs=[source_paragraph()],
        translated_paragraphs=["Hai bumi"],
    ).paragraphs[0]
    assert "".join(run.text for run in result.runs) == "Hai bumi"
    assert all("⟦" not in run.text for run in result.runs)


def test_broken_markers_fall_back_and_never_leak():
    result = ChapterReconstructor().reconstruct(
        chapter_id="c", title="T",
        source_paragraphs=[source_paragraph()],
        translated_paragraphs=["⟦0⟧Hai bumi"],
    ).paragraphs[0]
    text = "".join(run.text for run in result.runs)
    assert "⟦" not in text and "⟧" not in text


def test_missing_node_falls_back_so_no_text_is_lost():
    result = ChapterReconstructor().reconstruct(
        chapter_id="c", title="T",
        source_paragraphs=[source_paragraph()],
        translated_paragraphs=["⟦0⟧Hai ⟦/0⟧"],
    ).paragraphs[0]
    assert "".join(run.text for run in result.runs) == "Hai ⟦0⟧"[:0] + "⟦0⟧Hai ⟦/0⟧".replace("⟦0⟧", "").replace("⟦/0⟧", "")


def test_injector_places_node_segments_into_original_structure():
    html = "<html><body><p>Halo <em>dunia</em></p></body></html>"
    out = inject_xhtml_text(html, ["p1"], {"p1": [(0, "Hai "), (1, "bumi")]})
    soup = BeautifulSoup(out, "html.parser")
    assert soup.find("em").get_text() == "bumi"
    assert soup.find("p").get_text() == "Hai bumi"
