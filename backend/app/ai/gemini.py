"""Thin Gemini REST client with a model fallback chain.

Gemini is used for understanding (structured extraction from Telugu text and photos) and for phrasing
replies. It is never asked to do arithmetic: numbers are computed in code and checked by `guard`.
"""
import base64
import json
import logging
import re
import time

import httpx

from .. import config

log = logging.getLogger("nammakam.gemini")
BASE = "https://generativelanguage.googleapis.com/v1beta/models"
RETRYABLE = {429, 500, 502, 503, 504}
MAX_RATE_LIMIT_WAIT = 6.0


class AIError(RuntimeError):
    """Raised when every model in the fallback chain failed."""


def _retry_delay(resp: httpx.Response) -> float | None:
    """Seconds the API asks us to wait after a rate-limit response, if it says so."""
    m = re.search(r'"retryDelay":\s*"([\d.]+)s"', resp.text)
    return float(m.group(1)) if m else None


def _call(model: str, body: dict, timeout: float) -> dict:
    url, headers = f"{BASE}/{model}:generateContent", {"x-goog-api-key": config.GEMINI_API_KEY}
    resp = httpx.post(url, json=body, timeout=timeout, headers=headers)
    delay = _retry_delay(resp) if resp.status_code == 429 else None
    if delay is not None and delay <= MAX_RATE_LIMIT_WAIT:  # brief per-minute limit: wait once, then retry
        time.sleep(delay + 0.5)
        resp = httpx.post(url, json=body, timeout=timeout, headers=headers)
    if resp.status_code != 200:
        raise httpx.HTTPStatusError(f"{model}: HTTP {resp.status_code} {resp.text[:200]}",
                                    request=resp.request, response=resp)
    return resp.json()


def _text_of(data: dict) -> str:
    parts = (data.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def _generate(parts: list[dict], system: str | None, generation_config: dict, smart: bool) -> str:
    if not config.GEMINI_API_KEY:
        raise AIError("GEMINI_API_KEY is not set")
    body: dict = {"contents": [{"role": "user", "parts": parts}], "generationConfig": generation_config}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    models = config.GEMINI_SMART_MODELS if smart else config.GEMINI_FAST_MODELS
    timeout = 30.0  # a slow model is abandoned for the next one in the chain
    errors = []
    for spec in models:
        # "model:level" sets the thinking level for that model, e.g. "gemini-3.6-flash:minimal".
        model, _, level = spec.partition(":")
        config_ = {**generation_config, **({"thinkingConfig": {"thinkingLevel": level}} if level else {})}
        try:
            text = _text_of(_call(model, {**body, "generationConfig": config_}, timeout))
            if text.strip():
                return text
            errors.append(f"{model}: empty response")
        except httpx.HTTPStatusError as e:
            errors.append(str(e))
            if e.response.status_code not in RETRYABLE:
                break
        except httpx.HTTPError as e:
            errors.append(f"{model}: {type(e).__name__}")
        log.warning("Gemini call failed, trying next model: %s", errors[-1])
    raise AIError("; ".join(errors))


def _parts(prompt: str, media: tuple[bytes, str] | None) -> list[dict]:
    parts: list[dict] = []
    if media:
        data, mime = media
        parts.append({"inlineData": {"mimeType": mime, "data": base64.b64encode(data).decode()}})
    parts.append({"text": prompt})
    return parts


def generate_json(prompt: str, schema: dict, *, system: str | None = None, media: tuple[bytes, str] | None = None,
                  smart: bool = False, temperature: float = 0.1) -> dict:
    """Return a dict matching `schema` (Gemini structured output)."""
    text = _generate(_parts(prompt, media), system,
                     {"responseMimeType": "application/json", "responseSchema": schema, "temperature": temperature},
                     smart)
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise AIError(f"model returned invalid JSON: {e}") from e


def generate_text(prompt: str, *, system: str | None = None, media: tuple[bytes, str] | None = None,
                  smart: bool = False, temperature: float = 0.5) -> str:
    return _generate(_parts(prompt, media), system, {"temperature": temperature}, smart).strip()
