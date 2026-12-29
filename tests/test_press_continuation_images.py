from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import press


class FakeZip:
    def __init__(self, files):
        self.files = files

    def read(self, path):
        return self.files[path]


def test_image_in_continuation_file_is_restored():
    files = {
        "Text/a.xhtml": b"<html><body><p>asli a</p></body></html>",
        "Text/b.xhtml": b'<html><body><p><img src="../Images/i.jpg" alt=""/>asli b</p></body></html>',
    }
    combined = press._combined_body(FakeZip(files), "", ["Text/a.xhtml", "Text/b.xhtml"])
    translated = b"<html><body><p>terjemahan a</p><p>terjemahan b</p></body></html>"
    result = press._restore_images(translated, combined).decode("utf-8")
    assert "Images/i.jpg" in result
    assert result.count("Images/i.jpg") == 1
