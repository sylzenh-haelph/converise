from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bs4 import BeautifulSoup

from parsers.epub_parser import _extract_runs


def test_css_and_comments_inside_paragraph_are_not_text():
    tag = BeautifulSoup("<p>Halo<style>a{b:c}</style><!-- x --> dunia</p>", "html.parser").p
    text = "".join(run.text for run in _extract_runs(tag))
    assert text == "Halo dunia"
