from types import SimpleNamespace

import pytest

from app import llm

PROFILE = {"city": "Delhi", "aqi": 320, "household": ["children"]}
ADVICE = {"band": "Very poor", "actions": [{"title": "Skip outdoor exercise"}]}


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    llm._cache.clear()
    llm._client.cache_clear()
    yield


def test_returns_none_without_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert llm.personalise_summary(PROFILE, ADVICE) is None


def test_identical_requests_hit_the_cache(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    calls = []

    def fake_generate(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(text="Stay safe indoors today.")

    fake = SimpleNamespace(models=SimpleNamespace(generate_content=fake_generate))
    monkeypatch.setattr(llm, "_client", lambda key: fake)
    assert llm.personalise_summary(PROFILE, ADVICE) == "Stay safe indoors today."
    assert llm.personalise_summary(PROFILE, ADVICE) == "Stay safe indoors today."
    assert len(calls) == 1


def test_failure_falls_back_to_none(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")

    def boom(**kwargs):
        raise RuntimeError("quota")

    fake = SimpleNamespace(models=SimpleNamespace(generate_content=boom))
    monkeypatch.setattr(llm, "_client", lambda key: fake)
    assert llm.personalise_summary(PROFILE, ADVICE) is None
