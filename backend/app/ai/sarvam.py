"""Sarvam AI client: Telugu speech-to-text (Saaras) and text-to-speech (Bulbul)."""
import base64
import json
import re

import httpx

from .. import config
from .gemini import AIError

BASE = "https://api.sarvam.ai"
TTS_MAX_CHARS = 2000
# Biases recognition toward words a micro-entrepreneur uses that a general model may mis-hear.
KEYTERMS = ["బ్లౌజు", "లైనింగ్", "చుడీదార్", "ఫాల్ పీకో", "దారం", "బాకీ", "పద్దు", "ముద్ర లోన్", "కిస్తీ", "టిఫిన్"]


def _headers() -> dict:
    if not config.SARVAM_API_KEY:
        raise AIError("SARVAM_API_KEY is not set")
    return {"api-subscription-key": config.SARVAM_API_KEY}


def transcribe(audio: bytes, filename: str, mime: str) -> str:
    """Transcribe a short voice note (under 30 s) to Telugu text with digits normalised."""
    try:
        resp = httpx.post(f"{BASE}/speech-to-text", headers=_headers(), timeout=60.0,
                          files={"file": (filename, audio, mime)},
                          data={"model": config.STT_MODEL, "mode": "transcribe",
                                "language_code": config.LANGUAGE_CODE,
                                "keyterms": json.dumps(KEYTERMS, ensure_ascii=False)})
    except httpx.HTTPError as e:
        raise AIError(f"Sarvam STT: {type(e).__name__}") from e
    if resp.status_code != 200:
        raise AIError(f"Sarvam STT: HTTP {resp.status_code} {resp.text[:200]}")
    return (resp.json().get("transcript") or "").strip()


def _chunks(text: str) -> list[str]:
    """Split on sentence ends so each request stays under the API's character limit."""
    out, cur = [], ""
    for sentence in re.split(r"(?<=[.?!।])\s+|\n+", text):
        if cur and len(cur) + len(sentence) + 1 > TTS_MAX_CHARS:
            out.append(cur)
            cur = ""
        cur = f"{cur} {sentence}".strip()
    if cur:
        out.append(cur)
    return [c[:TTS_MAX_CHARS] for c in out]


def synthesize(text: str, speaker: str | None = None) -> bytes:
    """Return MP3 bytes of `text` spoken in Telugu."""
    audio = b""
    for chunk in _chunks(text):
        try:
            resp = httpx.post(f"{BASE}/text-to-speech", headers=_headers(), timeout=60.0,
                              json={"text": chunk, "language_code": config.LANGUAGE_CODE, "model": config.TTS_MODEL,
                                    "speaker": speaker or config.TTS_SPEAKER, "output_audio_codec": "mp3",
                                    "enable_preprocessing": True})
        except httpx.HTTPError as e:
            raise AIError(f"Sarvam TTS: {type(e).__name__}") from e
        if resp.status_code != 200:
            raise AIError(f"Sarvam TTS: HTTP {resp.status_code} {resp.text[:200]}")
        audio += b"".join(base64.b64decode(a) for a in resp.json().get("audios", []))
    if not audio:
        raise AIError("Sarvam TTS returned no audio")
    return audio
