"""Turn computed facts into short spoken Telugu. The model chooses words; it never chooses numbers."""
import json
import logging

from . import guard, store
from .ai import gemini

log = logging.getLogger("nammakam.phrasing")

VOICE = """You write the spoken replies of Nammakam, a warm and respectful Telugu voice assistant, like a wise \
elder sister, for a micro-entrepreneur with little formal schooling.

RULES
- Simple everyday Telugu as spoken in Andhra Pradesh and Telangana. Short sentences. Common loan words such as \
లోన్, బ్యాంక్, మిషన్ are fine in Telugu script. No jargon. No English sentences.
- Address her respectfully with మీరు.
- Write every amount in digits with the rupee sign, for example ₹3,000. Never spell numbers out in words.
- Use ONLY numbers that appear in FACTS. Do not calculate, round, estimate or invent any number.
- Never promise that a loan will be sanctioned. Never give a credit score. The bank decides.
- No markdown, no bullet symbols, no headings, no emoji. Plain sentences only.
- Output only the reply text, nothing else."""


def say(user_id: str, task: str, facts: dict, fallback: str, *, max_sentences: int = 4, smart: bool = False) -> str:
    """Phrase `facts` in Telugu. Falls back to the deterministic `fallback` if the number guard rejects twice."""
    prompt = (f"{task}\nKeep it to at most {max_sentences} sentences.\n\n"
              f"FACTS (JSON):\n{json.dumps(facts, ensure_ascii=False)}")
    for attempt in range(2):
        try:
            text = gemini.generate_text(prompt, system=VOICE, smart=smart)
        except gemini.AIError as e:
            log.warning("phrasing failed: %s", e)
            store.log_event(user_id, "phrase_fallback", "ai_error")
            return fallback
        bad = guard.unsupported(text, facts)
        if not bad:
            store.log_event(user_id, "phrase_ok" if attempt == 0 else "phrase_rewritten")
            return text
        log.warning("number guard rejected %s in: %s", bad, text)
        prompt += (f"\n\nYour previous draft used numbers that are not in FACTS: {bad}. "
                   "Rewrite it using only numbers from FACTS.")
    store.log_event(user_id, "phrase_fallback", "guard")
    return fallback


def guarded_json(user_id: str, prompt: str, schema: dict, facts: dict, text_fields: list[str],
                 *, system: str = VOICE) -> dict | None:
    """Structured generation whose text fields must pass the number guard. Returns None if it cannot."""
    for attempt in range(2):
        try:
            out = gemini.generate_json(prompt, schema, system=system, temperature=0.4)
        except gemini.AIError as e:
            log.warning("guarded_json failed: %s", e)
            store.log_event(user_id, "phrase_fallback", "ai_error")
            return None
        bad = guard.unsupported(" ".join(str(out.get(f, "")) for f in text_fields), facts)
        if not bad:
            store.log_event(user_id, "phrase_ok" if attempt == 0 else "phrase_rewritten")
            return out
        prompt += (f"\n\nYour previous draft used numbers that are not in FACTS: {bad}. "
                   "Rewrite it using only numbers from FACTS.")
    store.log_event(user_id, "phrase_fallback", "guard")
    return None
