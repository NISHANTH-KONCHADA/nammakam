"""Shared fixtures. Tests never call the real AI services: both model entry points are disabled."""
import pytest

from app import config, conversation, store
from app.ai import gemini


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Fresh database and media folder per test, and no network: phrasing falls back to templates."""
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")
    store.init()

    def offline(*args, **kwargs):
        raise gemini.AIError("offline in tests")

    monkeypatch.setattr(conversation, "_warm_narrative", lambda uid: None)  # no background threads in tests
    monkeypatch.setattr(gemini, "generate_text", offline)
    monkeypatch.setattr(gemini, "generate_json", offline)


@pytest.fixture
def uid() -> str:
    return store.create_user()["id"]
