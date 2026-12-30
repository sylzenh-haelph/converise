from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui.server as server


def test_stop_confirmation_is_not_present():
    assert "function askStop" not in server.SCRIPT


def test_end_marker_style_exists():
    assert ".endmark{" in server.EXTRA_STYLE
