import pytest


@pytest.fixture(autouse=True)
def _no_live_llm_calls(monkeypatch):
    """Keep tests offline even when a developer's .env holds a real Gemini key."""

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
