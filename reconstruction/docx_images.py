import io

from docx.image.exceptions import UnrecognizedImageError
from docx.shared import Pt


def _convert_png(blob):
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        with Image.open(io.BytesIO(blob)) as img:
            out = io.BytesIO()
            img.convert("RGBA").save(out, format="PNG")
            return out.getvalue()
    except Exception:
        return None


def add_image(paragraph, blob):
    # Format yang tidak didukung DOCX (mis. SVG, WebP) dikonversi ke PNG kalau bisa, kalau tidak diberi tanda.
    try:
        paragraph.add_run().add_picture(io.BytesIO(blob))
        return True
    except UnrecognizedImageError:
        converted = _convert_png(blob)
        if converted is not None:
            paragraph.add_run().add_picture(io.BytesIO(converted))
            return True
        run = paragraph.add_run("[gambar tidak didukung DOCX]")
        run.italic = True
        run.font.size = Pt(9)
        return False
