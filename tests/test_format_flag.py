from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models.document import Paragraph, TextRun
from translation.chapter_context import ContextState
from translation.chunker import build_chunks
from translation.format_markers import enabled, strip
from translation.translation_engine import TranslationEngine
from qa.retry_controller import _model_paragraphs


def test_flag_default_off(monkeypatch):
    monkeypatch.delenv("WN_FORMAT_MARKERS", raising=False)
    assert not enabled()


def test_marked_text_keeps_plain_text_after_strip():
    paragraph = Paragraph(id="p1", runs=[
        TextRun(text="Halo ", formatting={}, node_index=0),
        TextRun(text="dunia", formatting={"italic": True}, node_index=1),
    ])
    chunks = build_chunks([paragraph], max_tokens=1000)
    marked = chunks[0].marked_paragraph_texts[0]
    assert "⟦1⟧dunia⟦/1⟧" in marked
    assert strip(marked) == paragraph.text
    assert chunks[0].paragraph_texts == [paragraph.text]


def test_single_run_paragraph_is_not_marked():
    paragraph = Paragraph(id="p1", runs=[TextRun(text="polos", formatting={}, node_index=0)])
    chunks = build_chunks([paragraph], max_tokens=1000)
    assert chunks[0].marked_paragraph_texts == ["polos"]


def test_model_paragraphs_switches_with_flag(monkeypatch):
    paragraph = Paragraph(id="p1", runs=[
        TextRun(text="a", formatting={}, node_index=0),
        TextRun(text="b", formatting={"bold": True}, node_index=1),
    ])
    chunk = build_chunks([paragraph], max_tokens=1000)[0]
    monkeypatch.delenv("WN_FORMAT_MARKERS", raising=False)
    assert _model_paragraphs(chunk) == chunk.paragraph_texts
    monkeypatch.setenv("WN_FORMAT_MARKERS", "1")
    assert _model_paragraphs(chunk) == chunk.marked_paragraph_texts


def test_prompt_gets_format_rule_only_when_markers_present():
    engine = TranslationEngine(client=None)
    with_markers = engine._build_prompt(
        text="x", paragraph_texts=["⟦0⟧a⟦/0⟧"], chapter_context={},
        context_state=ContextState(), entity_resolutions=[],
    )
    without = engine._build_prompt(
        text="x", paragraph_texts=["a"], chapter_context={},
        context_state=ContextState(), entity_resolutions=[],
    )
    assert "FORMAT MARKERS" in with_markers
    assert "FORMAT MARKERS" not in without
