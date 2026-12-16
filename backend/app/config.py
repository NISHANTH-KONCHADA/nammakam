"""Settings, read once from the project-root .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
load_dotenv(ROOT / ".env")


def _models(name: str, default: str) -> list[str]:
    return [m.strip() for m in os.getenv(name, default).split(",") if m.strip()]


SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Each list is a fallback chain: the next model is tried when one is overloaded or slow.
# The fast chain does understanding and all writing; the smart chain reads photos of bills.
GEMINI_FAST_MODELS = _models("GEMINI_FAST_MODELS", "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.6-flash:minimal")
GEMINI_SMART_MODELS = _models("GEMINI_SMART_MODELS", "gemini-3.6-flash:minimal,gemini-3.5-flash-lite")

STT_MODEL = os.getenv("SARVAM_STT_MODEL", "saaras:v4")
TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "bulbul:v4-flash")
TTS_SPEAKER = os.getenv("SARVAM_TTS_SPEAKER", "kavitha_te_conversation")
TTS_MANAGER_SPEAKER = os.getenv("SARVAM_TTS_MANAGER_SPEAKER", "tarun_te_narration")
LANGUAGE_CODE = "te-IN"

DB_PATH = Path(os.getenv("NAMMAKAM_DB", str(BACKEND / "nammakam.db")))
MEDIA_DIR = Path(os.getenv("NAMMAKAM_MEDIA", str(BACKEND / "media")))

CORS_ORIGINS = _models("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
MAX_UPLOAD_BYTES = 12 * 1024 * 1024
