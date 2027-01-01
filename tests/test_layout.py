from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui.server as server


def test_project_lives_under_projects():
    assert server.project_for(Path("input/novel.epub")) == server.PROJECTS / "novel"


def test_translate_command_uses_new_folders():
    cmd = server.build_command(Path("input/novel.epub"), None, "epub", "novel.txt", "translate", "20260101_0000")
    assert str(server.OUT) in cmd
    assert str(server.EXPORTS / "novel") in cmd
    assert "temp/novel_chapters" not in cmd


def test_download_name_from_exports_key():
    name = server.download_name("exports/novelx/chapter-03.epub", Path("x.epub"))
    assert name.endswith("- Chapter 03.epub")
