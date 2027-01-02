from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from translation.glossary import load_glossary, prune_unused_entries


def write(tmp_path, text):
    path = tmp_path / "g.txt"
    path.write_text(text, encoding="utf-8")
    return path


def test_commented_entry_is_active(tmp_path):
    assert ("Dust", "Debu") in load_glossary(write(tmp_path, "# Dust = Debu\n"))


def test_header_comment_is_not_an_entry(tmp_path):
    assert load_glossary(write(tmp_path, "# Format: Inggris = Indonesia\n")) == []


def test_empty_meaning_keeps_original(tmp_path):
    assert ("Aisha", "Aisha") in load_glossary(write(tmp_path, "Aisha = \n"))


def test_character_section_keeps_names(tmp_path):
    text = "## character\nRoxy Migurdia = Penyihir Roxy\n"
    assert ("Roxy Migurdia", "Roxy Migurdia") in load_glossary(write(tmp_path, text))


def test_title_entry_outside_character_is_translated(tmp_path):
    text = "## gelar\nLady = Nyonya\n"
    assert ("Lady", "Nyonya") in load_glossary(write(tmp_path, text))


def test_pruning_counts_commented_entries(tmp_path):
    path = write(tmp_path, "# Dust = Debu\nRoxy = Roxy\n")
    chapters = [(f"c{i}", "Roxy talks.") for i in range(25)]
    assert prune_unused_entries(path, chapters, window=20) == ["Dust"]
