from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from qa.retry_controller import RetryController


class FakeCache:
    def build_key(self, **kwargs):
        return kwargs["model"]


def make(monkeypatch, flag):
    if flag:
        monkeypatch.setenv("WN_FORMAT_MARKERS", "1")
    else:
        monkeypatch.delenv("WN_FORMAT_MARKERS", raising=False)
    return RetryController(
        translation_engine=None,
        qa_function=lambda **kwargs: None,
        cache=FakeCache(),
        cache_model="gemma",
    )


def test_cache_key_differs_with_flag(monkeypatch):
    chunk = SimpleNamespace(text="a", paragraph_texts=["a"])
    off = make(monkeypatch, False)._build_cache_key(chunk, {}, None, [])
    on = make(monkeypatch, True)._build_cache_key(chunk, {}, None, [])
    assert off == "gemma"
    assert on != off
