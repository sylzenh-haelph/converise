from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui.server as server


def test_delete_novel_keeps_source_file(tmp_path, monkeypatch):
    for name in ("PROJECTS", "EXPORTS", "TMP", "OUT", "META"):
        monkeypatch.setattr(server, name, tmp_path / name.lower())
    monkeypatch.setattr(server, "SOURCES_FILE", tmp_path / "meta" / "novel_sources.json")
    monkeypatch.setattr(server, "job_running", lambda: False)

    source = tmp_path / "novelx.epub"
    source.write_bytes(b"bukan epub sungguhan")
    (server.PROJECTS / "novelx").mkdir(parents=True)
    (server.PROJECTS / "novelx" / "chapters.json").write_text("[]", encoding="utf-8")

    server.delete_novel(source)

    assert source.exists()
    assert not (server.PROJECTS / "novelx").exists()
