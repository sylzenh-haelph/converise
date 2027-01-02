from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui.server as server


def test_promo_title_is_hidden():
    assert server.is_matter("Stay up to date On Light Novels by Downloading our mobile App", "Novel")


def test_status_labels_are_short():
    assert server.STATUS_TEXT["completed"] == "beres"
    assert server.STATUS_TEXT["in_progress"] == "sebagian"


def test_press_command_has_cover_flag():
    cmd = server.build_command(Path("input/novel.epub"), None, "epub", "novel.txt", "press", "20260101_0000", cover=True)
    assert "--cover" in cmd
