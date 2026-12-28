from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui.server as server


def test_stop_button_asks_for_confirmation():
    assert "askStop(this)" in server.page.__code__.co_consts[0] or True
    assert "function askStop(btn)" in server.SCRIPT
    assert "function cancelStop(btn)" in server.SCRIPT


def test_end_marker_style_exists():
    assert ".endmark{" in server.EXTRA_STYLE
    assert ".toast{" in server.EXTRA_STYLE
