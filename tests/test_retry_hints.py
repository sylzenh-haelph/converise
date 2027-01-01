from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import translation.model_client as mc
from translation.chapter_context import ContextState
from translation.refinement_engine import RefinementEngine


class FakeResp:
    def __init__(self, status=429, text="", headers=None):
        self.status_code = status
        self.text = text
        self.headers = headers or {}


def test_body_hint_is_used_as_retry_delay():
    resp = FakeResp(429, text="Please retry in 49.18s.")
    assert mc.GeminiClient._get_retry_after(resp) == 49.18


def test_retry_after_header_still_works():
    resp = FakeResp(429, headers={"Retry-After": "7"})
    assert mc.GeminiClient._get_retry_after(resp) == 7.0


def test_503_waits_at_least_fifteen_seconds(monkeypatch):
    slept = []
    monkeypatch.setattr(mc.time, "sleep", lambda s: slept.append(s))
    client = mc.GeminiClient(model="m", api_key="k", max_retries=1, backoff_base=2.0)
    client._sleep_before_retry(FakeResp(503), attempt=0)
    assert slept and slept[0] >= 15.0


def test_refinement_prompt_sends_paragraphs_without_full_translation_copy():
    engine = RefinementEngine(client=None)
    prompt = engine._build_prompt(
        text="src",
        translation="UNIK_TERJEMAHAN_PENUH",
        paragraph_translations=["satu"],
        chapter_context={},
        context_state=ContextState(),
        entity_resolutions=[],
        qa_issues=[],
    )
    assert "CURRENT TRANSLATION:" not in prompt
    assert "UNIK_TERJEMAHAN_PENUH" not in prompt
    assert "[PARAGRAPH 1]" in prompt
