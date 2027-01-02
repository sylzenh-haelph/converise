from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui.glossary_page as gp


def test_save_makes_every_entry_active():
    text = "# X = Y\nA = B\n"
    assert gp.rebuild(text, {}) == ["X = Y", "A = B"]


def test_save_applies_edited_meaning():
    assert gp.rebuild("A = B\n", {"r0": ["C"]}) == ["A = C"]


def test_clear_button_is_present_and_toggle_is_gone():
    card = gp._card({"line": 0, "left": "A", "right": "B", "active": True}, set(), {})
    assert "kosongkan arti" in card
    assert "type='checkbox'" not in card


def test_clear_script_exists():
    assert "function clearOne(btn)" in gp.SCRIPT_EDIT
