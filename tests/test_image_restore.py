from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reconstruction.image_restore import restore_images


def test_text_after_image_is_kept():
    source = '<html><body><p>asli a</p><p><img src="../Images/i.jpg" alt=""/>asli b</p><p>asli c</p></body></html>'
    translated = '<html><body><p>terjemahan a</p><p>terjemahan b</p><p>terjemahan c</p></body></html>'
    result = restore_images(translated, source)
    assert "Images/i.jpg" in result
    assert "terjemahan b" in result
    assert "terjemahan c" in result
    assert result.count("Images/i.jpg") == 1


def test_no_image_returns_translation_unchanged():
    source = '<html><body><p>asli</p></body></html>'
    translated = '<html><body><p>terjemahan</p></body></html>'
    assert restore_images(translated, source) == translated
