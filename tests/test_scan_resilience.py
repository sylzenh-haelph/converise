from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import translation.model_client as mc


def test_pace_is_noop_without_interval(monkeypatch):
    monkeypatch.delenv("WN_REQUEST_INTERVAL", raising=False)
    slept = []
    monkeypatch.setattr(mc.time, "sleep", lambda s: slept.append(s))
    mc._pace()
    mc._pace()
    assert slept == []


def test_pace_waits_between_requests(monkeypatch):
    monkeypatch.setenv("WN_REQUEST_INTERVAL", "4")
    slept = []
    monkeypatch.setattr(mc.time, "sleep", lambda s: slept.append(s))
    mc._LAST_REQUEST[0] = mc.time.time()
    mc._pace()
    assert slept and slept[0] > 3
