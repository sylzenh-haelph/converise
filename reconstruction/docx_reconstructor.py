import html
import io
import re
import uuid
from pathlib import Path

from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

from models.document import Document
from reconstruction.docx_images import add_image

BODY_FONT = "Cambria"
HEADING_FONT = "Calibri"
TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")
CSS_RE = re.compile(r"(\s*[^{}]+\{[^{}]*\}\s*)+")
LETTER_RE = re.compile(r"[^\W_]")


def _clean(text):
    # Buang sisa markup dan entitas HTML, rapikan spasi.
    text = html.unescape(TAG_RE.sub(" ", str(text)))
    return SPACE_RE.sub(" ", text.replace("\xa0", " "))


def _is_css(text):
    return "{" in text and bool(CSS_RE.fullmatch(text))


def _is_separator(text):
    # Baris yang hanya berisi simbol, misalnya pemisah adegan (△ ▼ △).
    stripped = text.strip()
    return bool(stripped) and not LETTER_RE.search(stripped)


def _setup_styles(doc):
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(11)
    sizes = {"Heading 1": 20, "Heading 2": 15, "Heading 3": 13}
    for name, size in sizes.items():
        style = doc.styles[name]
        style.font.name = HEADING_FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0x1F, 0x2A, 0x37)
        style.paragraph_format.space_before = Pt(18 if name == "Heading 1" else 12)
        style.paragraph_format.space_after = Pt(8)
        style.paragraph_format.keep_with_next = True


def _write_runs(target, paragraph, heading=False):
    pieces = [(_clean(run.text), run.formatting or {}) for run in paragraph.runs]
    pieces = [(text, fmt) for text, fmt in pieces if text]
    if pieces:
        pieces[0] = (pieces[0][0].lstrip(), pieces[0][1])
        pieces[-1] = (pieces[-1][0].rstrip(), pieces[-1][1])
    for text, formatting in pieces:
        if not text:
            continue
        target_run = target.add_run(text)
        target_run.bold = formatting.get("bold", False) or None
        target_run.italic = formatting.get("italic", False) or None
        target_run.underline = formatting.get("underline", False) or None
        target_run.font.superscript = formatting.get("superscript", False) or None
        target_run.font.subscript = formatting.get("subscript", False) or None
        target_run.font.name = HEADING_FONT if heading else BODY_FONT


def reconstruct_docx(document: Document, output_path):
    output_path = Path(output_path)
    out = DocxDocument()
    _setup_styles(out)
    out.core_properties.identifier = f"urn:uuid:{uuid.uuid4()}"

    if document.title:
        title = out.add_paragraph(style="Title")
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title.add_run(_clean(document.title))
        if document.author:
            author = out.add_paragraph()
            author.alignment = WD_ALIGN_PARAGRAPH.CENTER
            author_run = author.add_run(_clean(document.author))
            author_run.italic = True

    gap = False
    first_heading = True
    for paragraph in document.paragraphs:
        style = paragraph.style or {}
        text = "".join(_clean(run.text) for run in paragraph.runs).strip()
        images = style.get("images") or []
        level = style.get("heading_level")

        if not text and not images:
            gap = True
            continue
        if _is_css(text):
            continue

        if level:
            target = out.add_paragraph(style=f"Heading {min(int(level), 3)}")
            if int(level) == 1 and not first_heading:
                target.paragraph_format.page_break_before = True
            first_heading = False
            _write_runs(target, paragraph, heading=True)
        elif _is_separator(text):
            target = out.add_paragraph()
            target.alignment = WD_ALIGN_PARAGRAPH.CENTER
            target.paragraph_format.space_before = Pt(10)
            target.paragraph_format.space_after = Pt(10)
            run = target.add_run(text)
            run.font.color.rgb = RGBColor(0x8A, 0x8A, 0x8A)
            run.font.name = BODY_FONT
        else:
            target = out.add_paragraph()
            target.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            fmt = target.paragraph_format
            fmt.first_line_indent = Inches(0.3)
            fmt.space_after = Pt(6)
            fmt.line_spacing = 1.5
            _write_runs(target, paragraph)

        if gap:
            target.paragraph_format.space_before = Pt(12)
            gap = False

        for name in images:
            blob = (document.metadata.get("docx_images") or {}).get(name)
            if blob:
                add_image(target, blob)

    out.save(output_path)
