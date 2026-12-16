"""Akka Network: with consent, introduce the founder to a woman in the same trade who already got a loan.

The directory below is SAMPLE DATA for the prototype. A real deployment would source it, with each
woman's consent, from self-help-group federations (SERP / MEPMA).
"""
from urllib.parse import quote

from . import phrasing, store, te
from .replies import reply

AKKAS = [
    {"name": "విజయ", "trade": "tailor", "business": "టైలరింగ్ షాపు", "town": "సిద్దిపేట", "state": "telangana",
     "scheme": "ముద్ర శిశు లోన్", "amount": 50000, "year": 2025, "used_for": "రెండో కుట్టు మిషన్, ఓవర్‌లాక్ మిషన్"},
    {"name": "సునీత", "trade": "tailor", "business": "టైలరింగ్", "town": "కరీంనగర్", "state": "telangana",
     "scheme": "స్త్రీ నిధి లోన్", "amount": 75000, "year": 2024, "used_for": "ఎంబ్రాయిడరీ మిషన్"},
    {"name": "లలిత", "trade": "tailor", "business": "టైలరింగ్", "town": "తెనాలి", "state": "andhra_pradesh",
     "scheme": "స్త్రీ నిధి లోన్", "amount": 100000, "year": 2025, "used_for": "షాపు అద్దె, మిషన్లు"},
    {"name": "పార్వతి", "trade": "food", "business": "టిఫిన్ సెంటర్", "town": "వరంగల్", "state": "telangana",
     "scheme": "పీఎం స్వనిధి లోన్", "amount": 25000, "year": 2025, "used_for": "బండి, గ్యాస్ స్టవ్"},
    {"name": "అరుణ", "trade": "food", "business": "కర్రీ పాయింట్", "town": "విజయవాడ", "state": "andhra_pradesh",
     "scheme": "ముద్ర శిశు లోన్", "amount": 50000, "year": 2024, "used_for": "పాత్రలు, గ్రైండర్"},
    {"name": "రమణమ్మ", "trade": "kirana", "business": "కిరాణా షాపు", "town": "గుంటూరు", "state": "andhra_pradesh",
     "scheme": "ముద్ర కిశోర్ లోన్", "amount": 150000, "year": 2024, "used_for": "సరుకు స్టాక్, ఫ్రిజ్"},
    {"name": "శారద", "trade": "beauty", "business": "బ్యూటీ పార్లర్", "town": "నిజామాబాద్", "state": "telangana",
     "scheme": "ముద్ర శిశు లోన్", "amount": 50000, "year": 2025, "used_for": "పార్లర్ కుర్చీ, సామగ్రి"},
    {"name": "కమల", "trade": "dairy", "business": "పాల వ్యాపారం", "town": "నల్గొండ", "state": "telangana",
     "scheme": "స్త్రీ నిధి లోన్", "amount": 80000, "year": 2024, "used_for": "రెండు గేదెలు"},
]

INTRO_TASK = """Write a short, warm WhatsApp message in Telugu that she can send to FACTS.akka_name, an \
experienced woman in the same trade who already took a loan. Write in the first person as FACTS.my_name. She \
introduces herself (business and town), says she is trying for a loan, and politely asks for a few minutes to \
learn from the akka's experience. Three sentences. Address her as అక్కా."""


def match(profile: dict) -> dict | None:
    """Best sample profile: same trade matters most, then same town, then same state."""
    def score(a: dict) -> int:
        return (3 * (a["trade"] == profile.get("trade")) + 2 * (a["town"] == profile.get("town"))
                + (a["state"] == profile.get("state")))
    best = max(AKKAS, key=score)
    return best if score(best) >= 3 else None


def ask_consent(state: dict) -> list[dict]:
    state["pending"] = {"type": "consent_akka"}
    return [reply(te.AKKA_CONSENT, buttons=[(te.BTN_AKKA_YES, "akka:yes"), (te.BTN_AKKA_NO, "akka:no")])]


def decline(user_id: str) -> list[dict]:
    store.add_consent(user_id, "akka_introduction", False)
    return [reply(te.AKKA_DECLINED)]


def introduce(user_id: str, profile: dict) -> list[dict]:
    """Record the consent, pick a match and draft the introduction and the questions to ask."""
    store.add_consent(user_id, "akka_introduction", True)
    akka = match(profile)
    if not akka:
        return [reply(te.AKKA_NONE)]
    me = {"name": profile.get("name") or "", "business": profile.get("business") or "", "town": profile.get("town") or ""}
    fallback = te.AKKA_INTRO.format(akka=akka["name"], me=me["name"], town=me["town"], business=me["business"])
    intro = phrasing.say(user_id, INTRO_TASK, {"akka_name": akka["name"], "my_name": me["name"],
                                               "my_business": me["business"], "my_town": me["town"]}, fallback)
    found = te.AKKA_FOUND.format(name=akka["name"], town=akka["town"], business=akka["business"],
                                 year=akka["year"], scheme=akka["scheme"], amount=te.inr(akka["amount"]))
    card = {"type": "akka", **akka, "sample_note": te.SAMPLE_NOTE, "intro": intro, "ask_head": te.AKKA_ASK_HEAD,
            "questions": te.AKKA_QUESTIONS, "share_url": "https://wa.me/?text=" + quote(intro)}
    speech = f"{found} {te.AKKA_ASK_HEAD} {' '.join(te.AKKA_QUESTIONS)}"
    return [reply(found, speech=speech, cards=[card])]
