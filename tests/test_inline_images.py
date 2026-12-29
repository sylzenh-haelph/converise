from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reconstruction.epub_reconstructor import _restore_inline_images


def test_inline_image_is_restored_into_translated_paragraph():
    original = '<html><body><p>asli <img src="../Images/a.jpg"/> teks</p></body></html>'
    translated = '<html><body><p>terjemahan</p></body></html>'
    result = _restore_inline_images(translated, original)
    assert "Images/a.jpg" in result
    assert result.count("Images/a.jpg") == 1


def test_no_image_leaves_translation_unchanged():
    original = '<html><body><p>asli</p></body></html>'
    translated = '<html><body><p>terjemahan</p></body></html>'
    assert _restore_inline_images(translated, original) == translated
