from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import press


def test_original_image_is_restored_into_translated_section():
    translated = b'<html><body><h1>Judul</h1><p>terjemahan</p></body></html>'
    source = b'<html><body><p><img src="../Images/x.jpg" alt=""/>asli</p></body></html>'
    result = press._restore_images(translated, source).decode("utf-8")
    assert "Images/x.jpg" in result
    assert result.count("Images/x.jpg") == 1


def test_no_images_leaves_translated_unchanged():
    translated = b'<html><body><p>terjemahan</p></body></html>'
    source = b'<html><body><p>asli</p></body></html>'
    assert press._restore_images(translated, source) == translated
