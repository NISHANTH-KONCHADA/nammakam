"""HTTP surface, exercised through FastAPI's test client with the AI services disabled."""
import pytest
from fastapi.testclient import TestClient

from app import config, main, nlu, te
from app.ai import sarvam


@pytest.fixture
def client():
    with TestClient(main.app) as c:
        yield c


@pytest.fixture
def user(client):
    return client.post("/api/users").json()["user_id"]


def test_new_user_is_greeted(client):
    body = client.post("/api/users").json()
    assert [m["text"] for m in body["messages"]] == [te.GREETING]
    assert client.get(f"/api/users/{body['user_id']}/messages").json()[0]["audio_url"].endswith("/audio")
    assert client.get("/api/users/nobody/messages").status_code == 404


def test_voice_note_is_transcribed_stored_and_understood(client, user, monkeypatch):
    monkeypatch.setattr(sarvam, "transcribe", lambda audio, name, mime: "దారం 300 కి కొన్నాను")
    monkeypatch.setattr(nlu, "understand", lambda text, ctx: {
        "intent": "log", "transactions": [{"kind": "expense", "item": "దారం", "amount": 300}]})
    r = client.post(f"/api/users/{user}/messages", files={"file": ("note.webm", b"fake-audio", "audio/webm;codecs=opus")})
    body = r.json()
    assert r.status_code == 200 and body["user_message"]["text"] == "దారం 300 కి కొన్నాను"
    assert client.get(body["user_message"]["media_url"]).content == b"fake-audio"
    assert "₹300" in body["bot_messages"][0]["text"]
    assert client.get(f"/api/users/{user}/overview").json()["transactions"][0]["source"] == "voice"


def test_uploads_are_validated(client, user):
    url = f"/api/users/{user}/messages"
    assert client.post(url, files={"file": ("x.exe", b"MZ", "application/octet-stream")}).status_code == 415
    assert client.post(url, files={"file": ("x.png", b"", "image/png")}).status_code == 413
    assert client.post(url, data={"text": "  "}).status_code == 400
    assert client.get("/api/media/..%2F..%2F.env").status_code == 404


def test_reply_audio_is_generated_once_and_cached(client, user, monkeypatch):
    calls = []

    def fake_tts(text, speaker=None):
        calls.append((text, speaker))
        return b"mp3-bytes"

    monkeypatch.setattr(sarvam, "synthesize", fake_tts)
    greeting = client.get(f"/api/users/{user}/messages").json()[0]
    assert client.get(greeting["audio_url"]).content == b"mp3-bytes"
    assert client.get(greeting["audio_url"]).content == b"mp3-bytes"
    assert len(calls) == 1 and "🙏" not in calls[0][0] and calls[0][1] is None
    _, question = client.post(f"/api/users/{user}/messages",
                              data={"text": "🏦", "action": "menu:rehearsal"}).json()["bot_messages"]
    client.get(question["audio_url"])
    assert calls[-1][1] == config.TTS_MANAGER_SPEAKER


def test_demo_data_overview_and_passport(client, user):
    assert "లక్ష్మి" in client.post(f"/api/users/{user}/demo").json()["text"]
    overview = client.get(f"/api/users/{user}/overview").json()
    assert overview["stats"]["enough_history"] and overview["missing_profile"] == []
    assert overview["products"][0]["name"] == "లైనింగ్ బ్లౌజు" and overview["products"][0]["margin"] == -4
    doc = client.get(f"/api/users/{user}/passport").json()
    assert doc["loan"]["emi"] == 2354 and doc["loan"]["amount"] == 50000
    assert doc["narrative"]["generated_by"] == "template"  # the model is disabled in tests
    assert {s["id"] for s in doc["schemes"] if s["status"] == "eligible"} == {
        "mudra", "pm_vishwakarma", "stree_nidhi", "udyam"}
    assert doc["udyam_draft"][0] == {"label": "Aadhaar number", "value": None,
                                     "note": "To be entered by the owner at the centre. Nammakam does not collect this."}
    txn = overview["transactions"][0]["id"]
    assert client.delete(f"/api/users/{user}/transactions/{txn}").json() == {"deleted": txn}
    assert client.delete(f"/api/users/{user}/transactions/{txn}").status_code == 404


def test_delete_erases_data_and_files(client, user, monkeypatch):
    monkeypatch.setattr(sarvam, "transcribe", lambda audio, name, mime: "")
    body = client.post(f"/api/users/{user}/messages", files={"file": ("n.webm", b"audio", "audio/webm")}).json()
    assert body["bot_messages"][0]["text"] == te.NOT_HEARD
    media = body["user_message"]["media_url"]
    assert client.get(media).status_code == 200
    assert [m["text"] for m in client.delete(f"/api/users/{user}").json()["messages"]] == [te.GREETING]
    assert client.get(media).status_code == 404
    assert len(client.get(f"/api/users/{user}/messages").json()) == 1
