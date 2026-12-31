from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from translation.format_markers import parse, strip, validate, wrap


def test_wrap_then_parse_round_trip():
    segments = [("Halo ", None), ("dunia", 1), (" lagi", None)]
    text = wrap(segments)
    assert text == "Halo ⟦1⟧dunia⟦/1⟧ lagi"
    assert parse(text) == segments


def test_strip_removes_all_markers():
    assert strip("a ⟦2⟧b⟦/2⟧ c") == "a b c"


def test_unbalanced_is_invalid():
    assert parse("⟦1⟧abc") is None
    assert parse("abc⟦/1⟧") is None


def test_mismatched_pair_is_invalid():
    assert parse("⟦1⟧abc⟦/2⟧") is None


def test_nested_is_invalid():
    assert parse("⟦1⟧a⟦2⟧b⟦/2⟧c⟦/1⟧") is None


def test_validate_checks_key_order():
    text = "⟦1⟧x⟦/1⟧ y ⟦2⟧z⟦/2⟧"
    assert validate(text, [1, 2])
    assert not validate(text, [2, 1])
    assert not validate("⟦1⟧x⟦/1⟧", [1, 2])


def test_plain_text_without_markers_is_valid_with_no_keys():
    assert validate("tanpa penanda", [])
