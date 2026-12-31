from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bs4 import BeautifulSoup

from parsers.epub_parser import _extract_runs
from parsers.text_nodes import iter_text_nodes


def test_node_index_skips_comment_and_style():
    tag = BeautifulSoup("<p>a<!-- c --><style>x{}</style><b>b</b>c</p>", "html.parser").p
    runs = _extract_runs(tag)
    assert [run.text for run in runs] == ["a", "b", "c"]
    assert [run.node_index for run in runs] == [0, 1, 2]


def test_empty_node_still_counts_in_index():
    tag = BeautifulSoup("<p>a<span></span>b</p>", "html.parser").p
    assert len(iter_text_nodes(tag)) == 2
    runs = _extract_runs(tag)
    assert [run.node_index for run in runs] == [0, 1]
