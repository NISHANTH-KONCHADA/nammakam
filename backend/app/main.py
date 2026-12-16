"""HTTP API for the Nammakam prototype.

The user id is an unguessable token kept in the browser. There is no login in this prototype; a real
deployment would bind the conversation to the founder's verified WhatsApp number instead.
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config, conversation, demo, insights, ledger, passport, schemes, store, te
from .ai import gemini, sarvam

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
EXTENSIONS = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mpeg": "mp3", "audio/mp4": "m4a", "audio/wav": "wav",
              "audio/x-wav": "wav", "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
DEMO_LOADED = ("నమూనా డేటా లోడ్ చేశాను: లక్ష్మి, సిద్దిపేటలో టైలర్, 6 వారాల పద్దు.\n"
               "ఇప్పుడు \"నా వ్యాపారం ఎలా ఉంది?\" అని అడిగి చూడండి.")


@asynccontextmanager
async def lifespan(_: FastAPI):
    store.init()
    yield


app = FastAPI(title="Nammakam", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


def _user(user_id: str) -> dict:
    user = store.get_user(user_id)
    if not user:
        raise HTTPException(404, "Unknown user")
    return user


@app.get("/api/health")
def health() -> dict:
    return {"gemini_key": bool(config.GEMINI_API_KEY), "sarvam_key": bool(config.SARVAM_API_KEY),
            "fast_models": config.GEMINI_FAST_MODELS, "smart_models": config.GEMINI_SMART_MODELS,
            "stt_model": config.STT_MODEL, "tts_model": config.TTS_MODEL}


@app.post("/api/users")
def create_user() -> dict:
    user = store.create_user()
    return {"user_id": user["id"], "messages": [conversation.public(conversation.greet(user["id"]))]}


@app.get("/api/users/{user_id}/messages")
def messages(user_id: str) -> list[dict]:
    _user(user_id)
    return [conversation.public(m) for m in store.list_messages(user_id)]


@app.post("/api/users/{user_id}/messages")
def send(user_id: str, text: str | None = Form(None), action: str | None = Form(None),
         file: UploadFile | None = File(None)) -> dict:
    """One incoming message: a voice note or photo (`file`), typed `text`, or a button (`action` + its label)."""
    _user(user_id)
    media = None
    if file is not None:
        mime = (file.content_type or "").split(";")[0].strip().lower()
        if mime not in EXTENSIONS:
            raise HTTPException(415, "Send a voice note or a photo")
        data = file.file.read(config.MAX_UPLOAD_BYTES + 1)
        if not data or len(data) > config.MAX_UPLOAD_BYTES:
            raise HTTPException(413, "File is empty or too large")
        name = f"{store.new_id()}.{EXTENSIONS[mime]}"
        (config.MEDIA_DIR / name).write_bytes(data)
        media = ("audio" if mime.startswith("audio/") else "image", name, data, mime)
    elif not (text or "").strip() and not action:
        raise HTTPException(400, "Empty message")
    return conversation.handle(user_id, text=(text or "").strip()[:2000] or None, action=action, media=media)


@app.get("/api/messages/{message_id}/audio")
def message_audio(message_id: str) -> FileResponse:
    """The assistant's reply as speech, generated on first request and then served from disk."""
    msg = store.get_message(message_id)
    if not msg or msg["role"] != "bot":
        raise HTTPException(404, "No such message")
    path = config.MEDIA_DIR / f"tts_{message_id}.mp3"
    if not path.exists():
        manager = msg["payload"].get("persona") == "manager"
        speech = te.to_speech(msg["payload"].get("speech") or msg["text"] or "")
        try:
            path.write_bytes(sarvam.synthesize(speech, config.TTS_MANAGER_SPEAKER if manager else None))
        except gemini.AIError as e:
            raise HTTPException(503, "Speech is unavailable right now") from e
    return FileResponse(path, media_type="audio/mpeg")


@app.get("/api/media/{name}")
def media_file(name: str) -> FileResponse:
    path = config.MEDIA_DIR / name
    if Path(name).name != name or not path.is_file():
        raise HTTPException(404, "No such file")
    return FileResponse(path)


@app.get("/api/users/{user_id}/overview")
def overview(user_id: str) -> dict:
    """Everything the side panel shows, computed from the ledger."""
    user = _user(user_id)
    snap = insights.snapshot(user_id)
    return {"profile": user["profile"], "today": ledger.totals(snap["txns"], snap["today"], snap["today"]),
            "stats": snap["stats"], "totals": snap["totals"], "weeks": snap["weeks"],
            "receivables": snap["receivables"], "products": snap["products"],
            "transactions": snap["txns"][::-1][:300], "guard": store.event_counts(user_id),
            "consents": store.list_consents(user_id), "missing_profile": schemes.missing_fields(user["profile"])}


@app.get("/api/users/{user_id}/passport")
def get_passport(user_id: str) -> dict:
    _user(user_id)
    return passport.build(user_id)


@app.post("/api/users/{user_id}/demo")
def load_demo(user_id: str) -> dict:
    """Replace the ledger with clearly-labelled sample data, for demonstrations."""
    _user(user_id)
    store.clear_ledger(user_id)
    store.save_state(user_id, {})
    demo.seed(user_id)
    return conversation.public(store.add_message(user_id, "bot", "text", DEMO_LOADED))


@app.delete("/api/users/{user_id}/transactions/{txn_id}")
def delete_transaction(user_id: str, txn_id: str) -> dict:
    _user(user_id)
    if not store.delete_transaction(user_id, txn_id):
        raise HTTPException(404, "No such entry")
    return {"deleted": txn_id}


@app.delete("/api/users/{user_id}")
def delete_data(user_id: str) -> dict:
    """Erase everything the founder shared, including voice notes and photos, and start again."""
    _user(user_id)
    for name in store.wipe_user(user_id):
        (config.MEDIA_DIR / name).unlink(missing_ok=True)
    return {"messages": [conversation.public(conversation.greet(user_id))]}


_DIST = config.ROOT / "frontend" / "dist"
if _DIST.is_dir():  # after `npm run build`, the API also serves the web app
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="web")
