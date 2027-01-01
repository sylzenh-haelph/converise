from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main
import ui.server as server


def test_parser_accepts_chapters_only():
    args = main.build_parser().parse_args(["in.epub", "-o", "out.epub", "--chapters-only"])
    assert args.chapters_only is True


def test_forge_command_uses_chapters_only():
    cmd = server.build_command(Path("input/novel.epub"), None, "epub", "novel.txt", "translate", "20260101_0000")
    assert "--chapters-only" in cmd
    assert "--export-chapters" in cmd


def test_press_output_uses_forge_naming():
    cmd = server.build_command(Path("input/novel.epub"), {1}, "epub", "novel.txt", "press", "20260101_0000")
    assert "(ID in Converïse)" in cmd
    assert "Press Converïse" not in cmd
