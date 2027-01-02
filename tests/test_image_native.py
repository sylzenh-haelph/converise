from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reconstruction.image_restore import restore_images


def test_original_img_attributes_are_kept():
    source = '<html><body><p>asli <img src="../Images/i.jpg" style="width:40%" class="pic"/> teks</p></body></html>'
    translated = '<html><body><p>terjemahan</p></body></html>'
    result = restore_images(translated, source)
    assert 'style="width:40%"' in result
    assert 'class="pic"' in result
