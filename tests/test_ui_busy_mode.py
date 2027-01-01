from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui.server as server


def test_busy_buttons_are_greyed_out():
    assert "data-busy='1'" in server.EXTRA_STYLE
    assert "grayscale" in server.EXTRA_STYLE


def test_mode_switch_reloads_page_with_new_mode():
    assert "input[id^='m-']" in server.SCRIPT
    assert "searchParams.set('m'" in server.SCRIPT
